"""Seller Centre API: listing form, photos, generation job, review and publish (docs/02, section 8)."""
import io
import json
import shutil
from typing import Literal, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, Field
from sqlmodel import Session, col, select

from .. import config, jobs, refine, scan, size_check, storage, variants
from ..agents import base as agent_base
from ..agents import capture_copilot, listing_reader
from ..db import get_session
from ..models import AgentEvent, Job, ModelAsset, Photo, Product, QAReport, Variant, now

router = APIRouter(prefix="/api/seller")

ALL_VIEWS = config.SIDE_VIEWS + config.EXTRA_VIEWS
MAX_PHOTO_BYTES = 25 * 1024 * 1024


class ProductIn(BaseModel):
    title: Optional[str] = Field(default=None, max_length=120)
    category: Optional[str] = None
    price: Optional[float] = Field(default=None, ge=0, le=1_000_000)
    stock: Optional[int] = Field(default=None, ge=0, le=1_000_000)
    description: Optional[str] = Field(default=None, max_length=5000)
    # mm. 1 mm to 5 m covers everything from jewellery to wardrobes.
    length_mm: Optional[float] = Field(default=None, gt=0, le=5000)
    width_mm: Optional[float] = Field(default=None, gt=0, le=5000)
    height_mm: Optional[float] = Field(default=None, gt=0, le=5000)
    finish: Optional[str] = None
    # "label" when the seller confirmed a size the listing reader read from a label photo; "scan" when they took
    # the size their 3D scan measured (checked against the scan, see scan_size_or_422)
    size_source: Optional[Literal["typed", "label", "scan"]] = None
    # the colour of the product in its own photos; other colours are variants. "" clears either.
    colour_name: Optional[str] = Field(default=None, max_length=60)
    colour_hex: Optional[str] = None


class ColourIn(BaseModel):
    name: Optional[str] = Field(default=None, max_length=60)
    colour_hex: Optional[str] = None  # "#7A7A6E", "7a7a6e" or "#7a7"; "" clears it


def get_product(product_id: int, s: Session) -> Product:
    p = s.get(Product, product_id)
    if not p:
        raise HTTPException(404, "Listing not found")
    return p


def get_colour(s: Session, p: Product, colour_id: int) -> Variant:
    v = s.get(Variant, colour_id)
    if not v or v.product_id != p.id or v.kind != "colour":
        raise HTTPException(404, "Colour not found")
    return v


def hex_or_422(value: Optional[str]) -> Optional[str]:
    """An empty value clears the colour; anything else must be a hex code."""
    if value is None or not value.strip():
        return None
    h = variants.clean_hex(value)
    if not h:
        raise HTTPException(422, "Enter the colour as a hex code, for example #7A7A6E")
    return h


def base_model(s: Session, product_id: int) -> ModelAsset | None:
    return s.exec(select(ModelAsset).where(ModelAsset.product_id == product_id, col(ModelAsset.variant_id).is_(None))
                  .order_by(col(ModelAsset.id).desc())).first()


def source_job(s: Session, m: ModelAsset | None) -> Job | None:
    """The generation job whose output a model was built from."""
    return s.get(Job, m.job_id) if m and m.job_id else None


def is_sample(job: Job | None) -> bool:
    """Made by tools/fake_worker.py: a stored sample, not built from the seller's photos. Never goes live."""
    return bool(job and json.loads(job.metrics_json or "{}").get("simulated"))


def colours_json(s: Session, p: Product) -> list[dict]:
    """The listing's colours for the seller. Each has its own model, badge and quality check."""
    out = []
    for v in variants.colours(s, p):
        m = jobs.model_of(s, p.id, v.id)
        qa = jobs.latest_report(s, p.id, v.id)
        job = jobs.latest_job(s, p.id, v.id)
        photos = {x.view: x for x in jobs.own_photos(s, p.id, v.id)}
        missing = variants.missing(s, p, v)
        from_photos = variants.front_hex(s, p, v.id)
        out.append({"id": v.id, "name": v.name, "colour_hex": v.colour_hex, "status": v.status,
                    "badge": size_check.badge(s, p, v.badge),
                    "simulated": is_sample(source_job(s, m)), "glb_url": storage.view_url(m.glb_path) if m else None,
                    "reason": qa.reason if qa else None,
                    "photos": [{"view": w, "required": True,
                                "url": storage.url(photos[w].path) if w in photos else None,
                                "thumb_url": storage.url(photos[w].thumb_path) if w in photos else None,
                                "check": photo_check(photos.get(w))} for w in config.SIDE_VIEWS],
                    "missing": missing, "can_generate": not missing and not (job and job.state in jobs.ACTIVE),
                    "job": job_json(s, job),
                    "photo_hex": from_photos, "colour_differs": variants.differs(v.colour_hex, from_photos)})
    return out


def publish_colours(s: Session, p: Product) -> list[str]:
    """Show buyers every colour that passed its quality check and waits for the seller. Samples are skipped."""
    names = []
    for v in variants.colours(s, p):
        m = jobs.model_of(s, p.id, v.id)
        if v.status == "review" and m and not is_sample(source_job(s, m)):
            v.status = "ready"
            s.add(v)
            names.append(v.name)
    return names


