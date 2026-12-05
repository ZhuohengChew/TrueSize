"""Score a model against the seller's photos in the backend (CPU, about a second).

A port of the outline scoring in worker/stage_render.py with numpy and PIL only (no OpenCV), plus a colour
difference per view. The refine chat and the QA agent's texture tools use it to check every new version against
the ORIGINAL photos (docs/04, phase 3b), without a GPU run.

Frames: points are scored in the generator's (raw) frame, fitted to the stated size the same way the worker
does, so the numbers are comparable with the worker's metrics.json.
"""
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image

# view -> (azimuth, elevation) in degrees; the same as worker/stage_render.py
VIEWS = {"front": (0, 0), "left": (90, 0), "back": (180, 0), "right": (270, 0), "top": (0, 90), "bottom": (0, -90)}
SIDE_VIEWS = ["front", "left", "back", "right"]
SIZE = 512
NORM = 256
ELEVATIONS = range(0, 65, 5)
AZ_OFFSETS = (-15, -10, -5, 0, 5, 10, 15)


def load_mesh(path) -> trimesh.Trimesh:
    from .true_size import _load
    return _load(path)


@dataclass
class Points:
    """Coloured surface samples of a model. `face` says which face each point came from."""
    xyz: np.ndarray
    rgb: np.ndarray
    normal: np.ndarray
    face: np.ndarray


def sample(m: trimesh.Trimesh, n=250_000, seed=7) -> Points:
    pts, fi = trimesh.sample.sample_surface(m, n, seed=seed)
    return Points(pts, point_colours(m, pts, fi), m.face_normals[fi], fi)


def point_colours(m: trimesh.Trimesh, pts, fi) -> np.ndarray:
    """RGB 0..255 per point from the base colour texture (UV), or the vertex colours, or grey."""
    vis = m.visual
    tex = getattr(getattr(vis, "material", None), "baseColorTexture", None)
    if tex is not None and getattr(vis, "uv", None) is not None:
        tex = np.asarray(tex.convert("RGB"))
        bary = trimesh.triangles.points_to_barycentric(m.vertices[m.faces[fi]], pts)
        uv = (vis.uv[m.faces[fi]] * bary[:, :, None]).sum(1)
        h, w = tex.shape[:2]
        px = np.clip((uv[:, 0] % 1.0 * (w - 1)).astype(int), 0, w - 1)
        py = np.clip(((1 - uv[:, 1] % 1.0) * (h - 1)).astype(int), 0, h - 1)
        return tex[py, px].astype(float)
    vc = getattr(vis, "vertex_colors", None)
    if vc is not None and len(vc) == len(m.vertices):
        return vc[m.faces[fi]][:, :, :3].mean(1).astype(float)
    return np.full((len(pts), 3), 170.0)


def fit_to_size(pts, stated_mm):
    """The same per-axis fit as the worker and the backend, so the score describes what buyers see."""
    ext = pts.max(0) - pts.min(0)
    li, wi = (2, 0) if ext[2] >= ext[0] else (0, 2)
    L, W = max(stated_mm[0], stated_mm[1]), min(stated_mm[0], stated_mm[1])
    k = np.ones(3)
    k[li], k[wi], k[1] = L / ext[li], W / ext[wi], stated_mm[2] / ext[1]
    return pts * k


def camera(az, el):
    a, e = np.radians(az), np.radians(el)
    d = np.array([np.cos(e) * np.sin(a), np.sin(e), np.cos(e) * np.cos(a)])
    right = np.cross([0, 1, 0], d)
    right = right / np.linalg.norm(right) if np.linalg.norm(right) > 1e-6 else np.array([1.0, 0, 0])
    return d, right, np.cross(d, right)


def project(pts, az, el, size=SIZE):
    """Orthographic camera. Returns pixel columns, rows, depth and the view direction (as the worker)."""
    d, right, up = camera(az, el)
    x, y, z = pts @ right, pts @ up, pts @ d
    x, y = x - (x.max() + x.min()) / 2, y - (y.max() + y.min()) / 2
    s = 0.85 * size / (2 * np.abs(np.c_[x, y]).max())
    u = np.clip((x * s + size / 2).astype(int), 0, size - 1)
    v = np.clip((size / 2 - y * s).astype(int), 0, size - 1)
    return u, v, z, d


