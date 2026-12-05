"""Synthetic tests: verify scale recovery and measurement without COLMAP/OpenMVS."""
import sys
from pathlib import Path

import cv2
import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from truesize.board import BoardSpec, detect_corners  # noqa: E402
from truesize.colmap_io import View  # noqa: E402
from truesize.geometry import qvec_to_rotmat, umeyama, similarity_matrix  # noqa: E402
from truesize.mesh_post import isolate_object, measure, to_ar_glb  # noqa: E402
from truesize.scale import solve_scale  # noqa: E402

rng = np.random.default_rng(0)
SPEC = BoardSpec()


def random_rotation():
    q = rng.normal(size=4)
    return qvec_to_rotmat(q / np.linalg.norm(q))


def look_at(center, target):
    """World->camera rotation for a camera at `center` looking at `target` (OpenCV axes)."""
    z = target - center
    z /= np.linalg.norm(z)
    x = np.cross(z, [0, 0, 1.0])
    if np.linalg.norm(x) < 1e-6:
        x = np.array([1.0, 0, 0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    R = np.stack([x, y, z])
    return R, -R @ center


def test_umeyama_recovers_similarity():
    src = rng.normal(size=(30, 3))
    R, s, t = random_rotation(), 3.7, np.array([1.0, -2.0, 5.0])
    dst = s * (R @ src.T).T + t
    s2, R2, t2 = umeyama(src, dst)
    assert abs(s2 - s) < 1e-9 and np.allclose(R2, R) and np.allclose(t2, t)


def test_board_detection_on_warped_print(tmp_path):
    img = SPEC.to_cv().generateImage((1400, 1000), marginSize=60, borderBits=1)
    h, w = img.shape
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst = np.float32([[80, 40], [w - 30, 110], [w - 120, h - 20], [20, h - 90]])
    warped = cv2.warpPerspective(img, cv2.getPerspectiveTransform(src, dst), (w, h),
                                 borderValue=255)
    ids, pts = detect_corners(warped, SPEC)
    assert len(ids) >= 20  # 6 x 4 = 24 inner corners


def _synthetic_scene(unknown_scale=0.0123, noise_px=0.3):
    """Board corners in mm; cameras orbiting above; reconstruction frame = unknown similarity."""
    board = SPEC.corner_points_mm()
    centre = np.array([SPEC.width_mm / 2, SPEC.height_mm / 2, 0])
    K = np.array([[1500, 0, 1000], [0, 1500, 750], [0, 0, 1.0]])
    # reconstruction frame relation: X_rec = A @ X_board  (A is an arbitrary similarity)
    Rr, tr = random_rotation(), rng.normal(size=3) * 3
    A = similarity_matrix(unknown_scale, Rr, tr)
    views, obs = [], {}
    for k, ang in enumerate(np.linspace(0, 2 * np.pi, 24, endpoint=False)):
        c_board = centre + np.array([450 * np.cos(ang), 450 * np.sin(ang), 400])
        Rb, tb = look_at(c_board, centre)
        # express camera in reconstruction frame: X_cam = Rb X_b + tb, X_b = A^-1 X_rec
        Ainv = np.linalg.inv(A)
        Rrec = Rb @ Ainv[:3, :3] * unknown_scale   # remove scale from rotation
        trec = Rb @ Ainv[:3, 3] + tb
        # camera translation must be in reconstruction units
        v = View(f"img_{k}.jpg", K, Rrec, trec * unknown_scale)
        views.append(v)
        for cid, X in enumerate(board):
            Xc = Rb @ X + tb
            uv = (K @ Xc)[:2] / Xc[2] + rng.normal(scale=noise_px, size=2)
            if 0 < uv[0] < 2000 and 0 < uv[1] < 1500:
                obs.setdefault(cid, []).append((k, uv))
    return views, obs, A


def test_solve_scale_recovers_mm_and_floor():
    views, obs, A = _synthetic_scene()
    res = solve_scale(views, obs, SPEC)
    assert res.rms_mm < 0.5
    assert abs(res.scale_mm_per_unit - 1 / 0.0123) / (1 / 0.0123) < 0.002
    # a point 50 mm above the board centre must map back to z = +50 mm
    p_board = np.array([SPEC.width_mm / 2, SPEC.height_mm / 2, 50.0, 1])
    p_rec = A @ p_board
    p_back = res.matrix @ p_rec
    assert abs(abs(p_back[2]) - 50) < 0.5 and p_back[2] > 0


def test_isolate_and_measure_box(tmp_path):
    # product: 120 x 80 x 95 mm box standing on the board; plus table plane and wall clutter
    box = trimesh.creation.box(extents=(120, 80, 95))
    box.apply_translation([SPEC.width_mm / 2, SPEC.height_mm / 2, 47.5])
    box = box.subdivide_to_size(max_edge=2.0, max_iter=12)  # real MVS meshes have ~mm faces
    table = trimesh.creation.box(extents=(600, 500, 1))
    table.apply_translation([SPEC.width_mm / 2, SPEC.height_mm / 2, -0.5])
    wall = trimesh.creation.box(extents=(400, 5, 300))
    wall.apply_translation([SPEC.width_mm / 2, SPEC.height_mm + 150, 150])
    scene = trimesh.util.concatenate([box, table.subdivide(), wall])
    scene.unmerge_vertices()  # mimic textured OBJ: every face has its own vertices (UV seams)
    obj = isolate_object(scene, (0, SPEC.width_mm), (0, SPEC.height_mm))
    d = measure(obj, len(scene.faces))
    assert abs(d.length_mm - 120) < 1.0
    assert abs(d.width_mm - 80) < 1.0
    assert abs(d.height_mm - 95) < 1.0
    glb = to_ar_glb(obj, tmp_path / "m.glb")
    loaded = trimesh.load(glb, force="mesh")
    ext = sorted(loaded.extents)
    assert np.allclose(ext, sorted([0.120, 0.080, 0.092]), atol=0.004)
    assert abs(loaded.bounds[1][1] - 0.095) < 0.002  # y-up, bottom on floor