def job_json(s: Session, job: Job | None):
    if not job:
        return None
    return {
        "id": job.id, "state": job.state, "attempt": job.attempt, "auto_attempt": job.auto_attempt,
        "max_auto": config.MAX_AUTO_ATTEMPTS - 1, "kind": job.kind, "progress": job.progress, "error": job.error,
        "active": job.state in jobs.ACTIVE, "queue_position": jobs.queue_position(s, job),
        "stages": [{"key": k, "label": label} for k, label in jobs.STAGES],
    }


def photo_check(x: Optional[Photo]) -> Optional[dict]:
    """What the capture copilot said about a photo, for the seller. Photos from before the copilot have none."""
    if not x or not x.check_result:
        return None
    try:
        c = json.loads(x.check_result)
    except ValueError:
        return None
    m = c.get("measured") or {}
    return {"accept": bool(c.get("accept")), "issues": c.get("issues") or [], "instruction": c.get("instruction"),
            "source": c.get("source"), "tilt_deg": m.get("tilt_deg"), "tip": c.get("tip"),
            # where the product sits, so the camera can show the same size for the next sides
            "box": (m.get("frame") or {}).get("box"),
            "aspect": round(m["width"] / m["height"], 4) if m.get("width") and m.get("height") else None}


def detail(s: Session, p: Product):
    photos = {x.view: x for x in s.exec(select(Photo).where(Photo.product_id == p.id, col(Photo.variant_id).is_(None))).all()}
    job = jobs.latest_job(s, p.id)
    m = base_model(s, p.id)
    qa = s.exec(select(QAReport).where(QAReport.product_id == p.id, col(QAReport.variant_id).is_(None)).order_by(col(QAReport.id).desc())).first()
    renders = {}
    src_job = s.get(Job, m.job_id) if m and m.job_id else None
    if src_job:
        d = f"{storage.product_dir(p.id)}/jobs/{src_job.id}"
        for v in ALL_VIEWS:
            if storage.abs_path(f"{d}/renders/{v}.jpg").exists():
                renders[v] = storage.url(f"{d}/renders/{v}.jpg")
    metrics = json.loads(src_job.metrics_json or "{}") if src_job else {}
    missing = jobs.missing_for_generate(s, p)
    return {
        "id": p.id, "title": p.title, "category": p.category, "price": p.price, "stock": p.stock,
        "description": p.description, "finish": p.finish,
        "length_mm": p.length_mm, "width_mm": p.width_mm, "height_mm": p.height_mm, "size_source": p.size_source,
        "status": p.status, "badge": size_check.badge(s, p, p.badge), "cover_url": storage.url(p.cover_path),
        "rotate_steps": p.rotate_steps,
        "photos": [{"view": v, "required": v in config.SIDE_VIEWS,
                    "url": storage.url(photos[v].path) if v in photos else None,
                    "thumb_url": storage.url(photos[v].thumb_path) if v in photos else None,
                    "check": photo_check(photos.get(v))} for v in ALL_VIEWS],
        "size_check": size_check.summary(s, p),  # the optional card or A4 photo: measured width against the typed one
        "scan": scan.summary(s, p),  # the 3D scan behind the model, against the typed size; None for a photo model
        "missing": missing, "can_generate": not missing and not (job and job.state in jobs.ACTIVE),
        "job": job_json(s, job),
        "agent_mode": "live" if agent_base.live() else "mock",
        "worker_online": jobs.worker_online(s),
        "model": None if not m else {"glb_url": storage.view_url(m.glb_path), "usdz_url": storage.url(m.usdz_path),
                                     "length_mm": m.length_mm, "width_mm": m.width_mm, "height_mm": m.height_mm},
        "renders": renders,
        "iou": metrics.get("iou") or {},
        "simulated": bool(metrics.get("simulated")),  # made by tools/fake_worker.py, not from the photos
        "colour_name": p.colour_name, "colour_hex": p.colour_hex, "photo_hex": variants.front_hex(s, p, None),
        "colour_differs": variants.differs(p.colour_hex, variants.front_hex(s, p, None)),
        "colours": colours_json(s, p),
        "edits": refine.edits_in(s, p),  # what the seller changed in the refine chat, for the badge sheet
        "qa": None if not qa else {"wl_error": qa.wl_error, "hl_error": qa.hl_error, "mean_iou": qa.mean_iou,
                                   "decision": qa.decision, "summary": qa.summary, "reason": qa.reason,
                                   "source": qa.source, "action": json.loads(qa.action_json or "null"),
                                   "tolerance": config.RATIO_TOLERANCE, "min_iou": config.VERIFIED_MIN_IOU},
        "options": {"categories": config.CATEGORIES, "finishes": config.FINISHES},
    }


@router.get("/options")
def options():
    return {"categories": config.CATEGORIES, "finishes": config.FINISHES}


@router.get("/products")
def my_products(s: Session = Depends(get_session)):
    jobs.requeue_stale(s)
    items = s.exec(select(Product).where(Product.status != "archived").order_by(col(Product.id).desc())).all()
    with_model = set(s.exec(select(ModelAsset.product_id)).all())
    return {"items": [{
        "id": p.id, "title": p.title, "category": p.category, "price": p.price, "stock": p.stock,
        "status": p.status, "badge": size_check.badge(s, p, p.badge), "cover_url": storage.url(p.cover_path),
        "has_3d": p.id in with_model,
        "size_mm": [p.length_mm, p.width_mm, p.height_mm] if p.length_mm and p.width_mm and p.height_mm else None,
    } for p in items]}


