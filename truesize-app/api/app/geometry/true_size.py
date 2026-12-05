"""True-size step: check an AI-generated model's proportions against the stated size, then fit it to that size.

Conventions (glTF): y is up, units are metres. Length = the longer horizontal side, width = the other one.
Ported from the tested truesize/tools/true_size.py; the maths is unchanged.
"""
import io
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image


@dataclass
class TrueSizeReport:
    stated_mm: list[float] | None  # [L, W, H] or None when the seller gave no size
    wl_error: float | None  # (model W/L) / (stated W/L) - 1
    hl_error: float | None
    within_tolerance: bool | None
    final_mm: list[float]  # [L, W, H] measured from the exported file
    colour_gain: list[float] | None = None  # per-channel factor that matched the texture to the photos


    def dict(self):
        return asdict(self)


def _load(path) -> trimesh.Trimesh:
    return as_mesh(trimesh.load(path), path)


def as_mesh(s, path="the file") -> trimesh.Trimesh:
    """One mesh from what trimesh loaded: a scene with one part keeps its texture, several parts are merged."""
    if not isinstance(s, trimesh.Scene):
        return s
    if not s.geometry:
        raise ValueError(f"No mesh in {path}")
    nodes = s.graph.nodes_geometry
    if len(s.geometry) == 1 and len(nodes) == 1:
        m = list(s.geometry.values())[0].copy()
        m.apply_transform(s.graph.get(nodes[0])[0])  # bake the node transform, keep the texture
        return m
    return s.to_geometry()  # several parts: merge them (transforms applied)


def _axes(ext):
    """Indices of (length, width) among x and z: length is the longer horizontal side."""
    return (2, 0) if ext[2] >= ext[0] else (0, 2)


def measure_mm(path) -> list[float]:
    """[L, W, H] of a model file in mm."""
    ext = _load(path).extents
    li, wi = _axes(ext)
    return [round(float(ext[i]) * 1000, 1) for i in (li, wi, 1)]


# metallic, roughness per finish the seller picks (docs/02, section 6 "material")
FINISH = {
    "matte": (0.0, 0.85), "glossy": (0.0, 0.25), "metal": (0.9, 0.35),
    "fabric": (0.0, 1.0), "wood": (0.0, 0.7), "glass": (0.0, 0.1),
}


def _set_material(m, finish):
    mat = getattr(m.visual, "material", None)
    if mat is None or not hasattr(mat, "metallicFactor"):
        return
    if finish in FINISH:
        mat.metallicFactor, mat.roughnessFactor = FINISH[finish]
        return
    # Hunyuan exports no metallicFactor; the glTF default 1.0 (full metal) renders dark textures near-black.
    mat.metallicFactor = 0.0
    if getattr(mat, "roughnessFactor", None) is None:
        mat.roughnessFactor = 0.6


def _shrink_texture(m, max_side, quality=90):
    """Phones load a JPEG texture several times faster than Hunyuan's PNG. Resolution is kept up to max_side."""
    mat = getattr(m.visual, "material", None)
    tex = getattr(mat, "baseColorTexture", None)
    if tex is None:
        return
    tex = tex.convert("RGB")
    if max(tex.size) > max_side:
        tex.thumbnail((max_side, max_side), Image.LANCZOS)
    buf = io.BytesIO()
    tex.save(buf, "JPEG", quality=quality)
    mat.baseColorTexture = Image.open(io.BytesIO(buf.getvalue()))


# The generator paints a little warmer and darker than the photos (ottoman in three colours: the
# texture's average was 4 to 13% darker, and tan and grey drifted toward orange). Each colour channel is scaled
# so the texture's average matches the product in the seller's photos. Capped, so a bad cut-out cannot
# repaint the product.
GAIN_MIN, GAIN_MAX = 0.7, 1.4
UNUSED = 12  # texture atlas space the model never shows is near black


def match_colour(m, target_rgb) -> list[float] | None:
    """Scale the texture's colour channels so their median equals `target_rgb` (from the photos)."""
    mat = getattr(m.visual, "material", None)
    tex = getattr(mat, "baseColorTexture", None)
    if tex is None or target_rgb is None:
        return None
    a = np.asarray(tex.convert("RGB"), dtype=np.float32)
    used = a.max(axis=2) > UNUSED
    if used.sum() < 100:
        return None
    have = np.median(a[used], axis=0)
    gain = np.clip(np.asarray(target_rgb, dtype=np.float32) / np.maximum(have, 1.0), GAIN_MIN, GAIN_MAX)
    a[used] = np.clip(a[used] * gain, 0, 255)
    mat.baseColorTexture = Image.fromarray(a.round().astype(np.uint8))
    return [round(float(g), 3) for g in gain]


