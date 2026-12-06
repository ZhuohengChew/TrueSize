"""Model versions made in the backend: texture fixes chosen by the QA agent and route A edits from the refine chat.

Every version is a Job with its own raw.glb in the generator's frame (DECISIONS.md), so turning the model,
correcting the size and keeping the best attempt rebuild it like any other result. A version made here never goes
to the Colab worker: it is checked against the original photos by code (geometry/acceptance.py) and only then
stored. A failed check leaves nothing behind but a line in the timeline.
"""
import json
import shutil
from dataclasses import dataclass

import numpy as np
import trimesh
from PIL import Image
from sqlmodel import Session

from . import config, storage
from .geometry import acceptance, edit_ops as E, scoring, texture_ops as X
from .geometry.true_size import raw_to_final
from .models import Job, Product


def job_dir(job: Job) -> str:
    return f"{storage.product_dir(job.product_id)}/jobs/{job.id}"


def cutouts(job: Job) -> dict:
    return scoring.cutouts_of(storage.abs_path(f"{job_dir(job)}/cutouts"))


def metrics(job: Job) -> dict:
    return json.loads(job.metrics_json or "{}")


def load_raw(job: Job) -> trimesh.Trimesh:
    return scoring.load_mesh(storage.abs_path(job.raw_path))


def stated_of(s: Session, p: Product, job: Job):
    from .jobs import fit_size
    return fit_size(s, p, job)


def frame(s: Session, p: Product, job: Job, mesh: trimesh.Trimesh) -> E.Frame:
    return E.Frame(raw_to_final(mesh, stated_of(s, p, job), p.rotate_steps))


def render_views(mesh: trimesh.Trimesh, poses: dict, stated=None, size=512) -> dict[str, Image.Image]:
    """Shaded renders from each photo's pose, like the worker's renders/*.jpg, for the seller and for GPT. They draw
    the real triangles (scoring.render_mesh), so they look like the 3D viewer, and keep the mean colour, so a dark
    product looks dark next to its photo (worker/stage_render.py does the same)."""
    V = mesh.vertices - (mesh.vertices.max(0) + mesh.vertices.min(0)) / 2
    if stated:
        V = scoring.fit_to_size(V, stated)
    uv, tex, vc = scoring.mesh_colours(mesh)
    out = {}
    for view, (az, el) in scoring.VIEWS.items():
        pose = poses.get(view) or {}
        a, e = az + pose.get("azimuth_offset_deg", 0), pose.get("elevation_deg", el)
        out[view] = Image.fromarray(scoring.render_mesh(V, mesh.faces, a, e, size, uv, tex, vc))
    return out


def tap_where(bounds: np.ndarray, point, normal) -> str:
    """Where the seller tapped, in words, from the buyer-facing frame (metres, y up, front +z, the product's own left
    is +x). GPT gets this and a marked picture: with coordinates only, it acted on the tapped spot even when the words
    named another part (refine eval: a tap on the bottom with "the scroll wheel is too pale")."""
    lo, hi = np.asarray(bounds, float)
    p, n = np.asarray(point, float), np.asarray(normal if normal is not None else [0, 0, 0], float)
    f = (p - lo) / np.maximum(hi - lo, 1e-9)
    if n[1] > 0.7:
        face = "the top surface"
    elif n[1] < -0.7:
        face = "the underside (the base)"
    elif abs(n[2]) >= abs(n[0]):
        face = "the front" if n[2] > 0 else "the back"
    else:
        face = "the product's own left side" if n[0] > 0 else "the product's own right side"
    return (f"on {face}, {f[1] * 100:.0f}% of the way up, {f[2] * 100:.0f}% of the way from the back to the front, "
            f"{f[0] * 100:.0f}% of the way from the product's right side to its left")