def apply(p: Product, body: ProductIn):
    data = body.model_dump(exclude_unset=True)
    source = data.pop("size_source", None)
    if "title" in data and not (data["title"] or "").strip():
        raise HTTPException(422, "Enter a product name")
    if data.get("category") is not None and data["category"] not in config.CATEGORIES:
        raise HTTPException(422, "Choose a category from the list")
    if data.get("finish") is not None and data["finish"] not in config.FINISHES:
        raise HTTPException(422, "Choose a finish from the list")
    if "colour_hex" in data:
        data["colour_hex"] = hex_or_422(data["colour_hex"])
    if "colour_name" in data:
        data["colour_name"] = (data["colour_name"] or "").strip() or None
    for k, v in data.items():
        if v is None and k in ("title", "category", "finish", "price", "stock", "description"):
            continue
        setattr(p, k, v.strip() if isinstance(v, str) else v)
    if p.length_mm and p.width_mm and p.height_mm:
        if source:
            p.size_source = source
        elif any(k in data for k in ("length_mm", "width_mm", "height_mm")):
            p.size_source = "typed"


@router.post("/products")
def create_product(body: ProductIn, s: Session = Depends(get_session)):
    if not (body.title or "").strip():
        raise HTTPException(422, "Enter a product name")
    if body.size_source == "scan":
        raise HTTPException(422, "Scan the product before using the scan's size.")
    p = Product(title="", category=config.CATEGORIES[0], size_source="none")
    apply(p, body)
    s.add(p); s.commit(); s.refresh(p)
    return detail(s, p)


@router.post("/read-listing")
async def read_listing(title: str = Form(""), description: str = Form(""), product_id: Optional[int] = Form(None),
                       label: Optional[UploadFile] = File(None), s: Session = Depends(get_session)):
    """Listing reader (S3): suggests the real size from the description and an optional label photo.
    Stores nothing; the seller confirms the size on the form. Works before the listing is saved."""
    if len(title) > 200 or len(description) > 5000:
        raise HTTPException(422, "The title or description is too long")
    im = None
    if label is not None and label.filename:
        data = await label.read()
        if len(data) > MAX_PHOTO_BYTES:
            raise HTTPException(413, "This photo is larger than 25 MB. Choose a smaller one.")
        try:
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
            im.load()
        except (UnidentifiedImageError, OSError, ValueError):
            raise HTTPException(422, "This file is not a photo we can read. Use JPG, PNG or WebP.")
    if not (title.strip() or description.strip() or im is not None):
        raise HTTPException(422, "Write a description or add a label photo first")
    r = listing_reader.read(title, description, im)
    if product_id is not None and s.get(Product, product_id):
        size = r.size
        jobs.log(s, "listing_reader", (f"Suggested {listing_reader.cm(size['length_mm'])} × "
                                       f"{listing_reader.cm(size['width_mm'])} × {listing_reader.cm(size['height_mm'])} "
                                       f"from the {size['source']}") if size else "No full size found",
                 product_id, tokens=r.tokens, decided_by=jobs.WHO[r.source], conflicts=r.conflicts, note=r.note)
        s.commit()
    return {**r.dict(), "agent_mode": "live" if agent_base.live() else "mock"}


@router.get("/products/{product_id}")
def read_product(product_id: int, s: Session = Depends(get_session)):
    jobs.requeue_stale(s)
    return detail(s, get_product(product_id, s))


@router.patch("/products/{product_id}")
def update_product(product_id: int, body: ProductIn, s: Session = Depends(get_session)):
    p = get_product(product_id, s)
    if body.size_source == "scan":
        scan_size_or_422(s, p, body)
    before = (p.length_mm, p.width_mm, p.height_mm, p.finish)
    apply(p, body)
    s.add(p); s.commit()
    # A corrected size or finish rebuilds the model from the stored generator output. No GPU needed.
    if before != (p.length_mm, p.width_mm, p.height_mm, p.finish):
        rebuilt = rebuild(s, p, "Size or finish changed; model rebuilt")
        # a scan settles its own flag: it stays until the typed size matches what the scan measured
        if rebuilt and before[:3] != (p.length_mm, p.width_mm, p.height_mm) and not scanned(s, p):
            clear_flag(s, p, "Size corrected by the seller")
    return detail(s, p)


def scanned(s: Session, p: Product) -> Job | None:
    """The scan job behind the listing's own model, if the model is a 3D scan."""
    job = source_job(s, base_model(s, p.id))
    return job if scan.scan_of(job, s) else None


def scan_size_or_422(s: Session, p: Product, body: ProductIn):
    """size_source "scan" is only for the size the scan measured (the two floor sides in either order)."""
    mm = scan.scan_of(scanned(s, p), s)
    sent = [body.length_mm, body.width_mm, body.height_mm]
    if not mm or None in sent:
        raise HTTPException(422, "There is no 3D scan to take the size from.")
    floor = sorted(sent[:2], reverse=True) + [sent[2]]
    if any(abs(a - b) > 1 for a, b in zip(floor, mm)):
        raise HTTPException(422, "That is not the size the 3D scan measured. Type your own size instead.")


