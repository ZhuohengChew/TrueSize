"""Turn the raw OpenMVS mesh into a clean, true-size, AR-ready product model."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import trimesh
from trimesh.graph import connected_components


@dataclass
class Dimensions:
    length_mm: float
    width_mm: float
    height_mm: float
    footprint_angle_deg: float
    faces_kept: int
    faces_total: int


def load_mesh(path: Path) -> trimesh.Trimesh:
    m = trimesh.load(str(path), force="mesh", process=False)
    if not isinstance(m, trimesh.Trimesh) or len(m.faces) == 0:
        raise RuntimeError(f"Could not load a mesh from {path}")
    return m


def isolate_object(mesh: trimesh.Trimesh, board_x: tuple[float, float],
                   board_y: tuple[float, float], floor_cut_mm: float = 2.0,
                   region_margin: float = 0.5, merge_tol: float = 20.0) -> trimesh.Trimesh:
    """Keep only the product: above the board plane, near the board, main connected part.

    `mesh` must already be in board coordinates (mm, z up, board plane z = 0).
    `board_x` / `board_y` are the board's extent in that frame.
    """
    v = mesh.vertices
    tri_z = v[mesh.faces][:, :, 2]
    cent = v[mesh.faces].mean(1)

    (x0, x1), (y0, y1) = sorted(board_x), sorted(board_y)
    mx, my = (x1 - x0) * region_margin, (y1 - y0) * region_margin
    in_region = ((cent[:, 0] > x0 - mx) & (cent[:, 0] < x1 + mx) &
                 (cent[:, 1] > y0 - my) & (cent[:, 1] < y1 + my))
    above = tri_z.min(1) > floor_cut_mm
    keep = np.where(in_region & above)[0]
    if len(keep) == 0:
        raise RuntimeError("No geometry found above the board. Is the product on the board?")

    sub = mesh.submesh([keep], append=True, repair=False)
    # Textured meshes duplicate vertices along UV seams (OpenMVS: thousands of patches), so
    # compute connectivity on a copy with positions merged; face order is unchanged.
    topo = trimesh.Trimesh(sub.vertices.copy(), sub.faces.copy(), process=False)
    topo.merge_vertices(merge_tex=True, merge_norm=True)
    labels = connected_components(topo.face_adjacency, nodes=np.arange(len(topo.faces)),
                                  min_len=1, engine="scipy")
    areas = sub.area_faces
    comps = sorted(labels, key=lambda c: -areas[c].sum())

    def on_board(c):  # product is placed on the board, background clutter is not
        cc = sub.vertices[sub.faces[c]].reshape(-1, 3).mean(0)
        return x0 <= cc[0] <= x1 and y0 <= cc[1] <= y1

    main = next((c for c in comps if on_board(c)), comps[0])
    comps = [main] + [c for c in comps if c is not main]
    lo, hi = sub.vertices[sub.faces[main]].reshape(-1, 3).min(0), \
        sub.vertices[sub.faces[main]].reshape(-1, 3).max(0)
    main_area = areas[main].sum()
    selected = [main]
    for c in comps[1:]:
        if areas[c].sum() < 0.02 * main_area:
            break
        cc = sub.vertices[sub.faces[c]].reshape(-1, 3).mean(0)
        if np.all(cc > lo - merge_tol) and np.all(cc < hi + merge_tol):  # touching main body
            selected.append(c)
    faces = np.concatenate(selected)
    obj = sub.submesh([faces], append=True, repair=False)
    obj.remove_unreferenced_vertices()
    return obj


def smooth_seam_safe(obj: trimesh.Trimesh, iterations: int) -> trimesh.Trimesh:
    """Volume-preserving Taubin smoothing that keeps UV seams closed.

    Textured meshes duplicate vertices along UV seams; smoothing them independently would
    tear the surface. Smooth a position-merged copy, then copy positions back.
    """
    if iterations <= 0:
        return obj
    key = np.round(obj.vertices, 9)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    merged = trimesh.Trimesh(uniq, inv.reshape(-1)[obj.faces], process=False)
    trimesh.smoothing.filter_taubin(merged, lamb=0.5, nu=-0.53, iterations=iterations)
    obj.vertices = merged.vertices[inv.reshape(-1)]
    return obj


def measure(obj: trimesh.Trimesh, faces_total: int) -> Dimensions:
    v = obj.vertices
    height = float(np.percentile(v[:, 2], 99.9))  # board plane is z = 0
    (_, _), (a, b), ang = cv2.minAreaRect(v[:, :2].astype(np.float32))
    L, W = (a, b) if a >= b else (b, a)
    return Dimensions(float(L), float(W), height, float(ang), len(obj.faces), faces_total)


def to_ar_glb(obj: trimesh.Trimesh, out_glb: Path) -> Path:
    """Centre on footprint, bottom on floor, mm -> m, z-up -> glTF y-up, export GLB."""
    m = obj.copy()
    c = m.vertices[:, :2]
    cx, cy = (c.min(0) + c.max(0)) / 2
    T = np.eye(4)
    T[:2, 3] = [-cx, -cy]          # z = 0 already is the floor (board plane)
    S = np.diag([0.001, 0.001, 0.001, 1.0])
    Rx = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])  # (x,y,z)->(x,z,-y)
    m.apply_transform(Rx @ S @ T)
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    m.export(str(out_glb))
    return out_glb
