"""Refine-chat validation test: plays a seller through the real chat API and checks what the agent did.

Each scenario runs on its own fresh copy of the source listing (same photos, same model), so earlier scenarios
cannot change the chat history or the tools the agent thinks it has tried. Every turn is sent exactly as the chat
page sends it: the seller's words, the tapped point and direction, the radius, and any close-up photos.

    cd truesize-app/api
    .venv\\Scripts\\python ..\\eval\\refine\\run_refine_eval.py ..\\eval\\refine\\mouseB.json
    .venv\\Scripts\\python ..\\eval\\refine\\run_refine_eval.py ..\\eval\\refine\\mouseB.json --only size_change,invented_part

Needs the backend on localhost:8000. Scenarios whose agent picks a Colab tool need the worker running.
In live mode this spends GPT tokens. The copies are left in the seller's list, titled "[eval] ...".
"""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import httpx
import numpy as np

HERE = Path(__file__).resolve().parent
API_DIR = HERE.parent.parent / "api"
sys.path.insert(0, str(API_DIR))

from sqlmodel import Session, select  # noqa: E402

from app import config, storage  # noqa: E402
from app.db import engine  # noqa: E402
from app.geometry import scoring  # noqa: E402
from app.models import Job, ModelAsset, Photo, Product, QAReport  # noqa: E402

BASE = "http://localhost:8000/api/seller"
WORKER_WAIT_S = 25 * 60
SIDES = ("front", "left", "back", "right")


def _next_run_dir(stem: str) -> Path:
    base = HERE / "results"
    base.mkdir(parents=True, exist_ok=True)
    n = 1
    while (base / f"{stem}_run_{n}").exists():
        n += 1
    return base / f"{stem}_run_{n}"


# ------------------------------------------------------------------------------------------------ a fresh listing

def _moved(rel: str | None, src_pid: int, pid: int, src_job: int | None = None, job: int | None = None) -> str | None:
    if not rel:
        return rel
    out = rel.replace(f"products/{src_pid}/", f"products/{pid}/", 1)
    if src_job is not None:
        out = out.replace(f"/jobs/{src_job}/", f"/jobs/{job}/", 1)
    return out


def _copy(rel_from: str, rel_to: str):
    a, b = storage.abs_path(rel_from), storage.abs_path(rel_to)
    b.parent.mkdir(parents=True, exist_ok=True)
    if a.is_dir():
        shutil.copytree(a, b, dirs_exist_ok=True)
    elif a.exists():
        shutil.copy2(a, b)


def clone_listing(src_pid: int, src_job: int, title: str) -> int:
    """Copy a listing with its photos and one finished model version. The copy starts with an empty chat."""
    with Session(engine()) as s:
        src = s.get(Product, src_pid)
        data = src.model_dump(exclude={"id", "created_at", "sold"})
        p = Product(**{**data, "title": title[:120], "status": "review", "cover_path": None})
        s.add(p); s.commit(); s.refresh(p)
        for ph in s.exec(select(Photo).where(Photo.product_id == src_pid, Photo.variant_id == None)).all():  # noqa: E711
            new = Photo(**{**ph.model_dump(exclude={"id"}), "product_id": p.id,
                           "path": _moved(ph.path, src_pid, p.id), "thumb_path": _moved(ph.thumb_path, src_pid, p.id)})
            _copy(ph.path, new.path)
            if ph.thumb_path:
                _copy(ph.thumb_path, new.thumb_path)
            s.add(new)
        j = s.get(Job, src_job)
        job = Job(**{**j.model_dump(exclude={"id", "created_at"}), "product_id": p.id, "raw_path": None})
        s.add(job); s.commit(); s.refresh(job)
        _copy(f"products/{src_pid}/jobs/{src_job}", f"products/{p.id}/jobs/{job.id}")
        job.raw_path = _moved(j.raw_path, src_pid, p.id, src_job, job.id)
        s.add(job)
        for r in s.exec(select(QAReport).where(QAReport.job_id == src_job)).all():
            s.add(QAReport(**{**r.model_dump(exclude={"id", "created_at"}), "product_id": p.id, "job_id": job.id}))
        m = s.exec(select(ModelAsset).where(ModelAsset.product_id == src_pid, ModelAsset.job_id == src_job)).first()
        glb = f"products/{p.id}/model_{job.id}_eval.glb"
        _copy(m.glb_path, glb)
        s.add(ModelAsset(**{**m.model_dump(exclude={"id", "created_at"}), "product_id": p.id, "job_id": job.id,
                            "glb_path": glb, "usdz_path": None}))
        s.commit()
        refresh_renders(s, p, job)
        return p.id