def mesh_colours(m):
    """(uv, texture as an RGB uint8 array, vertex colours) of a mesh; the missing ones are None."""
    vis = m.visual
    mat = getattr(vis, "material", None)
    tex = getattr(mat, "baseColorTexture", None) or getattr(mat, "image", None)
    uv = getattr(vis, "uv", None)
    if tex is not None and uv is not None and len(uv) == len(m.vertices):
        return np.asarray(uv, float), np.asarray(tex.convert("RGB")), None
    vc = getattr(vis, "vertex_colors", None)
    if vc is not None and len(vc) == len(m.vertices):
        return None, None, np.asarray(vc, float)[:, :3]
    return None, None, None


def _bilinear(tex, uv):
    """Texture colour at each UV, blended from the four nearest texels (glTF convention: v up, texel centres)."""
    h, w = tex.shape[:2]
    fx, fy = (uv[:, 0] % 1.0) * w - 0.5, (1 - uv[:, 1] % 1.0) * h - 0.5
    x0, y0 = np.floor(fx).astype(int), np.floor(fy).astype(int)
    ax, ay = (fx - x0)[:, None], (fy - y0)[:, None]
    x0, x1 = np.clip(x0, 0, w - 1), np.clip(x0 + 1, 0, w - 1)
    y0, y1 = np.clip(y0, 0, h - 1), np.clip(y0 + 1, 0, h - 1)
    t = tex.astype(float)
    return (t[y0, x0] * (1 - ax) * (1 - ay) + t[y0, x1] * ax * (1 - ay)
            + t[y1, x0] * (1 - ax) * ay + t[y1, x1] * ax * ay)


def render_mesh(vertices, faces, az, el, size=512, uv=None, tex=None, vcol=None, ss=2, chunk=3_000_000):
    """The model's real triangles seen from (az, el), orthographic, filling 85% of the frame like the cut-outs.
    Returns an RGB uint8 image (size x size) on a light grey background.

    Replaced the point splat: each pixel now takes the nearest triangle (a depth buffer), the texture is
    blended from its four nearest texels, the shading is smooth across faces, and the image is drawn at `ss` times
    the size and shrunk, so the edges are clean. The dot renders had rough edges and dark specks that GPT and sellers
    read as faults in the texture. The shading keeps the mean colour, so a dark product still looks dark next to its
    photo (refine eval). The outline scores do not use this. worker/stage_render.py has the same function."""
    V, F = np.asarray(vertices, float), np.asarray(faces, np.int64)
    a, e = np.radians(az), np.radians(el)
    d = np.array([np.cos(e) * np.sin(a), np.sin(e), np.cos(e) * np.cos(a)])
    right = np.cross([0, 1, 0], d)
    right = right / np.linalg.norm(right) if np.linalg.norm(right) > 1e-6 else np.array([1.0, 0, 0])
    up = np.cross(d, right)
    x, y, z = V @ right, V @ up, V @ d
    x, y = x - (x.max() + x.min()) / 2, y - (y.max() + y.min()) / 2
    S = size * ss
    s = 0.85 * S / (2 * np.abs(np.c_[x, y]).max())
    px, py = x * s + S / 2, S / 2 - y * s
    # smooth shading: area-weighted vertex normals, the same light as before (0.55 ambient + 0.45 facing the camera)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, F[:, k], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    vshade = np.clip(0.55 + 0.45 * np.abs(vn @ d), 0, 1)

    X, Y, Z = px[F], py[F], z[F]
    area = (X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0]) - (X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0])
    i0 = np.clip(np.ceil(X.min(1) - 0.5), 0, S).astype(np.int64)  # pixel i is hit when its centre i + 0.5 is inside
    i1 = np.clip(np.floor(X.max(1) - 0.5), -1, S - 1).astype(np.int64)
    j0 = np.clip(np.ceil(Y.min(1) - 0.5), 0, S).astype(np.int64)
    j1 = np.clip(np.floor(Y.max(1) - 0.5), -1, S - 1).astype(np.int64)
    nx, ny = i1 - i0 + 1, j1 - j0 + 1
    cnt = np.where((nx > 0) & (ny > 0) & (np.abs(area) > 1e-12), nx * ny, 0)
    keep = []
    ends = np.cumsum(cnt)
    lo = 0
    while lo < len(F):  # a few million candidate pixels at a time keeps the memory small
        hi = max(lo + 1, int(np.searchsorted(ends, (ends[lo - 1] if lo else 0) + chunk, side="right")))
        idx = np.arange(lo, min(hi, len(F)))
        lo = hi
        c = cnt[idx]
        if not c.sum():
            continue
        f = np.repeat(idx, c)
        k = np.arange(len(f)) - np.repeat(np.cumsum(c) - c, c)
        ii, jj = i0[f] + k % nx[f], j0[f] + k // nx[f]
        cx, cy = ii + 0.5, jj + 0.5
        w0 = ((X[f, 1] - cx) * (Y[f, 2] - cy) - (X[f, 2] - cx) * (Y[f, 1] - cy)) / area[f]
        w1 = ((X[f, 2] - cx) * (Y[f, 0] - cy) - (X[f, 0] - cx) * (Y[f, 2] - cy)) / area[f]
        w2 = 1 - w0 - w1
        ins = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        f, w0, w1, w2 = f[ins], w0[ins], w1[ins], w2[ins]
        keep.append((jj[ins] * S + ii[ins], w0 * Z[f, 0] + w1 * Z[f, 1] + w2 * Z[f, 2], f, w0, w1, w2))
    img = np.full((S * S, 3), 235.0)
    if keep:
        pix, depth, f, w0, w1, w2 = (np.concatenate(p) for p in zip(*keep))
        near = np.full(S * S, -np.inf)
        np.maximum.at(near, pix, depth)  # z grows toward the camera
        win = np.flatnonzero(depth >= near[pix])
        win = win[np.unique(pix[win], return_index=True)[1]]  # one triangle per pixel on a tie
        pix, f, w = pix[win], f[win], np.c_[w0[win], w1[win], w2[win]]
        corners = F[f]
        if tex is not None and uv is not None:
            col = _bilinear(tex, (uv[corners] * w[:, :, None]).sum(1))
        elif vcol is not None:
            col = (vcol[corners] * w[:, :, None]).sum(1)
        else:
            col = np.full((len(f), 3), 170.0)
        sh = (vshade[corners] * w).sum(1)
        img[pix] = np.clip(col * (sh / sh.mean())[:, None], 0, 255)
    im = Image.fromarray(img.reshape(S, S, 3).astype(np.uint8))
    return np.asarray(im.resize((size, size), Image.BOX) if ss > 1 else im)  # BOX: no bright ring at the edges


