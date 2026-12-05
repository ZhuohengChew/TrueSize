"""ChArUco calibration board: definition, printable PDF, and detection.

The board is placed under the product. Its known square size gives the
reconstruction an exact millimetre scale, and its plane becomes the floor (z = 0).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

DICTIONARIES = {
    "DICT_4X4_50": cv2.aruco.DICT_4X4_50,
    "DICT_5X5_100": cv2.aruco.DICT_5X5_100,
    "DICT_6X6_250": cv2.aruco.DICT_6X6_250,
}


@dataclass
class BoardSpec:
    squares_x: int = 7
    squares_y: int = 5
    square_mm: float = 36.0
    marker_mm: float = 27.0
    dictionary: str = "DICT_5X5_100"

    def to_cv(self) -> cv2.aruco.CharucoBoard:
        d = cv2.aruco.getPredefinedDictionary(DICTIONARIES[self.dictionary])
        return cv2.aruco.CharucoBoard(
            (self.squares_x, self.squares_y), self.square_mm, self.marker_mm, d
        )

    @property
    def width_mm(self) -> float:
        return self.squares_x * self.square_mm

    @property
    def height_mm(self) -> float:
        return self.squares_y * self.square_mm

    def corner_points_mm(self) -> np.ndarray:
        """3D positions (mm, z = 0) of the inner chessboard corners, indexed by ChArUco id."""
        return np.asarray(self.to_cv().getChessboardCorners(), dtype=np.float64).reshape(-1, 3)

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(asdict(self), indent=2))

    @classmethod
    def load(cls, path: Path) -> "BoardSpec":
        return cls(**json.loads(path.read_text()))


def make_printable(spec: BoardSpec, out_pdf: Path, px_per_mm: int = 20) -> Path:
    """Render the board on an A4 landscape page at exact physical size."""
    page_w_mm, page_h_mm = 297, 210
    if spec.width_mm > page_w_mm - 20 or spec.height_mm > page_h_mm - 30:
        raise ValueError("Board does not fit on A4 landscape; reduce square_mm")

    page = np.full((page_h_mm * px_per_mm, page_w_mm * px_per_mm), 255, np.uint8)
    bw = int(round(spec.width_mm * px_per_mm))
    bh = int(round(spec.height_mm * px_per_mm))
    board_img = spec.to_cv().generateImage((bw, bh), marginSize=0, borderBits=1)
    x0 = (page.shape[1] - bw) // 2
    y0 = 12 * px_per_mm
    page[y0 : y0 + bh, x0 : x0 + bw] = board_img

    text_y = y0 + bh + 8 * px_per_mm
    lines = [
        "TrueSize ChArUco board - print at 100% / 'Actual size' (no 'Fit to page').",
        f"Check with a ruler: the full board width ({spec.squares_x} squares) must be "
        f"{spec.width_mm:.0f} mm. If not, pass --board-width-mm <measured> when scanning.",
    ]
    for i, line in enumerate(lines):
        cv2.putText(page, line, (x0, text_y + i * 7 * px_per_mm), cv2.FONT_HERSHEY_SIMPLEX,
                    0.09 * px_per_mm, 0, max(1, px_per_mm // 10), cv2.LINE_AA)

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(page).save(out_pdf, "PDF", resolution=px_per_mm * 25.4)
    Image.fromarray(page).save(out_pdf.with_suffix(".png"), dpi=(px_per_mm * 25.4,) * 2)
    return out_pdf


MARKER_KEY_BASE = 1000  # key = 1000 + 4 * marker_id + corner_index


def reference_points_mm(spec: BoardSpec) -> dict[int, np.ndarray]:
    """Known 3D position (mm, z = 0) of every detectable point, by key.

    Keys < 1000: ChArUco chessboard corners. Keys >= 1000: ArUco marker corners.
    """
    b = spec.to_cv()
    pts = {i: p for i, p in enumerate(np.asarray(b.getChessboardCorners(), float).reshape(-1, 3))}
    for mid, quad in zip(np.asarray(b.getIds()).reshape(-1), b.getObjPoints()):
        for k, p in enumerate(np.asarray(quad, float).reshape(4, 3)):
            pts[MARKER_KEY_BASE + 4 * int(mid) + k] = p
    return pts


def detect_corners(gray: np.ndarray, spec: BoardSpec, min_corners: int = 4):
    """Return (keys[N], points[N,2]) of detected board points (ChArUco + marker corners)."""
    detector = cv2.aruco.CharucoDetector(spec.to_cv())
    corners, ids, mcorners, mids = detector.detectBoard(gray)
    keys, pts = [], []
    if ids is not None:
        keys += ids.reshape(-1).astype(int).tolist()
        pts += corners.reshape(-1, 2).tolist()
    if mids is not None:
        crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.01)
        for mid, quad in zip(mids.reshape(-1), mcorners):
            q = cv2.cornerSubPix(gray, quad.reshape(4, 1, 2).astype(np.float32), (5, 5), (-1, -1),
                                 crit).reshape(4, 2)
            for k in range(4):
                keys.append(MARKER_KEY_BASE + 4 * int(mid) + k)
                pts.append(q[k].tolist())
    if len(keys) < min_corners:
        return None
    return np.asarray(keys, int), np.asarray(pts, np.float64)
