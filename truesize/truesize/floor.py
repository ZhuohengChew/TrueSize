"""No-board mode: find the floor/table plane and the product without a printed marker.

- Floor  = dominant plane in the dense point cloud (RANSAC), oriented towards the cameras.
- Target = point the camera optical axes converge on (the seller orbits the product).
- Scale  = unknown (reconstruction units) until a reference length is supplied.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .colmap_io import View


@dataclass
class FloorFrame:
    matrix: np.ndarray        # 4x4: reconstruction -> floor frame (units, z up, z=0 floor)
    camera_distance: float    # median camera-to-target distance (units)
    inlier_ratio: float       # share of dense points on the floor plane
    target: np.ndarray        # target point in floor frame


def ray_convergence(views: list[View]) -> np.ndarray:
    """Least-squares point closest to all camera optical axes."""
    A, b = np.zeros((3, 3)), np.zeros(3)
    for v in views:
        d = v.R.T @ np.array([0, 0, 1.0])  # optical axis in world
        P = np.eye(3) - np.outer(d, d)
        A += P
        b += P @ v.center
    return np.linalg.solve(A, b)


def ransac_plane(pts: np.ndarray, thresh: float, iters: int = 800, seed: int = 0):
    rng = np.random.default_rng(seed)
    best_n, best_d, best_in = None, None, -1
    for _ in range(iters):
        a, b, c = pts[rng.choice(len(pts), 3, replace=False)]
        n = np.cross(b - a, c - a)
        nn = np.linalg.norm(n)
        if nn < 1e-12:
            continue
        n /= nn
        d = -n @ a
        inl = np.count_nonzero(np.abs(pts @ n + d) < thresh)
        if inl > best_in:
            best_n, best_d, best_in = n, d, inl
    # refine with least squares on inliers
    mask = np.abs(pts @ best_n + best_d) < thresh
    q = pts[mask]
    c = q.mean(0)
    n = np.linalg.svd(q - c, full_matrices=False)[2][-1]
    return n, -n @ c, mask.mean()


def estimate_floor(views: list[View], dense_pts: np.ndarray) -> FloorFrame:
    target = ray_convergence(views)
    centers = np.array([v.center for v in views])
    dist = float(np.median(np.linalg.norm(centers - target, axis=1)))

    # use points near the product (the table around it), not the far background
    near = dense_pts[np.linalg.norm(dense_pts - target, axis=1) < 1.2 * dist]
    if len(near) < 500:
        near = dense_pts
    rng = np.random.default_rng(0)
    sample = near[rng.choice(len(near), min(len(near), 150_000), replace=False)]
    n, d, ratio = ransac_plane(sample, thresh=0.004 * dist)

    if np.median(centers @ n + d) < 0:  # cameras must be above the floor
        n, d = -n, -d
    origin = target - (target @ n + d) * n  # target projected onto floor
    x = np.cross(n, [0, 0, 1.0]) if abs(n[2]) < 0.9 else np.cross(n, [1.0, 0, 0])
    x /= np.linalg.norm(x)
    y = np.cross(n, x)
    R = np.stack([x, y, n])
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = -R @ origin
    tgt = (M @ np.append(target, 1))[:3]
    return FloorFrame(M, dist, float(ratio), tgt)