def tap_picture(final: trimesh.Trimesh, point, normal, radius_mm: float, size=512) -> Image.Image:
    """The buyer-facing model seen from the side the seller tapped, with the tapped area circled in red."""
    n = np.asarray(normal if normal is not None else [0, 0, 1], float)
    n = n / (np.linalg.norm(n) or 1.0)
    az, el = float(np.degrees(np.arctan2(n[0], n[2]))), float(np.degrees(np.arcsin(np.clip(n[1], -1, 1))))
    el = float(np.clip(el, -85, 85))
    V = np.asarray(final.vertices, float)
    uv, tex, vc = scoring.mesh_colours(final)
    im = Image.fromarray(scoring.render_mesh(V, final.faces, az, el, size, uv, tex, vc))
    # where the tapped point lands: the same framing as render_mesh (centred, 85% of the frame)
    _, right, up = scoring.camera(az, el)
    x, y = V @ right, V @ up
    cx, cy = (x.max() + x.min()) / 2, (y.max() + y.min()) / 2
    s = 0.85 * size / (2 * max(np.abs(x - cx).max(), np.abs(y - cy).max()))
    p = np.asarray(point, float)
    pu, pv = (p @ right - cx) * s + size / 2, size / 2 - (p @ up - cy) * s
    r = max(8.0, radius_mm / 1000 * s)
    from PIL import ImageDraw
    ImageDraw.Draw(im).ellipse((pu - r, pv - r, pu + r, pv + r), outline=(230, 20, 20), width=4)
    return im


@dataclass
class Result:
    ok: bool
    job: Job | None
    verdict: acceptance.Verdict | None
    note: str  # one plain sentence for the seller and the timeline


def store(s: Session, p: Product, parent: Job, edit: E.Edit, verdict: acceptance.Verdict, edit_info: dict,
          auto_attempt: int) -> Job:
    """Save an accepted edit as a new version, ready for jobs.finish_result."""
    m = metrics(parent)
    job = Job(product_id=p.id, variant_id=parent.variant_id, attempt=parent.attempt, auto_attempt=auto_attempt,
              seed=parent.seed, settings_json=parent.settings_json, kind="edit", parent_job_id=parent.id,
              edit_json=json.dumps(edit_info, default=str), state="uploaded", progress=90)
    s.add(job); s.commit(); s.refresh(job)
    d = job_dir(job)
    raw_rel = f"{d}/raw.glb"
    dst = storage.abs_path(raw_rel)
    dst.parent.mkdir(parents=True, exist_ok=True)
    edit.mesh.export(dst)
    src_cut = storage.abs_path(f"{job_dir(parent)}/cutouts")
    if src_cut.exists():
        shutil.copytree(src_cut, storage.abs_path(f"{d}/cutouts"), dirs_exist_ok=True)
    after = verdict.after or {}
    poses = after.get("pose") or m.get("pose") or {}
    ren = storage.abs_path(f"{d}/renders")
    ren.mkdir(parents=True, exist_ok=True)
    for view, im in render_views(edit.mesh, poses, stated_of(s, p, parent)).items():
        im.save(ren / f"{view}.jpg", quality=88)
    new_m = {**m, "iou": after.get("iou") or m.get("iou") or {}, "pose": poses, "colour": after.get("colour") or {},
             "edited": True, "edit": edit_info.get("op")}
    job.raw_path, job.metrics_json = raw_rel, json.dumps(new_m)
    s.add(job); s.commit(); s.refresh(job)
    return job


def check_and_store(s: Session, p: Product, parent: Job, before: trimesh.Trimesh, edit: E.Edit, edit_info: dict,
                    auto_attempt: int) -> Result:
    cut = cutouts(parent)
    from .scan import scan_of
    # a 3D scan has no photo cut-outs: its edits get every shape rule (surface removed, loose pieces, floor, nothing
    # moved outside the tapped area) and skip only the comparison with photos
    if not cut and not scan_of(parent, s):
        return Result(False, None, None, "The photos this model was made from are missing, so the edit cannot be checked.")
    if edit.note and edit.mesh is not None and len(edit.mesh.faces) == len(before.faces) and \
            np.array_equal(edit.mesh.vertices, before.vertices) and edit.texels is None:
        return Result(False, None, None, edit.note)  # nothing changed ("There are no holes to close.")
    m = metrics(parent)
    v = acceptance.check(before, edit, cut, stated_of(s, p, parent), p.rotate_steps, poses=m.get("pose") or None)
    if not v.ok:
        return Result(False, None, v, v.reason)
    job = store(s, p, parent, edit, v, {**edit_info, "check": v.measured}, auto_attempt)
    return Result(True, job, v, edit.note or "The edit passed every check.")


