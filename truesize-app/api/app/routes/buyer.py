"""Buyer-facing API: catalogue, product page, fit check, floor-plan reader, site status."""
import hashlib
import io
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from PIL import Image, ImageOps
from pydantic import BaseModel, Field
from sqlmodel import Session, col, func, select

from .. import config, jobs, refine, scan, size_check, storage
from ..agents import base as agent_base
from ..agents import fit_assistant, plan_reader
from ..db import get_session
from ..geometry import fit
from ..models import ModelAsset, Product, QAReport, Variant, WorkerSeen, now
from ..variants import front_hex

router = APIRouter(prefix="/api")

VIEW_ORDER = ["front", "left", "back", "right", "top", "bottom"]

BADGES = {
    "verified": {
        "label": "TrueSize Verified",
        "short": "Shape and size checked against the seller's photos and stated size.",
    },
    "corrected": {
        "label": "Size corrected",
        "short": "The 3D model was adjusted to match the seller's stated size.",
    },
    "stated": {
        "label": "Seller-stated size",
        "short": "The size comes from the seller and could not be checked.",
    },
}

# when the model is the seller's 3D scan (app/scan.py): the scan is the measurement, nothing was resized
SCAN_BADGES = {
    "verified": {
        "label": "TrueSize Verified",
        "short": "Measured by a 3D scan (LiDAR). It matches the seller's stated size.",
    },
    "stated": {
        "label": "Seller-stated size",
        "short": "The seller's 3D scan measured a different size from the one stated.",
    },
}


def _base_model(s: Session, product_id: int) -> ModelAsset | None:
    return s.exec(
        select(ModelAsset)
        .where(ModelAsset.product_id == product_id, col(ModelAsset.variant_id).is_(None))
        .order_by(col(ModelAsset.id).desc())
    ).first()


def _model_json(a: ModelAsset | None):
    if not a:
        return None
    return {
        "glb_url": storage.view_url(a.glb_path),
        "usdz_url": storage.url(a.usdz_path),
        "length_mm": a.length_mm, "width_mm": a.width_mm, "height_mm": a.height_mm,
    }


def _card(s: Session, p: Product):
    m = _base_model(s, p.id)
    return {
        "id": p.id, "title": p.title, "category": p.category, "price": p.price, "sold": p.sold,
        "cover_url": storage.url(p.cover_path), "badge": size_check.badge(s, p, p.badge), "has_3d": m is not None,
        "size_mm": [m.length_mm, m.width_mm, m.height_mm] if m else None,
    }


@router.get("/products")
def list_products(q: str = "", category: str = "", s: Session = Depends(get_session)):
    stmt = select(Product).where(Product.status == "live")
    if q.strip():
        for word in q.split():
            stmt = stmt.where(col(Product.title).icontains(word))
    if category:
        stmt = stmt.where(Product.category == category)
    items = s.exec(stmt.order_by(col(Product.id).desc())).all()
    return {"items": [_card(s, p) for p in items]}


@router.get("/categories")
def categories(s: Session = Depends(get_session)):
    counts = dict(s.exec(
        select(Product.category, func.count()).where(Product.status == "live").group_by(Product.category)
    ).all())
    return {"items": [{"name": c, "count": counts.get(c, 0)} for c in config.CATEGORIES]}


