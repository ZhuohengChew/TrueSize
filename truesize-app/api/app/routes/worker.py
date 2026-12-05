"""Worker protocol (docs/02, section 4.2). The Colab worker calls out to these; nothing connects into Colab."""
import hmac
import json
import re
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Response, UploadFile
from pydantic import BaseModel
from sqlmodel import Session

from .. import config, jobs, storage
from ..db import get_session
from ..models import Job, Product, Variant

VIEWS = config.SIDE_VIEWS + config.EXTRA_VIEWS
MAX_GLB = 80 * 1024 * 1024


def check_token(authorization: str = Header(default="")):
    token = authorization.removeprefix("Bearer ").strip()
    if not config.WORKER_TOKEN or not hmac.compare_digest(token, config.WORKER_TOKEN):
        raise HTTPException(401, "Wrong or missing worker token")


router = APIRouter(prefix="/api/worker", dependencies=[Depends(check_token)])


def get_job(job_id: int, s: Session) -> Job:
    job = s.get(Job, job_id)
    if not job:
        raise HTTPException(404, "No such job")
    return job


@router.post("/hello")
def hello(s: Session = Depends(get_session)):
    jobs.touch_worker(s); s.commit()
    return {"ok": True}


@router.post("/claim")
def claim(s: Session = Depends(get_session)):
    jobs.touch_worker(s); s.commit()
    job = jobs.claim(s)
    if not job:
        return Response(status_code=204)
    p = s.get(Product, job.product_id)
    photos = jobs.own_photos(s, p.id, job.variant_id)  # a colour variant's job uses that colour's photos
    # A job can leave photos out, so the worker paints that face from the side photos instead. Used when the top
    # photo, pasted over Hunyuan's own top view, put the details in the wrong place (Mouse B: a second wheel).
    info = json.loads(job.edit_json or "{}")
    skip = set(info.get("skip_views") or [])
    if not config.SEND_TOP_PHOTO and job.kind != "codex_edit" and not info.get("send_top_photo"):
        skip.add("top")  # Codex compares with every photo and pastes none; a job may ask for the top photo itself
    parent = s.get(Job, job.parent_job_id) if job.parent_job_id else None
    stated = jobs.fit_size(s, p, parent) if parent is not None and parent.raw_path \
        else jobs.stated_mm(p, s.get(Variant, job.variant_id) if job.variant_id else None)
    out = {
        "job_id": job.id, "product_id": p.id, "seed": job.seed, "attempt": job.attempt,
        "settings": jobs.job_settings(job),
        "category": p.category,
        "stated_mm": list(stated) if stated else None,
        "photos": [{"view": x.view, "url": storage.url(x.path)} for x in photos if x.view in VIEWS and x.view not in skip],
        "kind": job.kind,  # generate | retexture | codex_edit | rerun_prepared (docs/02, section 4.2)
    }
    parent = s.get(Job, job.parent_job_id) if job.parent_job_id else None
    if job.kind in ("retexture", "codex_edit") and parent and parent.raw_path:
        out["source_url"] = storage.url(parent.raw_path)  # the kept shape (and its texture) to start from
    info = json.loads(job.edit_json or "{}")
    if job.kind == "codex_edit":
        out["spec"] = info.get("spec") or {}
        out["seller_words"] = info.get("seller_words") or ""
        out["history"] = info.get("history") or []
        out["library"] = info.get("library") or []  # scripts that worked on other products, for the same kind of fix
        out["timeout_s"] = config.CODEX_TIMEOUT_SECONDS
    if job.kind == "rerun_prepared":
        out["prepare"] = info.get("prepare") or {}
    return out


class Progress(BaseModel):
    state: Optional[str] = None
    percent: Optional[int] = None


@router.post("/jobs/{job_id}/progress")
def progress(job_id: int, body: Progress, s: Session = Depends(get_session)):
    jobs.touch_worker(s)
    job = get_job(job_id, s)
    if not jobs.progress(s, job, body.state, body.percent):
        raise HTTPException(409, "This job is no longer yours; drop it")  # requeued after a timeout, or finished
    return {"ok": True}


class Failure(BaseModel):
    error: str = ""


@router.post("/jobs/{job_id}/fail")
def fail(job_id: int, body: Failure, s: Session = Depends(get_session)):
    jobs.touch_worker(s)
    job = get_job(job_id, s)
    if job.state not in jobs.WORKER_STATES:
        raise HTTPException(409, "This job is no longer yours")
    jobs.fail(s, job, body.error)
    return {"ok": True}


def _view_of(filename: str | None) -> str | None:
    m = re.fullmatch(r"(front|left|back|right|top|bottom)\.(png|jpg|jpeg)", (filename or "").lower())
    return m.group(1) if m else None


@router.post("/jobs/{job_id}/result")
async def result(job_id: int, raw: UploadFile = File(...), metrics: str = Form("{}"),
                 renders: list[UploadFile] = File(default=[]), cutouts: list[UploadFile] = File(default=[]),
                 script: Optional[UploadFile] = File(default=None), log: Optional[UploadFile] = File(default=None),
                 s: Session = Depends(get_session)):
    jobs.touch_worker(s)
    job = get_job(job_id, s)
    if job.state not in jobs.WORKER_STATES:
        raise HTTPException(409, "This job is no longer yours; the result was not used")
    try:
        parsed = json.loads(metrics)
        assert isinstance(parsed, dict)
    except Exception:
        raise HTTPException(422, "metrics must be a JSON object")
    data = await raw.read()
    if not data.startswith(b"glTF"):
        raise HTTPException(422, "raw must be a binary glTF (.glb) file")
    if len(data) > MAX_GLB:
        raise HTTPException(413, "The model file is too large")

    d = f"{storage.product_dir(job.product_id)}/jobs/{job.id}"
    raw_rel = f"{d}/raw.glb"
    dst = storage.abs_path(raw_rel)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    for kind, files in (("renders", renders), ("cutouts", cutouts)):
        for f in files:
            view = _view_of(f.filename)
            if not view:
                continue
            ext = "png" if kind == "cutouts" else "jpg"
            out = storage.abs_path(f"{d}/{kind}/{view}.{ext}")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(await f.read())

    for name, f, limit in (("script.py", script, 200_000), ("codex.log", log, 2_000_000)):
        if f is not None:  # a Codex edit job sends the script it wrote and its log, kept with the version
            out = storage.abs_path(f"{d}/{name}")
            out.write_bytes((await f.read())[:limit])
    job.raw_path, job.metrics_json, job.state, job.progress = raw_rel, json.dumps(parsed), "uploaded", 90
    s.add(job)
    front = storage.abs_path(f"{d}/cutouts/front.png")
    if front.exists() and not job.variant_id:  # the catalogue image shows the product's own colour
        p = s.get(Product, job.product_id)
        try:
            p.cover_path = storage.make_cover(front, f"{storage.product_dir(p.id)}/cover_{job.id}.jpg")
            s.add(p)
        except Exception:
            pass  # a bad cut-out only costs the catalogue image
    s.commit()
    jobs.finish_result(s, job)
    s.refresh(job)
    return {"ok": True, "state": job.state}