# ------------------------------------------------------------------------------------------------ QA texture fixes

def qa_texture_fix(s: Session, p: Product, parent: Job, tool: str, views=None, view=None, region=None,
                   colour=None) -> Result:
    """project_photos or tint_region as chosen by the QA agent, on the shape it just checked."""
    mesh = load_raw(parent)
    cut = cutouts(parent)
    m = metrics(parent)
    stated = stated_of(s, p, parent)
    poses, ious = m.get("pose") or {}, m.get("iou") or {}
    if not poses:
        sc = scoring.score_points(scoring.sample(mesh), cut, stated)
        poses, ious = sc.pose, sc.iou
    if tool == "project_photos":
        edit = X.project_photos(mesh, cut, poses, ious, stated, views=views)
    else:
        faces = X.faces_in_photo_box(mesh, cut, poses, view, region, stated)
        if not faces.any():
            return Result(False, None, None, "The marked box covers no part of the model.")
        target = colour or X.photo_colour_in_box(cut, view, region)
        edit = E.tint_region(mesh, X.region_from_faces(mesh, faces), colour=target)
    info = {"op": tool, "by": "qa_agent", "views": views, "view": view, "region": region, "colour": colour}
    return check_and_store(s, p, parent, mesh, edit, info, parent.auto_attempt + 1)


def colour_scores(s: Session, p: Product, job: Job) -> dict:
    """Colour difference per side view, measured in the backend (the worker measures outlines only).
    Empty when the job lacks cut-outs of at least two side views."""
    if config.TEXTURE_FIXES != "on" or not job.raw_path:
        return {}
    cut = cutouts(job)
    if sum(v in cut for v in config.SIDE_VIEWS) < 2:
        return {}
    try:
        mesh = load_raw(job)
        if E.texture_of(mesh) is None:
            return {}
        sc = scoring.score_points(scoring.sample(mesh), cut, stated_of(s, p, job), metrics(job).get("pose") or None)
        return {v: c for v, c in sc.colour.items() if c is not None}
    except Exception:
        return {}  # a model that cannot be scored only loses the texture check


# ------------------------------------------------------------------------------------------------ before and after

HIGHLIGHT = np.array([255.0, 110.0, 30.0])  # orange, the shop's accent, so the change is easy to spot
WHOLE_MODEL = 0.6  # above this share of the surface changed, the whole model counts as new: no highlight


def _keys(v: np.ndarray) -> np.ndarray:
    """Exact positions as hashable rows. Edits leave untouched vertices bit-for-bit where they were."""
    k = np.ascontiguousarray(np.round(v * 1e7).astype(np.int64))
    return k.view(np.dtype((np.void, k.dtype.itemsize * 3))).ravel()


def pct(share: float) -> str:
    """A share as the seller reads it: a small real change is "under 1%", never "0%"."""
    return "under 1%" if 0 < share < 0.005 else f"{share * 100:.0f}%"


@dataclass
class Change:
    after_vertices: np.ndarray  # bool per vertex of the new version: moved or added
    before_vertices: np.ndarray  # bool per vertex of the old version: moved or removed
    after_texels: np.ndarray | None  # bool per texel of the new texture that changed colour
    max_mm: float  # how far the surface moved, at most
    area_cm2: float  # surface of the new version that changed shape
    removed_cm2: float  # surface of the old version that is gone or moved
    texture_share: float  # share of the texture that changed colour
    whole: bool  # the whole model is new (a regeneration): nothing to point at

    def summary(self) -> str:
        if self.whole:
            return "The whole model was made again, so every part changed."
        parts = []
        if self.max_mm >= 0.05 and self.area_cm2 > 0:
            parts.append(f"moved the surface by up to {self.max_mm:.1f} mm over {self.area_cm2:.1f} cm²")
        elif self.removed_cm2 > 0:
            parts.append(f"removed {self.removed_cm2:.1f} cm² of surface")
        elif self.area_cm2 > 0:
            parts.append(f"added {self.area_cm2:.1f} cm² of surface")
        if self.texture_share >= 0.001:
            parts.append(f"changed the colours on {pct(self.texture_share)} of the texture")
        if not parts:
            return "Nothing visible changed."
        s = " and ".join(parts)
        return s[0].upper() + s[1:] + "."

    def visible(self) -> bool:
        """Anything a seller could see at all (the same thresholds as summary())."""
        return self.whole or (self.max_mm >= 0.05 and self.area_cm2 > 0) or self.removed_cm2 > 0             or self.area_cm2 > 0 or self.texture_share >= 0.001

    def small(self) -> bool:
        """Too small to see on a turning model without the highlight."""
        return not self.whole and self.texture_share < 0.01 and 0 < self.max_mm < 2.0

    def dict(self) -> dict:
        return {"max_mm": round(self.max_mm, 2), "area_cm2": round(self.area_cm2, 2),
                "removed_cm2": round(self.removed_cm2, 2), "texture_share": round(self.texture_share, 4),
                "whole": self.whole, "small": self.small(), "summary": self.summary()}