def true_size(src, dst, stated_mm=None, tol=0.10, fallback_length_mm=100.0,
              rotate_steps=0, finish=None, max_texture=None, photo_rgb=None) -> TrueSizeReport:
    """Write `dst` at real size, floor at y = 0, centred, with a sensible material.

    stated_mm    = (L, W, H). The two horizontal numbers may come in either order.
                   With no stated size the model keeps its own proportions and gets `fallback_length_mm`.
    rotate_steps = quarter turns about the vertical axis, so the product's front faces the viewer.
    finish       = the seller's material choice (see FINISH); None keeps a neutral non-metal.
    max_texture  = if set, the texture is stored as JPEG no larger than this.
    photo_rgb    = the product's median colour in the seller's photos; the texture is matched to it.
    """
    m = _load(src)
    _set_material(m, finish)
    gain = match_colour(m, photo_rgb)
    if max_texture:
        _shrink_texture(m, max_texture)
    if rotate_steps % 4:
        m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2 * (rotate_steps % 4), [0, 1, 0]))

    ext = m.extents
    li, wi = _axes(ext)
    ml, mw, mh = ext[li], ext[wi], ext[1]
    if min(ml, mw, mh) <= 0:
        raise ValueError("The model is flat or empty")
    m.apply_translation(-m.bounds.mean(0))

    k = np.ones(3)
    wl = hl = ok = None
    if stated_mm:
        a, b, H = (float(x) for x in stated_mm)
        if min(a, b, H) <= 0:
            raise ValueError("Stated size must be positive")
        L, W = max(a, b), min(a, b)
        wl = float((mw / ml) / (W / L) - 1)
        hl = float((mh / ml) / (H / L) - 1)
        ok = bool(abs(wl) <= tol and abs(hl) <= tol)
        k[li], k[wi], k[1] = L / 1000 / ml, W / 1000 / mw, H / 1000 / mh
    else:
        k[:] = fallback_length_mm / 1000 / ml

    m.apply_transform(np.diag([*k, 1.0]))
    m.apply_translation([0, -m.bounds[0][1], 0])
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    m.export(dst)
    return TrueSizeReport(
        stated_mm=[L, W, H] if stated_mm else None,
        wl_error=wl, hl_error=hl, within_tolerance=ok,
        final_mm=measure_mm(dst), colour_gain=gain,
    )


def raw_to_final(m: trimesh.Trimesh, stated_mm=None, rotate_steps=0, fallback_length_mm=100.0) -> np.ndarray:
    """The 4x4 transform `true_size` applies to the raw model `m` (already loaded with `_load`): quarter turns,
    centre, per-axis fit to the stated size in metres, floor at y = 0. Its inverse maps a point the seller tapped
    on the buyer-facing model back onto the raw mesh, so edits are made on the raw file and every rebuild keeps them."""
    T = np.eye(4)
    if rotate_steps % 4:
        T = trimesh.transformations.rotation_matrix(np.pi / 2 * (rotate_steps % 4), [0, 1, 0]) @ T
    v = trimesh.transform_points(m.vertices, T)
    lo, hi = v.min(0), v.max(0)
    ext = hi - lo
    li, wi = _axes(ext)
    C = np.eye(4); C[:3, 3] = -(lo + hi) / 2
    k = np.ones(3)
    if stated_mm:
        a, b, H = (float(x) for x in stated_mm)
        L, W = max(a, b), min(a, b)
        k[li], k[wi], k[1] = L / 1000 / ext[li], W / 1000 / ext[wi], H / 1000 / ext[1]
    else:
        k[:] = fallback_length_mm / 1000 / ext[li]
    S = np.diag([*k, 1.0])
    F = np.eye(4); F[1, 3] = k[1] * ext[1] / 2  # after centring the lowest point is at -height/2
    return F @ S @ C @ T


def badge_for(report: TrueSizeReport, mean_iou: float | None, min_iou=0.80) -> str:
    """The trust badge is decided by this rule, never by GPT.

    verified : proportions matched the stated size and the model matches the photos
    corrected: the model was adjusted to the stated size
    stated   : no check was possible
    """
    if report.within_tolerance is None:
        return "stated"
    if report.within_tolerance and mean_iou is not None and mean_iou >= min_iou:
        return "verified"
    return "corrected"
