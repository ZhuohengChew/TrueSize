"""Recover true metric scale + floor plane from ChArUco corners seen in the photos.

Pipeline: detect board corners in undistorted images -> triangulate them using the
COLMAP camera poses -> fit a similarity transform from the reconstruction frame to
the board frame (millimetres, board plane z = 0, cameras on the +z side).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from .board import BoardSpec, detect_corners, reference_points_mm
from .colmap_io import View
from .geometry import project, similarity_matrix, triangulate_dlt, umeyama


@dataclass
class ScaleResult:
    matrix: np.ndarray           # 4x4: reconstruction frame -> board frame (mm)
    scale_mm_per_unit: float
    rms_mm: float                # residual of board corners after fitting
    corners_used: int
    images_with_board: int
    flipped: bool = False

    def board_extent(self, spec: BoardSpec) -> tuple[tuple[float, float], tuple[float, float]]:
        y = (-spec.height_mm, 0.0) if self.flipped else (0.0, spec.height_mm)
        return (0.0, spec.width_mm), y


Observations = dict[int, list[tuple[int, np.ndarray]]]  # corner id -> [(view idx, uv)]


def detect_in_views(views: list[View], image_dir: Path, spec: BoardSpec) -> Observations:
    obs: Observations = {}
    for vi, v in enumerate(views):
        img = cv2.imread(str(image_dir / v.name), cv2.IMREAD_GRAYSCALE)
        if img is None:
            continue
        det = detect_corners(img, spec)
        if det is None:
            continue
        for cid, uv in zip(*det):
            obs.setdefault(int(cid), []).append((vi, uv))
    return obs


def solve_scale(views: list[View], obs: Observations, spec: BoardSpec,
                max_reproj_px: float = 3.0, min_views: int = 3) -> ScaleResult:
    board_pts = reference_points_mm(spec)
    src, dst = [], []
    for cid, items in obs.items():
        if len(items) < min_views or cid not in board_pts:
            continue
        idx = list(range(len(items)))
        X = None
        for _ in range(3):  # triangulate, drop bad observations, repeat
            Ps = [views[items[i][0]].P for i in idx]
            uvs = [items[i][1] for i in idx]
            X = triangulate_dlt(Ps, uvs)
            errs = []
            for i in idx:
                px, depth = project(views[items[i][0]].P, X)
                errs.append(np.inf if depth <= 0 else np.linalg.norm(px - items[i][1]))
            keep = [i for i, e in zip(idx, errs) if e <= max_reproj_px]
            if len(keep) == len(idx):
                break
            idx = keep
            if len(idx) < min_views:
                X = None
                break
        if X is not None:
            src.append(X)
            dst.append(board_pts[cid])

    if len(src) < 6:
        raise RuntimeError(
            f"Only {len(src)} board corners could be triangulated (need >= 6). "
            "Make sure the whole ChArUco board is visible in many photos and not covered."
        )
    src, dst = np.asarray(src), np.asarray(dst)
    s, R, t = umeyama(src, dst)
    M = similarity_matrix(s, R, t)

    # Cameras must be above the board (+z). If not, flip 180 deg about x.
    centers = np.array([(M @ np.append(v.center, 1))[:3] for v in views])
    flipped = bool(np.median(centers[:, 2]) < 0)
    if flipped:
        flip = np.diag([1.0, -1.0, -1.0, 1.0])
        M = flip @ M
        dst = (flip[:3, :3] @ dst.T).T  # keep residual computation consistent

    fitted = (M[:3, :3] @ src.T).T + M[:3, 3]
    rms = float(np.sqrt(((fitted - dst) ** 2).sum(1).mean()))
    images = {vi for items in obs.values() for vi, _ in items}
    return ScaleResult(M, float(s), rms, len(src), len(images), flipped)
