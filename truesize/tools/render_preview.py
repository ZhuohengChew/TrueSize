"""Offline preview renderer for TrueSize GLBs (no GPU/browser needed).

usage: python tools/render_preview.py out.jpg model1.glb [model2.glb ...]
Each model becomes one row of views; textures are sampled per surface point.
"""
import sys

import cv2
import numpy as np
import trimesh

VIEWS = [(0, 25), (90, 25), (180, 25), (270, 25), (45, 70), (0, 90)]


def colored_points(path, n=1_200_000):
    g = trimesh.load(path)
    m = list(g.geometry.values())[0] if isinstance(g, trimesh.Scene) else g
    pts, fi = trimesh.sample.sample_surface(m, n)
    vis = m.visual
    tex = getattr(getattr(vis, "material", None), "baseColorTexture", None)
    if tex is not None and getattr(vis, "uv", None) is not None:
        tex = np.asarray(tex.convert("RGB"))
        bary = trimesh.triangles.points_to_barycentric(m.vertices[m.faces[fi]], pts)
        uv = (vis.uv[m.faces[fi]] * bary[:, :, None]).sum(1)
        h, w = tex.shape[:2]
        px = np.clip((uv[:, 0] * (w - 1)).astype(int), 0, w - 1)
        py = np.clip(((1 - uv[:, 1]) * (h - 1)).astype(int), 0, h - 1)
        col = tex[py, px][:, ::-1].astype(float)
    else:  # untextured: light grey
        col = np.full((len(pts), 3), 170.0)
    return pts, col, m.face_normals[fi]


def render(pts, col, nrm, az, el, size=520, brighten=1.9):
    a, e = np.radians(az), np.radians(el)
    d = np.array([np.cos(e) * np.sin(a), np.sin(e), np.cos(e) * np.cos(a)])
    right = np.cross([0, 1, 0], d)
    right = right / np.linalg.norm(right) if np.linalg.norm(right) > 1e-6 else np.array([1.0, 0, 0])
    up = np.cross(d, right)
    c = pts - pts.mean(0)
    x, y, z = c @ right, c @ up, c @ d
    s = 0.85 * size / (2 * np.abs(np.c_[x, y]).max())
    u = np.clip((x * s + size / 2).astype(int), 0, size - 1)
    v = np.clip((size / 2 - y * s).astype(int), 0, size - 1)
    shade = np.clip(0.55 + 0.45 * np.abs(nrm @ d), 0, 1)
    cc = np.clip(col * shade[:, None] * brighten + 20, 0, 255).astype(np.uint8)
    img = np.full((size, size, 3), 225, np.uint8)
    o = np.argsort(z)  # far first, near overwrite
    img[v[o], u[o]] = cc[o]
    return img


def main(out, models):
    rows = []
    for p in models:
        pts, col, nrm = colored_points(p)
        row = np.hstack([render(pts, col, nrm, az, el) for az, el in VIEWS])
        cv2.putText(row, p.replace("\\", "/").split("/")[-2], (12, 34),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (30, 30, 200), 2, cv2.LINE_AA)
        rows.append(row)
    cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print("saved", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
