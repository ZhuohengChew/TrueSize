"""3D scan (seller, iPhone with LiDAR): the TrueSize Scan app scans the product with Apple Object Capture and uploads
a GLB at real size (metres, y up). The scan is the measurement, so it skips the Colab worker and the QA agent and keeps
its own size; code compares it with the typed size (DECISIONS.md, 4 Dec).

  match (every side within SIZE_CHECK_TOLERANCE)  -> badge "verified", ready for review
  no typed size                                   -> the scan's size becomes the listing's size, "verified"
  differs                                         -> badge "stated" and, before publishing, a flag: use the scan's
                                                     size or scan again (confirming the typed size is refused)
"""
import io
import json
from functools import lru_cache

import numpy as np
import trimesh
from PIL import Image
from sqlmodel import Session

from . import config, jobs, storage
from .geometry.true_size import as_mesh
from .models import Job, Product, QAReport

MAX_BYTES = 100 * 1024 * 1024
MIN_MM, MAX_MM = 20.0, 4000.0  # a scan outside this is not one product (or still has the room in it)
SOURCE = "scan"


class ScanError(ValueError):
    """A plain sentence for the seller."""


def read(data: bytes) -> trimesh.Trimesh:
    """The uploaded GLB as one mesh, or a ScanError."""
    if len(data) > MAX_BYTES:
        raise ScanError("This scan is larger than 100 MB. Scan again at a lower detail.")
    try:
        m = as_mesh(trimesh.load(io.BytesIO(data), file_type="glb"))
    except Exception:  # trimesh raises many kinds on a broken file
        raise ScanError("This file is not a 3D scan we can read. Upload the GLB from TrueSize Scan.")
    if not isinstance(m, trimesh.Trimesh) or len(m.faces) == 0:
        raise ScanError("This file has no 3D model in it. Scan the product again.")
    return m


def square_up(m: trimesh.Trimesh) -> trimesh.Trimesh:
    """Turn the scan about the vertical axis so its footprint's tightest rectangle lines up with x and z. A scan
    standing at an angle would otherwise measure too long and too wide. Which side is the front is the seller's
    turn button, as for any model."""
    xz = m.vertices[:, [0, 2]]
    if len(xz) > 20000:
        xz = xz[np.random.default_rng(0).choice(len(xz), 20000, replace=False)]
    xz = xz - xz.mean(axis=0)

    def area(deg):
        a = np.radians(deg)
        r = xz @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        e = r.max(axis=0) - r.min(axis=0)
        return e[0] * e[1]

    coarse = np.arange(0.0, 90.0, 0.5)
    best = coarse[int(np.argmin([area(d) for d in coarse]))]
    fine = best + np.arange(-0.5, 0.5, 0.02)
    best = float(fine[int(np.argmin([area(d) for d in fine]))])
    if abs(best) < 0.05 or abs(best - 90) < 0.05:
        return m
    # (x, z) @ R(a) is a turn about y by a: x' = x cos a + z sin a, z' = -x sin a + z cos a
    out = m.copy()
    out.apply_transform(trimesh.transformations.rotation_matrix(np.radians(best), [0, 1, 0]))
    return out


def size_mm(m: trimesh.Trimesh) -> list[float]:
    """[L, W, H] in mm: length is the longer floor side, as in true_size.measure_mm."""
    ext = m.extents
    a, b = (2, 0) if ext[2] >= ext[0] else (0, 2)
    return [round(float(ext[i]) * 1000, 1) for i in (a, b, 1)]


def check_size(mm: list[float]):
    if min(mm) < MIN_MM:
        raise ScanError(f"This scan is only {cm(mm)}. Scan the whole product.")
    if max(mm) > MAX_MM:
        raise ScanError(f"This scan is {cm(mm)}, bigger than one product. Scan again with the box round the product only.")


def cm(mm) -> str:
    return " × ".join(f"{x / 10:.1f}".rstrip("0").rstrip(".") for x in mm) + " cm"


def typed_mm(p: Product) -> list[float] | None:
    """The typed size as [L, W, H], the longer floor side first (the two may be typed in either order)."""
    if not (p.length_mm and p.width_mm and p.height_mm):
        return None
    return [max(p.length_mm, p.width_mm), min(p.length_mm, p.width_mm), p.height_mm]


def compare(scan: list[float], typed: list[float] | None, tol: float | None = None) -> dict | None:
    """Each side of the scan against the typed side. None when no full size is typed."""
    tol = config.SIZE_CHECK_TOLERANCE if tol is None else tol
    if not typed:
        return None
    diff = [round((a - b) / b, 4) for a, b in zip(scan, typed)]
    return {"scan_mm": scan, "typed_mm": typed, "diff": diff, "match": all(abs(d) <= tol for d in diff),
            "tolerance": tol}


def root(job: Job | None, s: Session | None = None) -> Job | None:
    """The scan a version was made from: the version itself, or (with a session) the scan that a refine edit of it
    started from. None for a model made from photos."""
    for _ in range(50):
        if job is None:
            return None
        if job.kind == SOURCE:
            return job
        if s is None or not job.parent_job_id:
            return None
        job = s.get(Job, job.parent_job_id)
    return None


@lru_cache(maxsize=32)
def _file_mm(path: str, mtime: float) -> tuple:
    return tuple(size_mm(as_mesh(trimesh.load(path, force="scene"))))