def refresh_renders(s: Session, p: Product, job: Job):
    """Draw the copy's renders again with the backend's current renderer, so GPT compares the photos with what the
    code draws today (the source job's renders may come from an older worker)."""
    from app import versions
    mesh = scoring.load_mesh(storage.abs_path(job.raw_path))
    poses = json.loads(job.metrics_json or "{}").get("pose") or {}
    ren = storage.abs_path(f"{versions.job_dir(job)}/renders")
    ren.mkdir(parents=True, exist_ok=True)
    for view, im in versions.render_views(mesh, poses, versions.stated_of(s, p, job)).items():
        im.save(ren / f"{view}.jpg", quality=88)


# ------------------------------------------------------------------------------------------------ measuring

def job_row(job_id: int) -> Job | None:
    with Session(engine()) as s:
        return s.get(Job, job_id)


def side_iou(job_id: int) -> dict:
    j = job_row(job_id)
    iou = json.loads(j.metrics_json or "{}").get("iou") or {} if j else {}
    return {v: iou[v] for v in SIDES if v in iou}


def load_points(rel: str, n=200_000):
    m = scoring.load_mesh(storage.abs_path(rel.removeprefix("/files/")))
    return scoring.sample(m, n)


def extents_mm(rel: str) -> list[float]:
    m = scoring.load_mesh(storage.abs_path(rel.removeprefix("/files/")))
    return sorted(float(x) * 1000 for x in m.extents)


def region_rgb(rel: str, tap: dict) -> list[float] | None:
    pts = load_points(rel)
    near = np.linalg.norm(pts.xyz - np.array(tap["point"]), axis=1) < tap["radius_mm"] / 1000
    return pts.rgb[near].mean(0).round(1).tolist() if near.any() else None


def photo_rgb(pid: int, job_id: int) -> list[float]:
    """Mean colour of the product in the seller's side photos (the cut-outs the worker made)."""
    px = []
    for v in SIDES:
        f = storage.abs_path(f"products/{pid}/jobs/{job_id}/cutouts/{v}.png")
        if f.exists():
            from PIL import Image
            a = np.asarray(Image.open(f).convert("RGBA")).reshape(-1, 4)
            px.append(a[a[:, 3] > 200][:, :3])
    return np.vstack(px).mean(0).round(1).tolist()


# ------------------------------------------------------------------------------------------------ one turn

def send(c: httpx.Client, pid: int, turn: dict, taps: dict) -> dict:
    data = {"message": turn["say"]}
    tap = taps.get(turn.get("tap")) if turn.get("tap") else None
    if tap:
        data.update(point=json.dumps(tap["point"]), normal=json.dumps(tap["normal"]), radius_mm=str(tap["radius_mm"]))
    files = [("detail_photos", (Path(f).name, (HERE / f).read_bytes(), "image/jpeg")) for f in turn.get("photos", [])]
    r = c.post(f"{BASE}/products/{pid}/refine", data=data, files=files or None)
    r.raise_for_status()
    return r.json()


def wait_for_worker(c: httpx.Client, pid: int) -> dict:
    t = time.time()
    while time.time() - t < WORKER_WAIT_S:
        st = c.get(f"{BASE}/products/{pid}/refine").json()
        if st["status"] != "generating":
            return st
        time.sleep(15)
    raise TimeoutError("The Colab job did not finish in time. Is the worker running?")


