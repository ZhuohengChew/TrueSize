"""Stage 3 of the Colab worker: render the finished model from the photo directions and score the overlap.

usage:  python stage_render.py MODEL.glb VIEWS_DIR OUT_DIR [LENGTH_MM WIDTH_MM HEIGHT_MM]
Writes OUT_DIR/{view}.jpg for front, left, back, right, top, bottom and OUT_DIR/metrics.json:
  iou[view]           outline overlap between the seller's cut-out and the model, 0..1. With a stated size the
                      model is first fitted to it, as the backend does, so the score is for what buyers see.
  iou_before_size_fit the same for the generator's untouched output
  pose[view]          the camera height and side offset that matched the photo best. A large elevation means
                      the seller photographed from above instead of level.
  iou_mirrored[view]  the photo mirrored against the same render. If this is much higher for left and right,
                      the two photos were swapped.
CPU only. Pictures: the model's real triangles, orthographic, with the texture blended per pixel (render_mesh).
Scores: outlines from surface points, the tested method from render_preview.py.
Photos are perspective and renders are orthographic, so a perfect model still scores a little under 1.
"""
import json
import pathlib
import sys

import cv2
import numpy as np
import trimesh
from PIL import Image

# view -> (azimuth, elevation) in degrees. Azimuth 0 looks at the front; the camera walks to the product's left.
VIEWS = {"front": (0, 0), "left": (90, 0), "back": (180, 0), "right": (270, 0), "top": (0, 90), "bottom": (0, -90)}
SIZE = 512


def load(path):
    g = trimesh.load(path)
    return list(g.geometry.values())[0] if isinstance(g, trimesh.Scene) else g


def project(pts, az, el, size=SIZE):
    """Orthographic camera. Returns pixel columns, rows, depth and the view direction."""
    a, e = np.radians(az), np.radians(el)
    d = np.array([np.cos(e) * np.sin(a), np.sin(e), np.cos(e) * np.cos(a)])
    right = np.cross([0, 1, 0], d)
    right = right / np.linalg.norm(right) if np.linalg.norm(right) > 1e-6 else np.array([1.0, 0, 0])
    up = np.cross(d, right)
    x, y, z = pts @ right, pts @ up, pts @ d
    x, y = x - (x.max() + x.min()) / 2, y - (y.max() + y.min()) / 2
    s = 0.85 * size / (2 * np.abs(np.c_[x, y]).max())  # the product fills 85% of the frame, like the cut-outs
    u = np.clip((x * s + size / 2).astype(int), 0, size - 1)
    v = np.clip((size / 2 - y * s).astype(int), 0, size - 1)
    return u, v, z, d


def outline(pts, az, el, size=SIZE):
    u, v, _, _ = project(pts, az, el, size)
    mask = np.zeros((size, size), np.uint8)
    mask[v, u] = 255
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))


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
    photo (refine eval). The outline scores do not use this. api/app/geometry/scoring.py has the same function."""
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


def render(V, m, colours, az, el):
    """render_mesh as BGR, for cv2.imwrite."""
    return np.ascontiguousarray(render_mesh(V, m.faces, az, el, SIZE, *colours)[..., ::-1])


def fit_to_size(pts, stated_mm):
    """The same per-axis fit the backend applies, so the score describes the model buyers will see."""
    ext = pts.max(0) - pts.min(0)
    li, wi = (2, 0) if ext[2] >= ext[0] else (0, 2)
    L, W = max(stated_mm[0], stated_mm[1]), min(stated_mm[0], stated_mm[1])
    k = np.ones(3)
    k[li], k[wi], k[1] = L / ext[li], W / ext[wi], stated_mm[2] / ext[1]
    return pts * k


def normalise(mask, size=256):
    """Crop to the outline and centre it at a fixed scale, so two masks can be compared."""
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return np.zeros((size, size), bool)
    crop = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    k = (size - 2) / max(crop.shape)
    crop = cv2.resize(crop, (max(1, round(crop.shape[1] * k)), max(1, round(crop.shape[0] * k))), interpolation=cv2.INTER_NEAREST)
    out = np.zeros((size, size), np.uint8)
    y0, x0 = (size - crop.shape[0]) // 2, (size - crop.shape[1]) // 2
    out[y0:y0 + crop.shape[0], x0:x0 + crop.shape[1]] = crop
    return out > 0


def iou(a, b):
    a, b = normalise(a), normalise(b)
    union = (a | b).sum()
    return float((a & b).sum() / union) if union else 0.0


# Sellers rarely hold the phone exactly level or exactly square-on, so the camera pose is searched, not assumed.
ELEVATIONS = range(0, 65, 5)
AZ_OFFSETS = (-15, -10, -5, 0, 5, 10, 15)


def best_pose(photo, sparse, az):
    best = (-1.0, 0, 0)
    for el in ELEVATIONS:
        for off in AZ_OFFSETS:
            score = iou(photo, outline(sparse, az + off, el, 256))
            if score > best[0]:
                best = (score, el, off)
    return best


def main(model, views_dir, out_dir, *size):
    views_dir, out_dir = pathlib.Path(views_dir), pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    m = load(model)
    pts = trimesh.sample.sample_surface(m, 1_200_000)[0]  # the outlines for the scores
    pts = pts - (pts.max(0) + pts.min(0)) / 2
    V = m.vertices - (m.vertices.max(0) + m.vertices.min(0)) / 2  # the triangles for the pictures
    colours = mesh_colours(m)
    stated = [float(x) for x in size[:3]] if len(size) >= 3 else None
    raw_pts = pts
    if stated:
        pts, V = fit_to_size(pts, stated), fit_to_size(V, stated)
    step = max(1, len(pts) // 150_000)  # the pose search only needs the outline
    scores, raw_scores, mirrored, pose = {}, {}, {}, {}
    for view, (az, el) in VIEWS.items():
        cut = views_dir / f"{view}.png"
        if not cut.exists():
            cv2.imwrite(str(out_dir / f"{view}.jpg"), render(V, m, colours, az, el), [cv2.IMWRITE_JPEG_QUALITY, 88])
            continue
        photo = np.asarray(Image.open(cut).convert("RGBA"))[..., 3]
        if el == 0:
            score, bel, off = best_pose(photo, pts[::step], az)
            scores[view] = round(iou(photo, outline(pts, az + off, bel)), 4)
            pose[view] = {"elevation_deg": bel, "azimuth_offset_deg": off}
            mirrored[view] = round(iou(photo[:, ::-1], outline(pts, az + off, bel)), 4)
            if stated:
                raw_scores[view] = round(best_pose(photo, raw_pts[::step], az)[0], 4)
            img = render(V, m, colours, az + off, bel)  # shown to the seller from the photo's own viewpoint
        else:
            # top and bottom photos have no fixed "up": try the four quarter turns and the mirror, keep the best
            mask = outline(pts, az, el)
            scores[view] = round(max(iou(np.rot90(p, k), mask) for p in (photo, photo[:, ::-1]) for k in range(4)), 4)
            img = render(V, m, colours, az, el)
        cv2.imwrite(str(out_dir / f"{view}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 88])
    metrics = {"iou": scores, "iou_before_size_fit": raw_scores, "iou_mirrored": mirrored, "pose": pose,
               "scored_at_stated_size": bool(stated), "render_size": SIZE}
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=1))
    print(json.dumps(metrics), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