def rebuild(s: Session, p: Product, why: str) -> bool:
    m = base_model(s, p.id)
    job = s.get(Job, m.job_id) if m and m.job_id else None
    if not job or not job.raw_path or not storage.abs_path(job.raw_path).exists():
        return False
    if scan.scan_of(job, s):
        scan.settle(s, p, job, why)  # kept at its own size; the badge and flag follow the typed size
    else:
        rep = jobs.build_model(s, p, job)
        iou = jobs.mean_iou(json.loads(job.metrics_json or "{}"))
        s.add(QAReport(job_id=job.id, product_id=p.id, wl_error=rep.wl_error, hl_error=rep.hl_error, mean_iou=iou,
                       decision="review", summary=jobs.qa_summary(rep, iou, p.badge)))
        jobs.log(s, "pipeline", why, p.id, job.id, final_mm=rep.final_mm, badge=p.badge)
    # every colour takes the same size, finish and turn, so no colour shows buyers an old size
    for v in variants.colours(s, p):
        src = source_job(s, jobs.model_of(s, p.id, v.id))
        if not src or not src.raw_path or not storage.abs_path(src.raw_path).exists():
            continue
        rep = jobs.build_model(s, p, src)
        iou = jobs.mean_iou(json.loads(src.metrics_json or "{}"))
        s.add(QAReport(job_id=src.id, product_id=p.id, variant_id=v.id, wl_error=rep.wl_error, hl_error=rep.hl_error,
                       mean_iou=iou, decision="review", summary=jobs.qa_summary(rep, iou, v.badge)))
        jobs.log(s, "pipeline", f"{v.name}: {why}", p.id, src.id, final_mm=rep.final_mm, badge=v.badge)
    s.commit()
    return True


def flagged(s: Session, p: Product) -> bool:
    """True while the QA agent's doubt about the stated size is unanswered."""
    qa = s.exec(select(QAReport).where(QAReport.product_id == p.id, col(QAReport.variant_id).is_(None)).order_by(col(QAReport.id).desc())).first()
    return bool(qa and qa.decision == "flag" and p.status == "needs_action")


def clear_flag(s: Session, p: Product, why: str):
    """The seller answered the QA agent's doubt about the stated size. That answers it for the product and for
    every colour that takes the product's size. Anything that still owes a retake keeps waiting for it."""
    job = jobs.latest_job(s, p.id)
    if p.status == "needs_action" and base_model(s, p.id) and not (job and job.state == "needs_retake"):
        p.status = "review"
        s.add(p)
        jobs.log(s, "seller", why, p.id)
    for v in variants.colours(s, p):
        vjob = jobs.latest_job(s, p.id, v.id)
        if (v.status == "needs_action" and jobs.model_of(s, p.id, v.id) and jobs.stated_mm(p, v) == jobs.stated_mm(p)
                and not (vjob and vjob.state == "needs_retake")):
            v.status = "review"
            s.add(v)
            jobs.log(s, "seller", f"{v.name}: {why}", p.id)
    s.commit()


@router.post("/products/{product_id}/confirm-size")
def confirm_size(product_id: int, s: Session = Depends(get_session)):
    """The seller says the stated size is right after the QA agent questioned it."""
    p = get_product(product_id, s)
    if not flagged(s, p):
        raise HTTPException(409, "There is no size question open for this listing.")
    if scanned(s, p):
        raise HTTPException(409, "The 3D scan measured a different size. Use the scan's size, type a size that "
                                 "matches it, or scan again.")
    qa = s.exec(select(QAReport).where(QAReport.product_id == p.id, col(QAReport.variant_id).is_(None)).order_by(col(QAReport.id).desc())).first()
    s.add(QAReport(job_id=qa.job_id, product_id=p.id, wl_error=qa.wl_error, hl_error=qa.hl_error, mean_iou=qa.mean_iou,
                   decision="review", summary=qa.summary, source="rules", score=qa.score,
                   reason="The seller confirmed the stated size."))
    s.commit()
    clear_flag(s, p, "Stated size confirmed by the seller")
    return detail(s, p)


@router.delete("/products/{product_id}")
def delete_product(product_id: int, s: Session = Depends(get_session)):
    p = get_product(product_id, s)
    for table in (ModelAsset, Photo, QAReport, AgentEvent, Variant, Job):
        for row in s.exec(select(table).where(table.product_id == p.id)).all():
            s.delete(row)
    s.commit()  # children first: they point at the listing
    s.delete(p); s.commit()
    shutil.rmtree(storage.abs_path(storage.product_dir(product_id)), ignore_errors=True)
    return {"ok": True}


def read_photo(data: bytes) -> Image.Image:
    """An uploaded photo, upright (the phone's rotation applied), or a plain error for the seller."""
    if len(data) > MAX_PHOTO_BYTES:
        raise HTTPException(413, "This photo is larger than 25 MB. Choose a smaller one.")
    try:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        im.load()
    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(422, "This file is not a photo we can read. Use JPG, PNG or WebP.")
    if min(im.size) < config.MIN_PHOTO_SIDE:
        raise HTTPException(422, f"This photo is too small ({im.size[0]} × {im.size[1]} px). "
                                 f"Use one at least {config.MIN_PHOTO_SIDE} px on its shorter side.")
    return im