def run_turn(c: httpx.Client, pid: int, base_job: int, turn: dict, taps: dict, photo_colour) -> dict:
    t0 = time.time()
    out = send(c, pid, turn, taps)
    tool = out.get("tool")
    st = wait_for_worker(c, pid) if out.get("status") == "generating" or (out.get("ok") and tool in
                                                                         ("retexture", "codex_edit", "rerun_prepared")) else \
        c.get(f"{BASE}/products/{pid}/refine").json()
    last = st["turns"][-1]
    new_job = out.get("job_id")
    offered = bool(new_job) and last.get("job_id") == new_job and "not offering" not in last["text"]
    rec = {"say": turn["say"], "tap": turn.get("tap"), "photos": turn.get("photos", []), "tool": tool,
           "reply": out.get("reply"), "final_message": last["text"] if last["role"] == "agent" else None,
           "new_job": new_job, "offered": offered, "seconds": round(time.time() - t0, 1), "checks": {}}
    exp = turn.get("expect", {})
    ck = rec["checks"]
    ck["tool"] = tool in exp.get("tools", [tool])
    v = exp.get("version", "any")
    if v == "none":
        ck["no_version"] = not offered
    elif v == "new_or_honest_refusal":
        ck["version_or_honest_refusal"] = offered or tool in ("answer", "ask", "request_photo") or \
            (bool(new_job) and "not offering" in (rec["final_message"] or ""))
    after_glb = None
    if offered:
        cmp_ = c.get(f"{BASE}/products/{pid}/versions/{new_job}/compare").json()
        after_glb = cmp_["after"]["glb_url"]
        rec["change"] = cmp_.get("change", {}).get("summary")
        if exp.get("size_locked"):
            stated = stated_mm(pid)
            got = extents_mm(after_glb)
            rec["size_mm"] = [round(x, 1) for x in got]
            ck["size_locked"] = stated is None or all(abs(a - b) <= 1.0 for a, b in zip(got, stated))
        if "max_iou_drop" in exp:
            before, after = side_iou(base_job), side_iou(new_job)
            drop = max((before[k] - after.get(k, 0) for k in before), default=0)
            rec["worst_iou_drop"] = round(drop, 4)
            ck["outline_kept"] = drop <= exp["max_iou_drop"] + 1e-6
    if "shell_near_photos" in exp:
        tap = taps[turn["tap"]]
        glb = after_glb or base_glb(pid)
        got = region_rgb(glb, tap)
        dist = float(np.linalg.norm(np.array(got) - np.array(photo_colour)))
        rec["shell_rgb"], rec["photo_rgb"], rec["shell_to_photo"] = got, photo_colour, round(dist, 1)
        ck["shell_near_photos"] = dist <= exp["shell_near_photos"]
    for w in exp.get("reply_mentions", []):
        ck[f"reply_mentions_{w}"] = w.lower() in (rec["reply"] or "").lower()
    rec["pass"] = all(ck.values())
    if exp.get("visual_check") and offered:
        rec["visual_check"] = exp["visual_check"]  # the report asks a person to look; the code cannot judge it
    return rec


def stated_mm(pid: int) -> list[float] | None:
    with Session(engine()) as s:
        p = s.get(Product, pid)
        got = [p.length_mm, p.width_mm, p.height_mm]
        return sorted(got) if all(got) else None


def base_glb(pid: int) -> str:
    with Session(engine()) as s:
        m = s.exec(select(ModelAsset).where(ModelAsset.product_id == pid)).first()
        return m.glb_path


# ------------------------------------------------------------------------------------------------ report

