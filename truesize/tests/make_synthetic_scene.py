"""Render a synthetic capture (textured box on the ChArUco board) with known size.

Used as an end-to-end integration test of COLMAP + OpenMVS + scaling:
    python tests/make_synthetic_scene.py captures/synthetic_box
    python run.py scan captures/synthetic_box --name synthetic_box
Ground truth: 100 x 70 x 80 mm.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from truesize.board import BoardSpec  # noqa: E402

BOX = (100.0, 70.0, 80.0)
W, H, F = 1600, 1200, 1500.0
rng = np.random.default_rng(1)


def noise_texture(h, w, scale=8):
    small = rng.integers(0, 255, (h // scale + 1, w // scale + 1, 3), dtype=np.uint8)
    t = cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)
    fine = rng.integers(-40, 40, (h, w, 3))
    return np.clip(t.astype(int) + fine, 0, 255).astype(np.uint8)


def look_at(c, target):
    z = target - c
    z /= np.linalg.norm(z)
    x = np.cross(z, [0, 0, 1.0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    R = np.stack([x, y, z])
    return R, -R @ c


def main(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    spec = BoardSpec()
    bw, bh = spec.width_mm, spec.height_mm
    board = cv2.cvtColor(spec.to_cv().generateImage((int(bw * 6), int(bh * 6)), marginSize=0),
                         cv2.COLOR_GRAY2BGR)
    cx, cy = bw / 2, bh / 2
    L, Wd, Ht = BOX
    x0, x1, y0, y1 = cx - L / 2, cx + L / 2, cy - Wd / 2, cy + Wd / 2

    # planar quads: (corners TL,TR,BR,BL in 3D, texture, outward normal or None)
    table = (np.array([[cx - 260, cy - 220, -0.5], [cx + 260, cy - 220, -0.5],
                       [cx + 260, cy + 220, -0.5], [cx - 260, cy + 220, -0.5]]),
             noise_texture(880, 1040, 16), None)
    # texture rows run toward -y so the print reads correctly when seen from above (+z)
    board_q = (np.array([[0, bh, 0], [bw, bh, 0], [bw, 0, 0], [0, 0, 0.0]]), board, None)
    faces = [
        (np.array([[x0, y0, Ht], [x1, y0, Ht], [x1, y1, Ht], [x0, y1, Ht]]), [0, 0, 1]),
        (np.array([[x0, y0, Ht], [x1, y0, Ht], [x1, y0, 0], [x0, y0, 0]]), [0, -1, 0]),
        (np.array([[x1, y1, Ht], [x0, y1, Ht], [x0, y1, 0], [x1, y1, 0]]), [0, 1, 0]),
        (np.array([[x1, y0, Ht], [x1, y1, Ht], [x1, y1, 0], [x1, y0, 0]]), [1, 0, 0]),
        (np.array([[x0, y1, Ht], [x0, y0, Ht], [x0, y0, 0], [x0, y1, 0]]), [-1, 0, 0]),
    ]
    box_q = [(c, noise_texture(400, 400, 6), np.array(n, float)) for c, n in faces]
    K = np.array([[F, 0, W / 2], [0, F, H / 2], [0, 0, 1]])
    target = np.array([cx, cy, 30.0])

    n = 0
    for height, radius, count in [(230, 420, 24), (420, 330, 24)]:
        for ang in np.linspace(0, 2 * np.pi, count, endpoint=False) + (0.13 if height > 300 else 0):
            c = target + np.array([radius * np.cos(ang), radius * np.sin(ang), height])
            R, t = look_at(c, target)
            img = np.full((H, W, 3), 90, np.uint8)
            quads = [table, board_q] + sorted(
                [q for q in box_q if np.dot(q[2], c - q[0].mean(0)) > 0],
                key=lambda q: -np.linalg.norm(c - q[0].mean(0)))
            for corners, tex, _ in quads:
                pc = (R @ corners.T).T + t
                if np.any(pc[:, 2] <= 1):
                    continue
                uv = (K @ pc.T).T
                uv = (uv[:, :2] / uv[:, 2:]).astype(np.float32)
                th, tw = tex.shape[:2]
                src = np.float32([[0, 0], [tw, 0], [tw, th], [0, th]])
                Hm = cv2.getPerspectiveTransform(src, uv)
                warped = cv2.warpPerspective(tex, Hm, (W, H), flags=cv2.INTER_LINEAR)
                mask = cv2.warpPerspective(np.full((th, tw), 255, np.uint8), Hm, (W, H))
                img[mask > 127] = warped[mask > 127]
            cv2.imwrite(str(out / f"syn_{n:03d}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
            n += 1
    print(f"wrote {n} images to {out}; ground truth {BOX} mm")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "captures/synthetic_box"))
