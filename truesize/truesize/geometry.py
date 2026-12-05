"""Pure geometry helpers: quaternions, triangulation, similarity fitting."""
from __future__ import annotations

import numpy as np


def qvec_to_rotmat(q) -> np.ndarray:
    w, x, y, z = q
    return np.array([
        [1 - 2 * y * y - 2 * z * z, 2 * x * y - 2 * w * z, 2 * x * z + 2 * w * y],
        [2 * x * y + 2 * w * z, 1 - 2 * x * x - 2 * z * z, 2 * y * z - 2 * w * x],
        [2 * x * z - 2 * w * y, 2 * y * z + 2 * w * x, 1 - 2 * x * x - 2 * y * y],
    ])


def triangulate_dlt(projections: list[np.ndarray], points2d: list[np.ndarray]) -> np.ndarray:
    """Linear triangulation of one point seen in >= 2 views. P is 3x4."""
    rows = []
    for P, (u, v) in zip(projections, points2d):
        rows.append(u * P[2] - P[0])
        rows.append(v * P[2] - P[1])
    _, _, vt = np.linalg.svd(np.asarray(rows))
    X = vt[-1]
    return X[:3] / X[3]


def project(P: np.ndarray, X: np.ndarray) -> tuple[np.ndarray, float]:
    """Project 3D point; returns (pixel, depth)."""
    h = P @ np.append(X, 1.0)
    return h[:2] / h[2], h[2]


def umeyama(src: np.ndarray, dst: np.ndarray):
    """Similarity (s, R, t) minimising ||dst - (s R src + t)||. src, dst: N x 3."""
    mu_s, mu_d = src.mean(0), dst.mean(0)
    xs, xd = src - mu_s, dst - mu_d
    cov = xd.T @ xs / len(src)
    U, D, Vt = np.linalg.svd(cov)
    S = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0:
        S[2, 2] = -1
    R = U @ S @ Vt
    var_s = (xs ** 2).sum() / len(src)
    s = np.trace(np.diag(D) @ S) / var_s
    t = mu_d - s * R @ mu_s
    return s, R, t


def similarity_matrix(s: float, R: np.ndarray, t: np.ndarray) -> np.ndarray:
    M = np.eye(4)
    M[:3, :3] = s * R
    M[:3, 3] = t
    return M