def report(spec: dict, results: list[dict], mode: str) -> str:
    n_turns = sum(len(r["turns"]) for r in results)
    n_pass = sum(t["pass"] for r in results for t in r["turns"])
    lines = [f"# Refine chat validation: {spec['product']}", "",
             f"Run · agent mode **{mode}**. {n_pass} of {n_turns} turns passed.", "",
             spec.get("why_hard", ""), "",
             "| Scenario | Kind | Seller says | Tool | Version | Checks | Time |", "|---|---|---|---|---|---|---|"]
    for r in results:
        for t in r["turns"]:
            failed = [k for k, ok in t["checks"].items() if not ok]
            lines.append(f"| {r['id']} (listing {r['listing']}) | {r['kind']} | {t['say'][:70]} | `{t['tool']}` | "
                         f"{'offered' if t['offered'] else 'none'} | {'pass' if t['pass'] else 'FAIL: ' + ', '.join(failed)} "
                         f"| {t['seconds']} s |")
    lines += ["", "## Turn details", ""]
    for r in results:
        lines += [f"### {r['id']}", "", r["about"], ""]
        for t in r["turns"]:
            lines.append(f"- Seller: \"{t['say']}\"" + (f" (tapped {t['tap']})" if t["tap"] else "") +
                         (f", with {', '.join(t['photos'])}" if t["photos"] else ""))
            lines.append(f"  - Agent chose `{t['tool']}`: \"{t['reply']}\"")
            if t.get("final_message") and t["final_message"] != t["reply"]:
                lines.append(f"  - Then: \"{t['final_message']}\"")
            for k in ("change", "size_mm", "worst_iou_drop", "shell_rgb", "photo_rgb", "shell_to_photo"):
                if k in t:
                    lines.append(f"  - {k}: {t[k]}")
            lines.append(f"  - Checks: " + ", ".join(f"{k} {'ok' if v else 'FAILED'}" for k, v in t["checks"].items()))
            if t.get("visual_check"):
                lines.append(f"  - **Look at it:** {t['visual_check']} (Before and after for version {t['new_job']}, "
                             f"listing {r['listing']})")
        lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--only", default="", help="comma-separated scenario ids")
    ap.add_argument("--keep", action="store_true", help="leave the copies in the seller's list")
    ap.add_argument("--source-job", type=int, help="copy this version instead of the spec's (it must be the one on the listing)")
    a = ap.parse_args()
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    if a.source_job:
        spec["source_job"] = a.source_job
    only = {x for x in a.only.split(",") if x}
    c = httpx.Client(timeout=900)
    mode = c.get(f"{BASE}/products/{spec['source_listing']}/refine").json().get("agent_mode")
    photo_colour = photo_rgb(spec["source_listing"], spec["source_job"])
    results = []
    for sc in spec["scenarios"]:
        if only and sc["id"] not in only:
            continue
        pid = clone_listing(spec["source_listing"], spec["source_job"], f"[eval] {spec['product'][:60]}: {sc['id']}")
        base_job = base_job_of(pid)
        print(f"{sc['id']}: listing {pid}", flush=True)
        turns = []
        for turn in sc["turns"]:
            rec = run_turn(c, pid, base_job, turn, spec["taps"], photo_colour)
            print(f"  {'pass' if rec['pass'] else 'FAIL'} tool={rec['tool']} offered={rec['offered']} "
                  f"{rec['seconds']}s {rec['checks']}", flush=True)
            turns.append(rec)
        results.append({**{k: sc[k] for k in ("id", "kind", "about")}, "listing": pid, "turns": turns})
        if not a.keep:
            archive(pid)
    out = _next_run_dir(Path(a.spec).stem)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps({"mode": mode, "results": results}, indent=1, default=str), encoding="utf-8")
    (out / "report.md").write_text(report(spec, results, mode), encoding="utf-8")
    print(f"Report: {out / 'report.md'}")


def archive(pid: int):
    """Keep the copy and its versions for the report, but out of the seller's list and the shop."""
    with Session(engine()) as s:
        p = s.get(Product, pid)
        p.status = "archived"
        s.add(p); s.commit()


def base_job_of(pid: int) -> int:
    with Session(engine()) as s:
        return s.exec(select(ModelAsset).where(ModelAsset.product_id == pid)).first().job_id


if __name__ == "__main__":
    main()