def change_between(before: trimesh.Trimesh, after: trimesh.Trimesh, to_final: np.ndarray) -> Change:
    """What an edit changed, measured on the buyer-facing model (mm, cm²) with the old version's transform."""
    kb, ka = _keys(before.vertices), _keys(after.vertices)
    a_changed = ~np.isin(ka, kb)
    b_changed = ~np.isin(kb, ka)
    fa = trimesh.transform_points(after.vertices, to_final)
    fb = trimesh.transform_points(before.vertices, to_final)
    max_mm = 0.0
    if len(after.vertices) == len(before.vertices):  # same vertices, moved: the distance is direct
        max_mm = float(np.linalg.norm(fa - fb, axis=1).max() * 1000)
    area = lambda m, fv, mask: float(trimesh.triangles.area(fv[m.faces[mask[m.faces].any(1)]]).sum() * 1e4) if mask.any() else 0.0
    area_a, area_b = area(after, fa, a_changed), area(before, fb, b_changed)
    texels, share = None, 0.0
    ta, tb = E.texture_of(after), E.texture_of(before)
    if ta is not None and tb is not None and ta.size == tb.size:
        d = np.abs(np.asarray(ta).astype(int) - np.asarray(tb).astype(int)).max(2) > 6
        used = E.texel_mask(after, np.arange(len(after.faces)), ta.size) if len(after.faces) < 200_000 else np.ones_like(d)
        texels = d & used
        share = float(texels.sum() / max(1, used.sum()))
    total = float(trimesh.triangles.area(fa[after.faces]).sum() * 1e4) or 1.0
    # Faces whose colour changed because their UVs now point elsewhere (Codex painted the recliner's legs
    # into a free corner of the atlas and remapped them, so the texels above barely changed: "Nothing visible").
    recoloured = _recoloured_faces(before, after, tb, ta)
    if recoloured is not None and recoloured.any():
        uv_share = float(trimesh.triangles.area(fa[after.faces[recoloured]]).sum() * 1e4) / total
        if uv_share > share:
            share = uv_share
            mask = E.texel_mask(after, np.flatnonzero(recoloured), ta.size)
            texels = mask if texels is None else (texels | mask)
    whole = a_changed.mean() > WHOLE_MODEL or area_a / total > WHOLE_MODEL
    return Change(a_changed, b_changed, texels, max_mm, area_a, area_b, share, bool(whole))


def _face_colours(m: trimesh.Trimesh, tex) -> np.ndarray | None:
    """Each face's colour at the middle of its UV triangle."""
    uv = getattr(m.visual, "uv", None)
    if tex is None or uv is None or len(uv) != len(m.vertices):
        return None
    a = np.asarray(tex.convert("RGB")).astype(int)
    h, w = a.shape[:2]
    c = np.asarray(uv)[m.faces].mean(1)
    x = np.clip(np.rint((c[:, 0] % 1.0) * (w - 1)), 0, w - 1).astype(int)
    y = np.clip(np.rint((1 - c[:, 1] % 1.0) * (h - 1)), 0, h - 1).astype(int)
    return a[y, x]