def scan_of(job: Job | None, s: Session | None = None) -> list[float] | None:
    """The measured size of a version that comes from a 3D scan, else None. The scan itself: the size it measured.
    A refine edit of a scan (found through `s`): the edited file's own size, since edits keep the scan's metres, so
    turning, rebuilds and the size check treat an edited scan as a scan and never stretch it to the typed size."""
    r = root(job, s)
    if r is None:
        return None
    if job is r:
        mm = json.loads(job.metrics_json or "{}").get("scan_mm")
        return [float(x) for x in mm] if mm else None
    f = storage.abs_path(job.raw_path) if job.raw_path else None
    if f is None or not f.exists():
        return None
    return list(_file_mm(str(f), f.stat().st_mtime))


def badge(p: Product, job: Job, s: Session | None = None) -> str:
    c = compare(scan_of(job, s), typed_mm(p))
    return "verified" if c and c["match"] else "stated"


def summary(s: Session, p: Product) -> dict | None:
    """The scan behind the listing's own model, compared with the size typed now. None when the model is not a scan."""
    m = jobs.model_of(s, p.id)
    job = s.get(Job, m.job_id) if m and m.job_id else None
    mm = scan_of(job, s)
    if not mm:
        return None
    c = compare(mm, typed_mm(p))
    return {"scan_mm": mm, "typed_mm": c["typed_mm"] if c else None, "diff": c["diff"] if c else None,
            "match": c["match"] if c else None, "tolerance": config.SIZE_CHECK_TOLERANCE,
            "app": json.loads(root(job, s).metrics_json or "{}").get("app")}


def render_cover(s: Session, p: Product, job: Job, mesh: trimesh.Trimesh):
    """The catalogue picture when the listing has none: the scan from the front left and a little above, on white."""
    from .versions import render_views
    front = render_views(mesh, {"front": {"azimuth_offset_deg": -35, "elevation_deg": 22}}, None, size=640)["front"]
    a = np.asarray(front.convert("RGB")).astype(np.int16)
    alpha = (np.abs(a - 235).max(axis=2) > 6).astype(np.uint8) * 255  # render_views paints the background 235 grey
    cut = Image.fromarray(np.dstack([a.astype(np.uint8), alpha]), "RGBA")
    d = f"{storage.product_dir(p.id)}/jobs/{job.id}"
    cut_path = storage.abs_path(f"{d}/cover_cutout.png")
    cut.save(cut_path)
    p.cover_path = storage.make_cover(cut_path, f"{storage.product_dir(p.id)}/cover_{job.id}.jpg")
    s.add(p)


def settle(s: Session, p: Product, job: Job, why: str):
    """Build the buyer model from the scan (its own size), set the badge and, unless the listing is live, its status:
    review when the scan matches the typed size, needs_action (a flag) when it does not."""
    rep = jobs.build_model(s, p, job)  # jobs.fit_size keeps the scan's size; jobs.build_model sets the badge
    c = compare(scan_of(job, s), typed_mm(p))
    match = bool(c and c["match"])
    said = "matches the typed size" if match else (
        f"the typed size is {cm(c['typed_mm'])}" if c else "no size typed")
    reason = "" if match else f"The 3D scan measured {cm(scan_of(job, s))}; {said}. Use the scan's size or scan again."
    s.add(QAReport(job_id=job.id, product_id=p.id, wl_error=0.0, hl_error=0.0, mean_iou=None,
                   decision="review" if match else "flag", source="rules",
                   action_json=None if match else json.dumps({"reason": reason, "scan_mm": scan_of(job, s)}),
                   summary=f"Measured by 3D scan: {cm(rep.final_mm)} ({said}).",
                   reason="The 3D scan is the measurement." if match else reason))
    if p.status in ("draft", "review", "needs_action"):  # never un-archive, and never overwrite "generating"
        p.status = "review" if match else "needs_action"
        s.add(p)
    jobs.log(s, "scan", f"{why}: {cm(scan_of(job, s))} ({said})", p.id, job.id, decided_by=jobs.WHO["rules"],
             scan_mm=scan_of(job, s), typed_mm=c["typed_mm"] if c else None, badge=p.badge)
    s.commit()


def store(s: Session, p: Product, data: bytes, app: str | None) -> Job:
    """Check the upload, square it up and keep it as a new version of the listing's own model."""
    mesh = square_up(read(data))
    mm = size_mm(mesh)
    check_size(mm)
    job = Job(product_id=p.id, kind=SOURCE, state="ready", progress=100,
              metrics_json=json.dumps({"source": SOURCE, "scan_mm": mm, "app": (app or "")[:60] or None}))
    s.add(job); s.commit(); s.refresh(job)
    raw_rel = f"{storage.product_dir(p.id)}/jobs/{job.id}/raw.glb"
    dst = storage.abs_path(raw_rel)
    dst.parent.mkdir(parents=True, exist_ok=True)
    mesh.export(dst)
    job.raw_path = raw_rel
    s.add(job)
    if not typed_mm(p):  # nothing typed: the scan gives the listing its size
        p.length_mm, p.width_mm, p.height_mm = mm
        p.size_source = SOURCE
    p.rotate_steps = 0  # a turn chosen for an earlier model means nothing for a new scan
    if p.status == "live":
        # a new model waits for the seller's publish click, as a new generation does (docs/02, section 5.2)
        p.status = "review"
        jobs.log(s, "scan", "New 3D scan: the listing is offline until you publish it again", p.id, job.id)
    s.add(p)
    s.commit()
    if not p.cover_path:
        try:
            render_cover(s, p, job, mesh)
        except Exception:  # a cover is nice to have; the scan itself is stored
            pass
    settle(s, p, job, "Measured by 3D scan")
    return job