@router.get("/products/{product_id}")
def get_product(product_id: int, s: Session = Depends(get_session)):
    p = s.get(Product, product_id)
    if not p or p.status != "live":
        raise HTTPException(404, "Product not found")
    photos = _gallery(jobs.own_photos(s, p.id))
    variants = s.exec(select(Variant).where(Variant.product_id == p.id).order_by(col(Variant.id))).all()
    qa = jobs.latest_report(s, p.id)
    measured = size_check.summary(s, p, with_photo=False)
    scanned = scan.summary(s, p)
    shown = p.badge if scanned else size_check.shown_badge(p.badge, measured)
    return {
        "id": p.id, "title": p.title, "category": p.category, "price": p.price, "sold": p.sold,
        "stock": p.stock, "description": p.description, "finish": p.finish,
        "cover_url": storage.url(p.cover_path),
        "stated_mm": [p.length_mm, p.width_mm, p.height_mm] if p.length_mm else None,
        "badge": shown,
        "badge_info": (SCAN_BADGES if scanned else BADGES).get(shown or ""),
        # "scan" when the 3D model is the seller's LiDAR scan at its measured size, else None
        "measured_by": "scan" if scanned else None,
        "scan": None if not scanned else {k: scanned[k] for k in ("scan_mm", "typed_mm", "match", "tolerance")},
        # the seller's optional card or A4 photo: the width measured on the floor against the typed size
        "size_check": measured,
        # no swatch picked: the colour of the front photo, as the seller's colour picker says
        "colour_name": p.colour_name, "colour_hex": p.colour_hex or front_hex(s, p, None), "credit": p.credit,
        "photos": photos,
        "model": _model_json(_base_model(s, p.id)),
        # only colours whose own model is finished are offered to buyers
        "variants": [_variant_json(s, p, v) for v in variants
                     if v.status == "ready" and jobs.model_of(s, p.id, v.id)],
        "qa": _qa_json(qa),
        "edits": refine.edits_in(s, p),  # "Edited by seller" on the badge sheet: what was changed in the chat
    }


def _gallery(photos) -> list[dict]:
    photos = sorted((x for x in photos if x.view in VIEW_ORDER), key=lambda x: VIEW_ORDER.index(x.view))
    return [{"view": x.view, "url": storage.url(x.path), "thumb_url": storage.url(x.thumb_path or x.path)}
            for x in photos]


def _qa_json(qa: QAReport | None):
    return None if not qa else {
        "wl_error": qa.wl_error, "hl_error": qa.hl_error, "mean_iou": qa.mean_iou,
        "decision": qa.decision, "summary": qa.summary,
        "tolerance": config.RATIO_TOLERANCE, "min_iou": config.VERIFIED_MIN_IOU,
    }


def _variant_json(s: Session, p: Product, v: Variant) -> dict:
    """A colour (or size) variant with its own model, badge, photos and quality report."""
    shown = size_check.badge(s, p, v.badge)  # the product's size photo counts for every colour
    return {
        "id": v.id, "kind": v.kind, "name": v.name, "colour_hex": v.colour_hex or front_hex(s, p, v.id),
        "stated_mm": list(jobs.stated_mm(p, v) or []) or None,
        "badge": shown, "badge_info": BADGES.get(shown or ""),
        "model": _model_json(jobs.model_of(s, p.id, v.id)),
        "photos": _gallery(jobs.own_photos(s, p.id, v.id)),
        "qa": _qa_json(jobs.latest_report(s, p.id, v.id)),
        "edits": refine.edits_in(s, p, v.id),
    }


class SpaceIn(BaseModel):
    width: Optional[float] = None
    depth: Optional[float] = None
    height: Optional[float] = None


class FitIn(BaseModel):
    question: Optional[str] = Field(default=None, max_length=fit_assistant.MAX_TEXT)
    space_mm: Optional[SpaceIn] = None  # the number boxes; they win over the sentence
    variant_id: Optional[int] = None  # the colour on screen; None = the product's own