def _shift_all(mask: np.ndarray, k: int, op) -> np.ndarray:
    """OR (dilate) or AND (erode) of the mask shifted over a k x k square, done per axis."""
    r, (h, w) = k // 2, mask.shape
    p = np.pad(mask, r, constant_values=(op is np.logical_and))
    rows = p[0:h, :].copy()
    for i in range(1, k):
        op(rows, p[i:i + h, :], out=rows)
    out = rows[:, 0:w].copy()
    for i in range(1, k):
        op(out, rows[:, i:i + w], out=out)
    return out


def close(mask: np.ndarray, k=5) -> np.ndarray:
    """Morphological closing (dilate then erode), as cv2.morphologyEx(MORPH_CLOSE) with a k x k square."""
    return _shift_all(_shift_all(mask.astype(bool), k, np.logical_or), k, np.logical_and)


def outline(pts, az, el, size=SIZE) -> np.ndarray:
    u, v, _, _ = project(pts, az, el, size)
    mask = np.zeros((size, size), bool)
    mask[v, u] = True
    return close(mask)


def _crop_box(mask):
    rows, cols = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
    if len(cols) == 0:
        return None
    return cols[0], rows[0], cols[-1] + 1, rows[-1] + 1


def normalise(img: np.ndarray, mask: np.ndarray, size=NORM, resample=Image.NEAREST):
    """Crop to the outline and centre it at a fixed scale, so photo and render can be compared pixel by pixel.
    Returns (image or None, mask). `img` may be None to normalise only the mask."""
    box = _crop_box(mask)
    out_mask = np.zeros((size, size), bool)
    out_img = np.zeros((size, size, 3), np.uint8) if img is not None else None
    if box is None:
        return out_img, out_mask
    x0, y0, x1, y1 = box
    h, w = y1 - y0, x1 - x0
    k = (size - 2) / max(h, w)
    nw, nh = max(1, round(w * k)), max(1, round(h * k))
    oy, ox = (size - nh) // 2, (size - nw) // 2
    m = Image.fromarray(mask[y0:y1, x0:x1].astype(np.uint8) * 255).resize((nw, nh), Image.NEAREST)
    out_mask[oy:oy + nh, ox:ox + nw] = np.asarray(m) > 0
    if img is not None:
        c = Image.fromarray(img[y0:y1, x0:x1].astype(np.uint8)).resize((nw, nh), resample)
        out_img[oy:oy + nh, ox:ox + nw] = np.asarray(c)
    return out_img, out_mask