@router.post("/products/{product_id}/photos")
async def upload_photo(product_id: int, view: str = Form(...), file: UploadFile = File(...),
                       tilt_deg: Optional[float] = Form(None, ge=-90, le=90),
                       colour: Optional[int] = Form(None),
                       s: Session = Depends(get_session)):
    """Store a view photo and check it (capture copilot, S5). tilt_deg comes from the phone's tilt sensor at
    the moment of the shot: how far the camera pointed below level. Laptop uploads leave it out.
    colour: a colour variant's id, for that colour's photos; left out for the product's own photos."""
    p = get_product(product_id, s)
    v = get_colour(s, p, colour) if colour else None
    vid = v.id if v else None
    same = jobs.same_variant(Photo.variant_id, vid)
    if view not in ALL_VIEWS:
        raise HTTPException(422, f"view must be one of: {', '.join(ALL_VIEWS)}")
    im = read_photo(await file.read())
    stamp = int(now().timestamp() * 1000)
    d = storage.product_dir(p.id)
    folder = f"{d}/variants/{vid}" if vid else f"{d}/photos"
    rel = f"{folder}/{view}_{stamp}.jpg"
    dst = storage.abs_path(rel)
    dst.parent.mkdir(parents=True, exist_ok=True)
    rgb = im.convert("RGB")
    rgb.thumbnail((2000, 2000))  # enough for the generator (it works at 1024) and for buyers to zoom
    rgb.save(dst, quality=92)
    thumb = storage.make_thumb(rel, f"{folder}/{view}_{stamp}_thumb.jpg")
    for old in s.exec(select(Photo).where(Photo.product_id == p.id, same, Photo.view == view)).all():
        for path in (old.path, old.thumb_path):
            if path:
                storage.abs_path(path).unlink(missing_ok=True)
        s.delete(old)
    others = s.exec(select(Photo).where(Photo.product_id == p.id, same, Photo.view != view)).all()
    earlier = {}
    if agent_base.live():  # GPT compares with earlier shots; mock rules do not need them
        for x in others:
            try:
                earlier[x.view] = Image.open(storage.abs_path(x.thumb_path or x.path))
            except OSError:
                pass
    frames = {}  # where the product was in the other photos, for the same-distance check
    for x in others:
        f = ((json.loads(x.check_result) if x.check_result else {}).get("measured") or {}).get("frame")
        if f:
            frames[x.view] = f
    c = capture_copilot.check(view, rgb, tilt_deg, earlier, frames)
    check = c.dict()
    if view == "front":  # the product's colour in this photo, to check the swatch the seller picked
        check["photo_hex"] = variants.photo_hex(rgb)
        if v and not v.colour_hex:  # no colour picked yet: the swatch comes from the photo
            v.colour_hex = check["photo_hex"]
            s.add(v)
    s.add(Photo(product_id=p.id, view=view, variant_id=vid, path=rel, thumb_path=thumb, check_result=json.dumps(check)))
    tag = f"{v.name}: " if v else ""
    jobs.log(s, "capture_copilot", f"{tag}{view.capitalize()} photo accepted" if c.accept
             else f"{tag}{view.capitalize()} photo: retake suggested ({', '.join(c.issues)})",
             p.id, tokens=c.tokens, decided_by=jobs.WHO[c.source], instruction=c.instruction,
             tilt_deg=c.measured.get("tilt_deg"), note=c.note)
    s.commit()
    return detail(s, p)


@router.delete("/products/{product_id}/photos/{view}")
def delete_photo(product_id: int, view: str, colour: Optional[int] = None, s: Session = Depends(get_session)):
    p = get_product(product_id, s)
    vid = get_colour(s, p, colour).id if colour else None
    for old in s.exec(select(Photo).where(Photo.product_id == p.id, jobs.same_variant(Photo.variant_id, vid),
                                          Photo.view == view)).all():
        for path in (old.path, old.thumb_path):
            if path:
                storage.abs_path(path).unlink(missing_ok=True)
        s.delete(old)
    s.commit()
    return detail(s, p)


