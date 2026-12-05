"""Colour variants (docs/01 S10, B7). Each colour is built from its own photos by its own generation job, so a
multi-colour product looks right in every colour. The product's own photos and model are its first colour.

The seller adds colours on the review page (routes/seller.py, /colours); tools/import_abo_variants.py uses the
same functions for the demo set.
"""
import json
import shutil

import numpy as np
from PIL import Image
from sqlmodel import Session, col, select

from . import config, jobs, storage
from .models import AgentEvent, Job, ModelAsset, Photo, Product, QAReport, Variant

HEX = "0123456789abcdef"
# CIE76 colour difference above which the seller's colour and the photos' colour are told apart. Starting value:
# indoor light makes photos darker or warmer, so the limit is wide and only a clearly different colour warns.
DIFFERS_DELTA_E = 30


def clean_hex(value: str | None) -> str | None:
    """'#7A7A6E', '7a7a6e' or '#7a7' -> '#7a7a6e'. Anything else -> None."""
    v = (value or "").strip().lower().lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    return f"#{v}" if len(v) == 6 and all(c in HEX for c in v) else None


def photo_hex(im: Image.Image) -> str:
    """The product's colour in a photo: the median inside the cut-out model's mask (app/framing.py). Without that
    model (tests, or FRAMING=off), colour_of(), which suits a plain light background."""
    from . import framing  # loads onnxruntime only when used
    rgb = framing.product_colour(im)
    return "#" + "".join(f"{v:02x}" for v in rgb) if rgb else colour_of(im)


def _lab(hexv: str) -> tuple[float, float, float]:
    """sRGB hex to CIE Lab (D65)."""
    def lin(c):
        return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    r, g, b = (lin(int(hexv[i:i + 2], 16) / 255) for i in (1, 3, 5))
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


def delta_e(a: str, b: str) -> float:
    return float(np.linalg.norm(np.subtract(_lab(a), _lab(b))))


def differs(chosen: str | None, from_photos: str | None) -> bool:
    """True when the colour the seller chose is clearly not the colour in their photos."""
    return bool(chosen and from_photos and delta_e(chosen, from_photos) > DIFFERS_DELTA_E)


def colour_of(im: Image.Image) -> str:
    """A swatch colour from a product photo on a plain light background: the median of the pixels that are
    clearly not background. Good enough for a swatch; the model itself carries the real texture."""
    small = im.convert("RGB").copy()
    small.thumbnail((160, 160))
    px = np.asarray(small).reshape(-1, 3)
    keep = px[px.min(axis=1) < 225]  # drop the white or light-grey studio background
    if len(keep) >= 50:
        px = keep
    return "#" + "".join(f"{int(v):02x}" for v in np.median(px, axis=0).round())


def front_hex(s: Session, p: Product, vid: int | None) -> str | None:
    """The colour read from the front photo of the product (vid None) or of one colour, stored with the photo check
    when it was uploaded."""
    ph = s.exec(select(Photo).where(Photo.product_id == p.id, jobs.same_variant(Photo.variant_id, vid),
                                    Photo.view == "front")).first()
    try:
        return json.loads(ph.check_result).get("photo_hex") if ph and ph.check_result else None
    except ValueError:
        return None


def name_taken(s: Session, p: Product, name: str, skip: Variant | None = None) -> bool:
    """One name per colour, ignoring case. The product's own colour counts too, so buyers never see two "Grey"."""
    taken = {x.name.lower() for x in colours(s, p) if not skip or x.id != skip.id}
    if p.colour_name:
        taken.add(p.colour_name.lower())
    return name.lower() in taken


def add_colour(s: Session, p: Product, name: str, colour_hex: str | None = None) -> Variant:
    name = name.strip()[:60]
    if not name:
        raise ValueError("A colour needs a name")
    if name_taken(s, p, name):
        raise ValueError(f"This listing already has the colour {name}")
    v = Variant(product_id=p.id, kind="colour", name=name, colour_hex=clean_hex(colour_hex))
    s.add(v); s.commit(); s.refresh(v)
    return v


