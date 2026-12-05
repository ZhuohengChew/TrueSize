"""Size check (seller, optional): one photo with a bank card or an A4 sheet lying flat on the floor, its long side
against the bottom of the product's longest side (the front of a sofa or an ottoman). The reference's real size turns floor pixels into millimetres, so the
product's width where it meets the floor is measured, not only typed. It is compared with the longer typed floor
side, the one buyers see as "Width". Code only (numpy and PIL), no GPT: the
card is blurred before the photo is stored, and the photo never goes to GPT or to the 3D generator.

Points come from the seller's phone as fractions (0 to 1) of the upright photo:
  corners: the reference's corners in the order far left, far right, near right, near left. "Far" is the long
           edge against the product, so the reference's long side runs along the product.
  ends:    the left and right ends of the product's longest side, where it meets the floor.
The phone works out the same width while the seller drags the points (web/lib/sizeCheck.ts); this file decides.
"""
import json
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from sqlmodel import Session, col, select

from . import config, storage
from .models import Photo, Product

VIEW = "size"
REFS = {"card": (85.60, 53.98), "a4": (297.0, 210.0)}  # mm, long side first (ISO/IEC 7810 ID-1, ISO 216 A4)
NAMES = {"card": "card", "a4": "A4 sheet"}
MIN_AREA = 0.0004  # of the photo: a smaller outline is too few pixels to measure from
BLUR_GROW = 0.18   # the blurred patch reaches this far past the outline, for corners placed a little inside


@dataclass
class Points:
    corners: list[tuple[float, float]]
    ends: list[tuple[float, float]]


def parse_points(raw: str) -> Points:
    """The phone's JSON: {"corners": [[x, y] x 4], "ends": [[x, y] x 2]}, each value 0 to 1."""
    try:
        d = json.loads(raw)
        corners = [(float(x), float(y)) for x, y in d["corners"]]
        ends = [(float(x), float(y)) for x, y in d["ends"]]
    except (ValueError, TypeError, KeyError):
        raise ValueError("The marked points could not be read. Mark the card again.")
    if len(corners) != 4 or len(ends) != 2:
        raise ValueError("Mark the 4 corners of the card and the 2 ends of the width.")
    if not all(-0.01 <= v <= 1.01 for pt in corners + ends for v in pt):
        raise ValueError("A marked point is outside the photo. Drag it back onto the photo.")
    check_outline(corners)
    if np.hypot(ends[1][0] - ends[0][0], ends[1][1] - ends[0][1]) < 0.02:
        raise ValueError("The two ends of the width are on top of each other. Drag them to the product's sides.")
    return Points(corners, ends)


def check_outline(corners: list[tuple[float, float]]):
    """The outline must be a real four-sided shape, its corners going round in order (no crossed sides)."""
    pts = np.asarray(corners, dtype=float)
    turns = []
    for i in range(4):
        a, b, c = pts[i], pts[(i + 1) % 4], pts[(i + 2) % 4]
        e1, e2 = b - a, c - b
        turns.append(e1[0] * e2[1] - e1[1] * e2[0])
    if not (all(t > 0 for t in turns) or all(t < 0 for t in turns)):
        raise ValueError("The card's outline crosses itself. Drag each corner onto its own corner of the card.")
    x, y = pts[:, 0], pts[:, 1]
    area = 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
    if area < MIN_AREA:
        raise ValueError("The card's outline is too small to measure from. Move closer, or use an A4 sheet.")


def homography(src, dst) -> np.ndarray:
    """The 3 x 3 matrix that maps 4 photo points onto 4 floor points (direct linear transform)."""
    a, b = [], []
    for (x, y), (u, v) in zip(src, dst):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    h = np.linalg.solve(np.asarray(a, dtype=float), np.asarray(b, dtype=float))
    return np.append(h, 1.0).reshape(3, 3)


def to_floor(h: np.ndarray, pt) -> np.ndarray:
    x, y, w = h @ np.array([pt[0], pt[1], 1.0])
    return np.array([x / w, y / w])