@router.post("/products/{product_id}/size-check")
async def size_check_photo(product_id: int, ref: Literal["card", "a4"] = Form(...), points: str = Form(...),
                           file: UploadFile = File(...), s: Session = Depends(get_session)):
    """The optional size photo: a card or A4 sheet flat on the floor against the product's front. points is the
    phone's JSON of the reference's 4 corners and the width's 2 ends (app/size_check.py). The reference is blurred
    before anything is written; the photo is not sent to GPT or the worker. Remove it with DELETE .../photos/size."""
    p = get_product(product_id, s)
    im = read_photo(await file.read())
    try:
        pts = size_check.parse_points(points)
    except ValueError as e:
        raise HTTPException(422, str(e))
    rgb = im.convert("RGB")
    rgb.thumbnail((2000, 2000))
    W, H = rgb.size
    corners = [(x * W, y * H) for x, y in pts.corners]
    try:
        mm = size_check.measure(ref, corners, [(x * W, y * H) for x, y in pts.ends])
    except ValueError as e:
        raise HTTPException(422, str(e))
    rgb = size_check.blur(rgb, corners)
    d = storage.product_dir(p.id)
    stamp = int(now().timestamp() * 1000)
    rel = f"{d}/photos/{size_check.VIEW}_{stamp}.jpg"
    dst = storage.abs_path(rel)
    dst.parent.mkdir(parents=True, exist_ok=True)
    rgb.save(dst, quality=90)
    thumb = storage.make_thumb(rel, f"{d}/photos/{size_check.VIEW}_{stamp}_thumb.jpg")
    for old in s.exec(select(Photo).where(Photo.product_id == p.id, col(Photo.variant_id).is_(None),
                                          Photo.view == size_check.VIEW)).all():
        for path in (old.path, old.thumb_path):
            if path:
                storage.abs_path(path).unlink(missing_ok=True)
        s.delete(old)
    s.add(Photo(product_id=p.id, view=size_check.VIEW, path=rel, thumb_path=thumb, check_result=json.dumps({
        "kind": "size", "ref": ref, "measured_mm": mm,
        "corners": [list(c) for c in pts.corners], "ends": [list(e) for e in pts.ends]})))
    c = size_check.compare(mm, p.length_mm, p.width_mm)
    said = "" if not c else (" (matches the typed size)" if c["match"]
                             else f" (the typed {c['side']} is {c['typed_mm'] / 10:.1f} cm)")
    jobs.log(s, "size_check", f"Width measured with a {size_check.NAMES[ref]}: {mm / 10:.1f} cm{said}", p.id,
             decided_by="Code rule", measured_mm=mm, ref=ref)
    s.commit()
    return detail(s, p)


@router.post("/products/{product_id}/scan")
def upload_scan(product_id: int, file: UploadFile = File(...), app: Optional[str] = Form(None),
                s: Session = Depends(get_session)):
    """A 3D scan from the TrueSize Scan iPhone app (Apple Object Capture with LiDAR): a GLB at real size in metres.
    It becomes the listing's own model as it is, without the 3D generator; code compares its size with the typed
    one (app/scan.py). app: the app's name and version, for the timeline. A plain def: reading and squaring up a
    large scan takes seconds, so it runs in FastAPI's thread pool instead of holding up every other request."""
    p = get_product(product_id, s)
    job = jobs.latest_job(s, p.id)
    if job and job.state in jobs.ACTIVE:
        raise HTTPException(409, "A 3D model is being made or changed for this listing. Wait for it, or cancel it, "
                                 "before adding a scan.")
    data = file.file.read(scan.MAX_BYTES + 1)
    try:
        scan.store(s, p, data, app)
    except scan.ScanError as e:
        raise HTTPException(413 if len(data) > scan.MAX_BYTES else 422, str(e))
    return detail(s, p)


def start_job(s: Session, p: Product):
    missing = jobs.missing_for_generate(s, p)
    if missing:
        raise HTTPException(409, "Not ready yet: " + "; ".join(missing) + ".")
    job = jobs.latest_job(s, p.id)
    if job and job.state in jobs.ACTIVE:
        raise HTTPException(409, "A 3D model is already being generated for this listing.")
    jobs.create_job(s, p)


@router.post("/products/{product_id}/generate")
def generate(product_id: int, s: Session = Depends(get_session)):
    p = get_product(product_id, s)
    start_job(s, p)
    return detail(s, p)


@router.post("/products/{product_id}/regenerate")
def regenerate(product_id: int, s: Session = Depends(get_session)):
    """Same photos, new random seed. The current model stays until the new one arrives."""
    p = get_product(product_id, s)
    start_job(s, p)
    return detail(s, p)


@router.post("/products/{product_id}/cancel")
def cancel(product_id: int, s: Session = Depends(get_session)):
    p = get_product(product_id, s)
    job = jobs.latest_job(s, p.id)
    if not job or job.state not in jobs.ACTIVE:
        raise HTTPException(409, "Nothing is being generated for this listing.")
    if job.state == "codex":  # a Codex edit on this computer: stop it, and give the listing back as it was
        from .. import codex_local
        codex_local.stop(job.id)
        jobs.fail(s, job, "Cancelled by the seller", seller_text="Cancelled. Your listing is unchanged.")
        return detail(s, p)
    job.state, job.error = "failed", "Cancelled by the seller"
    p.status = "review" if base_model(s, p.id) else "draft"
    s.add(job); s.add(p)
    jobs.log(s, "pipeline", "Generation cancelled by the seller", p.id, job.id)
    s.commit()
    return detail(s, p)


@router.get("/products/{product_id}/job")
def job_status(product_id: int, s: Session = Depends(get_session)):
    jobs.requeue_stale(s)
    p = get_product(product_id, s)
    return {"status": p.status, "job": job_json(s, jobs.latest_job(s, p.id)), "worker_online": jobs.worker_online(s)}


class Orient(BaseModel):
    steps: int = Field(ge=-3, le=3)