@router.post("/products/{product_id}/fit")
def fit_check(product_id: int, body: FitIn, s: Session = Depends(get_session)):
    """Fit check (B9): will the product fit the buyer's space? GPT or code rules read the sentence into numbers;
    fit_calc decides and words the answer from the size measured on the model, never the seller's typed numbers."""
    p = s.get(Product, product_id)
    if not p or p.status != "live":
        raise HTTPException(404, "Product not found")
    v = None
    if body.variant_id is not None:
        v = s.get(Variant, body.variant_id)
        if not v or v.product_id != p.id or v.status != "ready" or not jobs.model_of(s, p.id, v.id):
            raise HTTPException(404, "This colour is not available")
    m = jobs.model_of(s, p.id, v.id) if v else _base_model(s, p.id)
    if not m or not jobs.stated_mm(p, v):
        raise HTTPException(409, "The seller has not entered a measured size, so the fit cannot be checked.")

    question = (body.question or "").strip()
    if body.space_mm and body.space_mm.width is not None:
        dims, source, tokens, note = body.space_mm.model_dump(), "form", 0, None
    elif question:
        r = fit_assistant.read(question)
        dims, source, tokens, note = r.dims(), r.source, r.tokens, r.note
    else:
        raise HTTPException(422, "Describe your space, or type its width")

    product = (m.length_mm, m.width_mm, m.height_mm)
    if dims["width"] is None:
        out = {"fits": None, "space_mm": dims,
               "product_mm": dict(zip(("length", "width", "height"), (round(x, 1) for x in product))),
               "clearance_mm": config.FIT_CLEARANCE_MM, "turned": False, "turning_helps": False, "spare_mm": None,
               "answer": fit.NEED_WIDTH}
    else:
        try:
            res = fit.fit_calc(fit.Space(**dims), product, config.FIT_CLEARANCE_MM)
        except ValueError as e:
            raise HTTPException(422, str(e))
        out = {**fit.as_json(res), "answer": fit.answer(res)}
    out["source"] = source
    tag = f"{v.name}: " if v else ""
    jobs.log(s, "fit_assistant", f"{tag}Fit check: {out['answer']}" if out["fits"] is not None
             else f"{tag}Fit check: the width of the space was not found", p.id, tokens=tokens,
             decided_by=jobs.WHO.get(source, "Typed numbers"), space_mm=out["space_mm"], note=note)
    s.commit()
    return out


MAX_PLAN_BYTES = 25 * 1024 * 1024
MAX_PLAN_PIXELS = 40_000_000  # a 40-megapixel photo; larger pictures are refused before they are decoded


@router.post("/rooms/read-plan")
def read_plan(plan: UploadFile = File(...)):
    """Floor-plan reader (My room): the rooms and sizes written on a picture of the buyer's plan. Stores nothing:
    the picture is read and dropped, and the buyer checks each size before the room is made in their browser.
    A plain def, so the GPT call runs off the event loop."""
    data = plan.file.read(MAX_PLAN_BYTES + 1)
    if len(data) > MAX_PLAN_BYTES:
        raise HTTPException(413, "This picture is larger than 25 MB. Choose a smaller one.")
    try:
        im = Image.open(io.BytesIO(data))
        if im.width * im.height > MAX_PLAN_PIXELS:
            raise HTTPException(413, "This picture has too many pixels. Use a screenshot of the plan.")
        im = plan_reader.flatten(ImageOps.exif_transpose(im))
    except HTTPException:
        raise
    except Exception:  # Pillow raises many kinds of error on broken files and odd EXIF data
        raise HTTPException(422, "This file is not a picture we can read. Use a photo or a screenshot of the plan "
                                 "(JPG, PNG or WebP).")
    try:
        r = plan_reader.read(im, key=hashlib.sha256(data).hexdigest())
    except plan_reader.Busy:
        raise HTTPException(429, "Many plans have been read in the last hour. Type the size below, or try again later.")
    except agent_base.AgentError:
        raise HTTPException(503, "The plan could not be read right now. Type the size below instead.")
    return {**r.dict(), "agent_mode": "live" if agent_base.live() else "mock"}


@router.get("/status")
def status(s: Session = Depends(get_session)):
    seen = s.get(WorkerSeen, 1)
    online = False
    if seen:
        at = seen.at if seen.at.tzinfo else seen.at.replace(tzinfo=now().tzinfo)
        online = now() - at < timedelta(seconds=config.WORKER_ONLINE_SECONDS)
    return {
        "ok": True,
        "worker_online": online,
        "agent_mode": config.AGENT_MODE,
        "public_url": config.public_url(),
        "products_live": s.exec(select(func.count()).select_from(Product).where(Product.status == "live")).one(),
    }
