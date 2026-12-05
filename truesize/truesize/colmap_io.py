"""Read COLMAP text models (cameras.txt / images.txt) and binary model headers."""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .geometry import qvec_to_rotmat


@dataclass
class View:
    name: str
    K: np.ndarray
    R: np.ndarray  # world -> camera
    t: np.ndarray

    @property
    def P(self) -> np.ndarray:
        return self.K @ np.hstack([self.R, self.t[:, None]])

    @property
    def center(self) -> np.ndarray:
        return -self.R.T @ self.t


def _data_lines(path: Path) -> list[str]:
    return [ln.rstrip("\n") for ln in path.read_text().splitlines() if not ln.startswith("#")]


def read_text_model(model_dir: Path) -> list[View]:
    cams = {}
    for ln in _data_lines(model_dir / "cameras.txt"):
        if not ln.strip():
            continue
        p = ln.split()
        cid, model, params = int(p[0]), p[1], list(map(float, p[4:]))
        if model == "PINHOLE":
            fx, fy, cx, cy = params[:4]
        elif model in ("SIMPLE_PINHOLE", "SIMPLE_RADIAL", "RADIAL"):
            fx = fy = params[0]
            cx, cy = params[1], params[2]
        else:
            fx, fy, cx, cy = params[:4]
        cams[cid] = np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1.0]])

    lines = _data_lines(model_dir / "images.txt")
    views = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        p = ln.split()
        if len(p) >= 10 and p[0].isdigit():
            q = list(map(float, p[1:5]))
            t = np.array(list(map(float, p[5:8])))
            views.append(View(name=" ".join(p[9:]), K=cams[int(p[8])], R=qvec_to_rotmat(q), t=t))
            i += 2  # skip POINTS2D line (may be empty)
        else:
            i += 1
    return views


def count_registered_images(model_dir: Path) -> int:
    """Number of registered images in a binary or text COLMAP model."""
    b = model_dir / "images.bin"
    if b.exists():
        with b.open("rb") as f:
            return struct.unpack("<Q", f.read(8))[0]
    t = model_dir / "images.txt"
    if t.exists():
        return sum(1 for ln in _data_lines(t) if ln.split() and ln.split()[0].isdigit()
                   and len(ln.split()) >= 10) // 1
    return 0