@router.post("/products/{product_id}/orient")
def orient(product_id: int, body: Orient, s: Session = Depends(get_session)):
    p = get_product(product_id, s)
    p.rotate_steps = (p.rotate_steps + body.steps) % 4
    s.add(p); s.commit()
    if not rebuild(s, p, "Model turned by the seller"):
        raise HTTPException(409, "There is no generated model to turn yet.")
    return detail(s, p)


@router.post("/products/{product_id}/publish")
def publish(product_id: int, s: Session = Depends(get_session)):
    p = get_product(product_id, s)
    m = base_model(s, p.id)
    if not m:
        raise HTTPException(409, "Generate the 3D model before publishing.")
    if is_sample(source_job(s, m)):
        raise HTTPException(409, "This is a sample model from the test generator, not one built from your photos. "
                                 "Run the Colab worker for a real model before publishing.")
    if not p.title.strip() or p.price <= 0:
        raise HTTPException(409, "Add a product name and a price before publishing.")
    job = jobs.latest_job(s, p.id)
    if job and job.state in jobs.ACTIVE:
        raise HTTPException(409, "Wait for the new 3D model to finish, or cancel it, before publishing.")
    if job and job.state == "needs_retake":
        raise HTTPException(409, "The quality check asked for a new photo. Retake it and generate again before publishing.")
    if flagged(s, p):
        raise HTTPException(409, "The quality check questioned the stated size. Correct it or confirm it before publishing.")
    c = scan.summary(s, p)
    if c and c["match"] is False:  # whatever the status: a live listing that was taken offline included
        raise HTTPException(409, "Your 3D scan and the size you typed differ. Use the scan's size, correct the size, "
                                 "or scan again before publishing.")
    p.status = "live"
    s.add(p)
    names = publish_colours(s, p)  # colours that wait for the seller go live with the listing
    jobs.log(s, "seller", "Published by the seller" + (f", with {', '.join(names)}" if names else ""), p.id)
    s.commit()
    return detail(s, p)


@router.post("/products/{product_id}/colours")
def add_colour(product_id: int, body: ColourIn, s: Session = Depends(get_session)):
    """A new colour of this product. Its photos and 3D model follow; it goes live only on the seller's click."""
    p = get_product(product_id, s)
    if not (body.name or "").strip():
        raise HTTPException(422, "Enter a name for the colour")
    hexv = hex_or_422(body.colour_hex)
    try:
        v = variants.add_colour(s, p, body.name, hexv)
    except ValueError as e:
        raise HTTPException(409, str(e))
    jobs.log(s, "seller", f"Colour added by the seller: {v.name}", p.id)
    s.commit()
    return {**detail(s, p), "colour_id": v.id}


@router.patch("/products/{product_id}/colours/{colour_id}")
def update_colour(product_id: int, colour_id: int, body: ColourIn, s: Session = Depends(get_session)):
    p = get_product(product_id, s)
    v = get_colour(s, p, colour_id)
    data = body.model_dump(exclude_unset=True)
    hexv = (hex_or_422(data["colour_hex"]) or "") if "colour_hex" in data else None  # "" clears it
    try:
        variants.update(s, p, v, name=data.get("name"), colour_hex=hexv)
    except ValueError as e:
        raise HTTPException(409 if "already" in str(e) else 422, str(e))
    return detail(s, p)


@router.delete("/products/{product_id}/colours/{colour_id}")
def remove_colour(product_id: int, colour_id: int, s: Session = Depends(get_session)):
    p = get_product(product_id, s)
    try:
        variants.remove(s, p, get_colour(s, p, colour_id))
    except ValueError as e:
        raise HTTPException(409, str(e))
    return detail(s, p)


@router.post("/products/{product_id}/colours/{colour_id}/generate")
def generate_colour(product_id: int, colour_id: int, s: Session = Depends(get_session)):
    p = get_product(product_id, s)
    try:
        variants.generate(s, p, get_colour(s, p, colour_id))
    except ValueError as e:
        raise HTTPException(409, f"Not ready yet: {e}.")
    return detail(s, p)


@router.post("/products/{product_id}/colours/{colour_id}/cancel")
def cancel_colour(product_id: int, colour_id: int, s: Session = Depends(get_session)):
    p = get_product(product_id, s)
    try:
        variants.cancel(s, p, get_colour(s, p, colour_id))
    except ValueError as e:
        raise HTTPException(409, str(e))
    return detail(s, p)


@router.post("/products/{product_id}/publish-colours")
def publish_new_colours(product_id: int, s: Session = Depends(get_session)):
    """A live listing: show buyers the colours that finished after it was published."""
    p = get_product(product_id, s)
    if p.status != "live":
        raise HTTPException(409, "Publish the listing first. Its waiting colours go live with it.")
    names = publish_colours(s, p)
    if not names:
        raise HTTPException(409, "No colour is waiting to be published.")
    jobs.log(s, "seller", f"Colours published by the seller: {', '.join(names)}", p.id)
    s.commit()
    return detail(s, p)


@router.post("/products/{product_id}/unpublish")
def unpublish(product_id: int, s: Session = Depends(get_session)):
    p = get_product(product_id, s)
    if p.status != "live":
        raise HTTPException(409, "This listing is not live.")
    p.status = "review"
    s.add(p)
    jobs.log(s, "seller", "Taken offline by the seller", p.id)
    s.commit()
    return detail(s, p)