def save_photo(s: Session, p: Product, view: str, im: Image.Image, variant: Variant | None = None) -> Photo:
    """Store one view photo for the product (variant None) or for one colour, replacing an earlier one."""
    if view not in config.SIDE_VIEWS + config.EXTRA_VIEWS:
        raise ValueError(f"Unknown view {view}")
    vid = variant.id if variant else None
    base = f"{storage.product_dir(p.id)}/" + (f"variants/{vid}/{view}" if vid else f"photos/{view}")
    rel, thumb_rel = f"{base}.jpg", f"{base}_thumb.jpg"
    for old in s.exec(select(Photo).where(Photo.product_id == p.id, Photo.view == view,
                                          jobs.same_variant(Photo.variant_id, vid))).all():
        s.delete(old)
    dst = storage.abs_path(rel)
    dst.parent.mkdir(parents=True, exist_ok=True)
    rgb = im.convert("RGB")
    rgb.thumbnail((2000, 2000))
    rgb.save(dst, quality=92)
    ph = Photo(product_id=p.id, view=view, path=rel, thumb_path=storage.make_thumb(rel, thumb_rel), variant_id=vid)
    s.add(ph); s.commit()
    return ph


def missing(s: Session, p: Product, v: Variant) -> list[str]:
    have = {x.view for x in jobs.own_photos(s, p.id, v.id)}
    lack = [x for x in config.SIDE_VIEWS if x not in have]
    out = [f"Add the {', '.join(lack)} photo{'s' if len(lack) > 1 else ''} for {v.name}"] if lack else []
    if not jobs.stated_mm(p, v):
        out.append("Enter the product's length, width and height")
    return out


def generate(s: Session, p: Product, v: Variant):
    lack = missing(s, p, v)
    if lack:
        raise ValueError("; ".join(lack))
    active = jobs.latest_job(s, p.id, v.id)
    if active and active.state in jobs.ACTIVE:
        raise ValueError(f"{v.name} is already being generated")
    return jobs.create_job(s, p, variant=v)


def colours(s: Session, p: Product) -> list[Variant]:
    return s.exec(select(Variant).where(Variant.product_id == p.id, Variant.kind == "colour")
                  .order_by(col(Variant.id))).all()


def update(s: Session, p: Product, v: Variant, name: str | None = None, colour_hex: str | None = None):
    """Rename a colour or change its swatch. The model is not touched."""
    if name is not None:
        name = name.strip()[:60]
        if not name:
            raise ValueError("A colour needs a name")
        if name != v.name and name_taken(s, p, name, skip=v):
            raise ValueError(f"This listing already has the colour {name}")
        v.name = name
    if colour_hex is not None:
        v.colour_hex = clean_hex(colour_hex)
    s.add(v); s.commit()


def cancel(s: Session, p: Product, v: Variant):
    job = jobs.latest_job(s, p.id, v.id)
    if not job or job.state not in jobs.ACTIVE:
        raise ValueError(f"Nothing is being generated for {v.name}")
    job.state, job.error = "failed", "Cancelled by the seller"
    v.status = "review" if jobs.model_of(s, p.id, v.id) else "draft"
    s.add(job); s.add(v)
    jobs.log(s, "pipeline", f"{v.name}: generation cancelled by the seller", p.id, job.id)
    s.commit()


def remove(s: Session, p: Product, v: Variant):
    """Delete a colour with its photos, jobs, models and quality reports. The timeline keeps its entries."""
    job = jobs.latest_job(s, p.id, v.id)
    if job and job.state in jobs.ACTIVE:
        raise ValueError(f"{v.name} is being generated. Cancel it first.")
    d = storage.product_dir(p.id)
    rows = [*s.exec(select(QAReport).where(QAReport.variant_id == v.id)),
            *s.exec(select(ModelAsset).where(ModelAsset.variant_id == v.id)),
            *s.exec(select(Photo).where(Photo.variant_id == v.id))]
    for x in rows:
        for path in (getattr(x, "glb_path", None), getattr(x, "path", None), getattr(x, "thumb_path", None)):
            if path:
                storage.abs_path(path).unlink(missing_ok=True)
        s.delete(x)
    for j in s.exec(select(Job).where(Job.variant_id == v.id)).all():
        for e in s.exec(select(AgentEvent).where(AgentEvent.job_id == j.id)).all():
            e.job_id = None  # keep the history, drop the link to the deleted job
            s.add(e)
        shutil.rmtree(storage.abs_path(f"{d}/jobs/{j.id}"), ignore_errors=True)
        s.delete(j)
    s.commit()
    shutil.rmtree(storage.abs_path(f"{d}/variants/{v.id}"), ignore_errors=True)
    jobs.log(s, "seller", f"Colour removed by the seller: {v.name}", p.id)
    s.delete(v); s.commit()