def iou(a: np.ndarray, b: np.ndarray, a_normalised=False) -> float:
    if not a_normalised:
        _, a = normalise(None, a)
    _, b = normalise(None, b)
    union = (a | b).sum()
    return float((a & b).sum() / union) if union else 0.0


def best_pose(photo_mask, sparse, az):
    best = (-1.0, 0, 0)
    _, pm = normalise(None, photo_mask)
    for el in ELEVATIONS:
        for off in AZ_OFFSETS:
            s = iou(pm, outline(sparse, az + off, el, NORM), a_normalised=True)
            if s > best[0]:
                best = (s, el, off)
    return best


def colour_image(pts, rgb, az, el, size=SIZE, region=None):
    """Unshaded colour render (nearest point wins) and its mask; with `region`, also which pixels show it."""
    u, v, z, _ = project(pts, az, el, size)
    o = np.argsort(z)  # far first, near overwrites
    img = np.zeros((size, size, 3), np.uint8)
    img[v[o], u[o]] = np.clip(rgb[o], 0, 255).astype(np.uint8)
    hit = np.zeros((size, size), bool)
    hit[v, u] = True
    reg = None
    if region is not None:
        reg = np.zeros((size, size), bool)
        last = np.full((size, size), -1, int)
        last[v[o], u[o]] = o  # the point that ended up visible at each pixel
        seen = last >= 0
        reg[seen] = region[last[seen]]
    return img, hit, reg


@dataclass
class Overlap:
    """Photo and render pixels of one view where both show the product, lined up by the outline crops."""
    photo: np.ndarray  # N x 3
    render: np.ndarray  # N x 3
    region: np.ndarray | None  # N bools: the pixel shows the edited region


def overlap(photo_rgba: np.ndarray, render: np.ndarray, render_mask: np.ndarray,
            region_mask: np.ndarray | None = None) -> Overlap | None:
    p_img, p_mask = normalise(photo_rgba[..., :3], photo_rgba[..., 3] > 127, resample=Image.BILINEAR)
    r_img, r_mask = normalise(render, render_mask, resample=Image.NEAREST)
    both = p_mask & r_mask
    if both.sum() < 50:
        return None
    reg = _same_crop(region_mask, render_mask)[both] if region_mask is not None else None  # same crop as r_img
    return Overlap(p_img[both].astype(float), r_img[both].astype(float), reg)


def colour_gain(views: list[Overlap]) -> np.ndarray:
    """One gain per channel for the whole model, from the medians over every view: the backend matches the model's
    overall colour to the photos the same way (true_size.match_colour). Per view it would hide "this side is
    lighter", because a view that shows only that side would be matched to it."""
    a = np.concatenate([o.photo for o in views])
    b = np.concatenate([o.render for o in views])
    return np.median(a, 0) / np.maximum(np.median(b, 0), 1.0)


def colour_diff(o: Overlap, gain: np.ndarray, region=False) -> float | None:
    """Mean colour difference (0..1, per channel) after the overall colour match: patterns, light and dark
    areas, labels, not the white balance. region=True averages only the edited region's pixels."""
    d = np.abs(o.photo - np.clip(o.render * gain, 0, 255)).mean(1) / 255
    if region:
        if o.region is None or o.region.sum() < 20:
            return None
        d = d[o.region]
    return round(float(d.mean()), 4)


def _same_crop(mask: np.ndarray, frame_mask: np.ndarray, size=NORM) -> np.ndarray:
    """Normalise `mask` with the crop box and scale of `frame_mask`."""
    box = _crop_box(frame_mask)
    out = np.zeros((size, size), bool)
    if box is None:
        return out
    x0, y0, x1, y1 = box
    h, w = y1 - y0, x1 - x0
    k = (size - 2) / max(h, w)
    nw, nh = max(1, round(w * k)), max(1, round(h * k))
    oy, ox = (size - nh) // 2, (size - nw) // 2
    m = Image.fromarray(mask[y0:y1, x0:x1].astype(np.uint8) * 255).resize((nw, nh), Image.NEAREST)
    out[oy:oy + nh, ox:ox + nw] = np.asarray(m) > 0
    return out