@router.get("/products/{product_id}/timeline")
def timeline(product_id: int, s: Session = Depends(get_session)):
    get_product(product_id, s)
    events = s.exec(select(AgentEvent).where(AgentEvent.product_id == product_id).order_by(col(AgentEvent.id))).all()
    return {"items": [{"id": e.id, "agent": e.agent, "decision": e.decision, "detail": json.loads(e.detail_json or "{}"),
                       "tokens": e.tokens, "at": jobs.aware(e.at).isoformat(), "job_id": e.job_id} for e in events]}


# ------------------------------------------------------------------------------------------------ refine chat (3b)

def refine_state(s: Session, p: Product, colour: Optional[int]):
    vid = get_colour(s, p, colour).id if colour else None
    turns = refine.history(s, p, vid)
    return {"turns": [{"id": t["id"], "role": t["role"], "text": t["text"], "job_id": t["job_id"],
                       "point": json.loads(t["point_json"]) if t["point_json"] else None,
                       "images": [storage.url(x) for x in json.loads(t["images_json"] or "[]")],
                       "at": jobs.aware(t["at"]).isoformat()} for t in refine.shown_turns(turns)],
            "versions": refine.versions_of(s, p, vid),
            "status": (get_colour(s, p, colour) if colour else p).status,
            "job": job_json(s, jobs.latest_job(s, p.id, vid)),
            "agent_mode": "live" if agent_base.live() else "mock", "worker_online": jobs.worker_online(s)}


@router.get("/products/{product_id}/refine")
def refine_chat(product_id: int, colour: Optional[int] = None, s: Session = Depends(get_session)):
    return refine_state(s, get_product(product_id, s), colour)


def _vector(text: Optional[str], name: str) -> Optional[list[float]]:
    if not text:
        return None
    try:
        v = [float(x) for x in json.loads(text)]
        assert len(v) == 3 and all(abs(x) < 100 for x in v)
        return v
    except Exception:
        raise HTTPException(422, f"{name} must be three numbers")


MAX_CHAT_PHOTOS = 4


@router.post("/products/{product_id}/refine")
async def refine_message(product_id: int, message: str = Form("", max_length=600), point: Optional[str] = Form(None),
                         normal: Optional[str] = Form(None), radius_mm: float = Form(10.0, ge=2, le=100),
                         colour: Optional[int] = Form(None), detail_photos: list[UploadFile] = File(default=[]),
                         s: Session = Depends(get_session)):
    """One seller message. Close-up photos (pasted, dropped or picked, up to 4) are stored as view "detail"."""
    p = get_product(product_id, s)
    vid = get_colour(s, p, colour).id if colour else None
    photos = [f for f in detail_photos if f is not None and f.filename]
    if len(photos) > MAX_CHAT_PHOTOS:
        raise HTTPException(422, f"Send at most {MAX_CHAT_PHOTOS} photos in one message")
    if not message.strip() and not photos:
        raise HTTPException(422, "Write what should change, or add a photo")
    saved = []
    for f in photos:
        data = await f.read()
        if len(data) > MAX_PHOTO_BYTES:
            raise HTTPException(413, "The photo is too large")
        tmp = config.DATA_DIR / f"upload_detail_{p.id}"
        tmp.write_bytes(data)
        try:
            n = len(s.exec(select(Photo).where(Photo.product_id == p.id, Photo.view == "detail")).all())
            rel = storage.save_photo(tmp, f"{storage.product_dir(p.id)}/photos/detail_{n + 1}.jpg")
        except (UnidentifiedImageError, OSError):
            raise HTTPException(422, "One of the files is not a photo")
        finally:
            tmp.unlink(missing_ok=True)
        s.add(Photo(product_id=p.id, variant_id=vid, view="detail", path=rel))
        s.commit()
        saved.append(rel)
    text = message.strip() or "Here is a close-up photo."
    out = refine.run(s, p, vid, text, _vector(point, "point"), _vector(normal, "normal"), radius_mm,
                     bool(saved), images=saved)
    s.refresh(p)
    return {**out, **refine_state(s, p, colour)}


@router.post("/products/{product_id}/versions/{job_id}/use")
def use_version(product_id: int, job_id: int, colour: Optional[int] = None, s: Session = Depends(get_session)):
    p = get_product(product_id, s)
    vid = get_colour(s, p, colour).id if colour else None
    job = s.get(Job, job_id)
    if not job or job.product_id != p.id or job.variant_id != vid or not job.raw_path:
        raise HTTPException(404, "No such version")
    if not storage.abs_path(job.raw_path).exists():
        raise HTTPException(410, "That version's file is gone")
    refine.use_version(s, p, job)
    return refine_state(s, p, colour)


@router.get("/products/{product_id}/versions/{job_id}/compare")
def compare_version(product_id: int, job_id: int, s: Session = Depends(get_session)):
    """Before and after as two true-size models, with the changed area painted orange on each."""
    p = get_product(product_id, s)
    job = s.get(Job, job_id)
    if not job or job.product_id != p.id or not job.raw_path:
        raise HTTPException(404, "No such version")
    try:
        return refine.compare_json(s, p, job)
    except ValueError as e:
        raise HTTPException(409, str(e))