def measure(ref: str, corners_px, ends_px) -> float:
    """The width between the two ends, in mm on the floor."""
    long_mm, short_mm = REFS[ref]
    floor = [(0.0, 0.0), (long_mm, 0.0), (long_mm, short_mm), (0.0, short_mm)]
    try:
        h = homography(corners_px, floor)
        a, b = to_floor(h, ends_px[0]), to_floor(h, ends_px[1])
    except np.linalg.LinAlgError:
        raise ValueError("The card's outline could not be measured. Mark its corners again.")
    mm = float(np.hypot(*(b - a)))
    if not np.isfinite(mm) or mm < 1 or mm > 5000:
        raise ValueError("That width could not be measured. Check that the card lies flat on the floor, "
                         "then mark it again.")
    return round(mm, 1)


def blur(im: Image.Image, corners_px) -> Image.Image:
    """The reference made unreadable: pixelated, then blurred, a little past its outline. Nothing else changes."""
    pts = np.asarray(corners_px, dtype=float)
    mid = pts.mean(axis=0)
    grown = mid + (pts - mid) * (1 + BLUR_GROW)
    x0, y0 = np.floor(grown.min(axis=0)).astype(int)
    x1, y1 = np.ceil(grown.max(axis=0)).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, im.width), min(y1, im.height)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return im
    out = im.copy()
    patch = out.crop((x0, y0, x1, y1))
    w, h = patch.size
    block = max(6, min(w, h) // 6)
    patch = patch.resize((max(1, w // block), max(1, h // block)), Image.BILINEAR).resize((w, h), Image.NEAREST)
    patch = patch.filter(ImageFilter.GaussianBlur(radius=max(4, block / 2)))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon([(float(x - x0), float(y - y0)) for x, y in grown], fill=255)
    out.paste(patch, (x0, y0), mask)
    return out


def latest(s: Session, product_id: int) -> Photo | None:
    return s.exec(select(Photo).where(Photo.product_id == product_id, Photo.view == VIEW,
                                      col(Photo.variant_id).is_(None)).order_by(col(Photo.id).desc())).first()


def compare(measured_mm: float, length_mm: float | None, width_mm: float | None,
            tol: float | None = None) -> dict | None:
    """The measured width against the longer typed floor side (the one buyers see as "Width"), and whether they agree.
    Always that side, never the closer one: a wrong measurement must not look like a match with the other side.
    None when no floor size is typed."""
    tol = config.SIZE_CHECK_TOLERANCE if tol is None else tol
    sides = [(name, v) for name, v in (("length", length_mm), ("width", width_mm)) if v]
    if not sides:
        return None
    side, typed = max(sides, key=lambda t: t[1])
    diff = (measured_mm - typed) / typed
    return {"side": side, "typed_mm": typed, "diff": round(diff, 4), "match": abs(diff) <= tol, "tolerance": tol}


def summary(s: Session, p: Product, with_photo: bool = True) -> dict | None:
    """The latest size check, compared with the size typed now (an edited size is compared again)."""
    ph = latest(s, p.id)
    if not ph:
        return None
    d = json.loads(ph.check_result or "{}")
    if "measured_mm" not in d:
        return None
    out = {"ref": d.get("ref"), "measured_mm": d["measured_mm"], "side": None, "typed_mm": None, "diff": None,
           "match": None, "tolerance": config.SIZE_CHECK_TOLERANCE}
    out.update(compare(d["measured_mm"], p.length_mm, p.width_mm) or {})
    if with_photo:
        out.update(url=storage.url(ph.path), thumb_url=storage.url(ph.thumb_path or ph.path),
                   corners=d.get("corners"), ends=d.get("ends"))
    return out


def shown_badge(badge: str | None, check: dict | None) -> str | None:
    """A measured width that disagrees with the typed size takes "Checked" away: the model is still at the typed
    size, so it reads "Resized to seller's size". Every other badge stays as the true-size rule set it."""
    if badge == "verified" and check and check.get("match") is False:
        return "corrected"
    return badge


def badge(s: Session, p: Product, stored: str | None) -> str | None:
    if stored != "verified":
        return stored
    from . import scan  # a 3D scan outranks the card photo: its model keeps the scanned size, never the typed one
    if scan.summary(s, p):
        return stored
    return shown_badge(stored, summary(s, p, with_photo=False))