def _recoloured_faces(before: trimesh.Trimesh, after: trimesh.Trimesh, tb, ta) -> np.ndarray | None:
    """Bool per face of `after`: the same face (by position) shows a clearly different colour than before."""
    cb, ca = _face_colours(before, tb), _face_colours(after, ta)
    if cb is None or ca is None:
        return None
    where = {k.tobytes(): i for i, k in enumerate(_keys(before.triangles_center))}
    match = np.array([where.get(k.tobytes(), -1) for k in _keys(after.triangles_center)])
    out = np.zeros(len(after.faces), bool)
    idx = np.flatnonzero(match >= 0)
    out[idx] = np.abs(ca[idx] - cb[match[idx]]).max(1) > 24
    return out


def _painted(m: trimesh.Trimesh, vertices: np.ndarray, texels: np.ndarray | None) -> trimesh.Trimesh | None:
    """A copy of the mesh with the changed area painted orange (60%, so the surface still shows through)."""
    tex = E.texture_of(m)
    if tex is None or getattr(m.visual, "uv", None) is None:
        return None
    mask = np.zeros((tex.size[1], tex.size[0]), bool)
    faces = vertices[m.faces].any(1)
    if faces.any():
        mask |= E.texel_mask(m, np.flatnonzero(faces), tex.size)
    if texels is not None and texels.shape == mask.shape:
        mask |= texels
    if not mask.any():
        return None
    a = np.asarray(tex).astype(float)
    a[mask] = a[mask] * 0.4 + HIGHLIGHT * 0.6
    return E.with_texture(m, Image.fromarray(a.astype(np.uint8)))


def _signature(s: Session, p: Product, job: Job) -> str:
    st = stated_of(s, p, job) or ()
    return f"r{p.rotate_steps % 4}_{p.finish}_{'x'.join(f'{x:g}' for x in st) or 'free'}"


def preview(s: Session, p: Product, job: Job, mesh: trimesh.Trimesh | None = None, tag: str = "") -> str:
    """The version as buyers would see it (true size, turned, finish), built once and kept beside its raw file."""
    from .geometry.true_size import true_size
    from .jobs import photo_colour
    rel = f"{job_dir(job)}/preview{tag}_{_signature(s, p, job)}.glb"
    out = storage.abs_path(rel)
    # a big preview may live in data/originals with only its lighter .web.glb copy here (tools/shrink_models.py)
    if not out.exists() and not storage.abs_path(rel[: -len(".glb")] + ".web.glb").exists():
        src = storage.abs_path(job.raw_path)
        if mesh is not None:
            src = storage.abs_path(f"{job_dir(job)}/painted{tag}.glb")
            mesh.export(src)
        true_size(src, out, stated_of(s, p, job), tol=config.RATIO_TOLERANCE, rotate_steps=p.rotate_steps,
                  finish=p.finish, max_texture=config.MAX_TEXTURE, photo_rgb=photo_colour(job))
    return rel


def compare(s: Session, p: Product, job: Job) -> dict:
    """Before and after for one version: both as true-size models, the changed area painted on each, and one
    sentence saying what changed."""
    parent = s.get(Job, job.parent_job_id) if job.parent_job_id else None
    if parent is None or not parent.raw_path:
        raise ValueError("This version was not made from an earlier one")
    before, after = load_raw(parent), load_raw(job)
    ch = change_between(before, after, raw_to_final(before, stated_of(s, p, parent), p.rotate_steps))
    out = {"change": ch.dict(),
           "before": {"job_id": parent.id, "glb_url": storage.view_url(preview(s, p, parent)), "highlight_url": None},
           "after": {"job_id": job.id, "glb_url": storage.view_url(preview(s, p, job)), "highlight_url": None}}
    if not ch.whole:
        a = _painted(after, ch.after_vertices, ch.after_texels)
        b = _painted(before, ch.before_vertices, None) if ch.before_vertices.any() else None
        if a is not None:
            out["after"]["highlight_url"] = storage.url(preview(s, p, job, a, tag=f"_vs{parent.id}"))
        if b is not None:
            out["before"]["highlight_url"] = storage.url(preview(s, p, parent, b, tag=f"_vs{job.id}"))
    return out