@dataclass
class Score:
    iou: dict = field(default_factory=dict)  # view -> outline overlap with the photo, 0..1
    pose: dict = field(default_factory=dict)  # view -> {"elevation_deg", "azimuth_offset_deg"}
    colour: dict = field(default_factory=dict)  # view -> colour difference to the photo, 0..1 (lower is better)
    colour_region: dict = field(default_factory=dict)  # the same inside the edited region only
    region_pixels: dict = field(default_factory=dict)  # how many pixels of each view show the region

    def dict(self):
        return asdict(self)

    def mean_iou(self) -> float | None:
        vals = [self.iou[v] for v in SIDE_VIEWS if v in self.iou]
        return round(sum(vals) / len(vals), 4) if vals else None

    def mean_colour(self, region=False) -> float | None:
        """Mean over the views; for the region, weighted by how much of it each view shows, so a few pixels of a
        face seen edge-on at the outline do not count as much as the view that looks straight at it."""
        if region:
            w = {v: self.region_pixels.get(v, 0) for v in self.colour_region}
            total = sum(w.values())
            return round(sum(self.colour_region[v] * w[v] for v in w) / total, 4) if total else None
        vals = [x for x in self.colour.values() if x is not None]
        return round(sum(vals) / len(vals), 4) if vals else None


def cutouts_of(folder) -> dict[str, np.ndarray]:
    """view -> RGBA array of the worker's cut-outs (background removed)."""
    out = {}
    for v in VIEWS:
        f = Path(folder) / f"{v}.png"
        if f.exists():
            out[v] = np.asarray(Image.open(f).convert("RGBA"))
    return out


def score_points(p: Points, cutouts: dict[str, np.ndarray], stated_mm=None, poses: dict | None = None,
                 region: np.ndarray | None = None) -> Score:
    """Score sampled points against the cut-outs. `poses` (from an earlier score or the worker's metrics) skips
    the pose search, so two versions of a model are compared from exactly the same viewpoints.
    `region` is a bool per point: the colour difference is then also measured inside it."""
    pts = p.xyz - (p.xyz.max(0) + p.xyz.min(0)) / 2
    if stated_mm:
        pts = fit_to_size(pts, stated_mm)
    step = max(1, len(pts) // 20_000)
    sc = Score()
    seen: dict[str, Overlap] = {}
    for view, (az, el) in VIEWS.items():
        if view not in cutouts:
            continue
        photo = cutouts[view]
        pmask = photo[..., 3] > 127
        if el == 0:
            given = (poses or {}).get(view)
            if given:
                bel, off = int(given.get("elevation_deg", 0)), int(given.get("azimuth_offset_deg", 0))
            else:
                _, bel, off = best_pose(pmask, pts[::step], az)
            sc.pose[view] = {"elevation_deg": bel, "azimuth_offset_deg": off}
            # rendered at the compared size (NORM), not 512: denser points, no gaps on big flat faces
            sc.iou[view] = round(iou(pmask, outline(pts, az + off, bel, NORM)), 4)
            img, hit, reg = colour_image(pts, p.rgb, az + off, bel, NORM, region=region)
            o = overlap(photo, img, close(hit), reg if region is not None and reg is not None and reg.any() else None)
            if o is not None:
                seen[view] = o
        else:  # top and bottom have no fixed "up": try the quarter turns and the mirror, keep the best
            mask = outline(pts, az, el, NORM)
            sc.iou[view] = round(max(iou(np.rot90(q, k), mask) for q in (pmask, pmask[:, ::-1]) for k in range(4)), 4)
    if seen:
        gain = colour_gain(list(seen.values()))
        for view, o in seen.items():
            sc.colour[view] = colour_diff(o, gain)
            if o.region is not None:
                c = colour_diff(o, gain, region=True)
                if c is not None:
                    sc.colour_region[view] = c
                    sc.region_pixels[view] = int(o.region.sum())
    return sc


def score_file(glb, cutouts_dir, stated_mm=None, poses=None, n=250_000) -> Score:
    return score_points(sample(load_mesh(glb), n), cutouts_of(cutouts_dir), stated_mm, poses)
