"""Route A edit operations, the backend scorer and the acceptance check (docs/04, phase 3b). CPU only."""
import json
from pathlib import Path

import numpy as np
import pytest
import trimesh
from PIL import Image

from app.geometry import acceptance, edit_ops as E, scoring, true_size as T

SEED = Path(__file__).resolve().parent.parent / "seed" / "mouseA"


def textured(m: trimesh.Trimesh, colour=(150, 120, 90), size=128) -> trimesh.Trimesh:
    """Give a mesh UVs (planar, from x and y) and a plain texture with a darker band, so colour edits show."""
    v = m.vertices
    uv = (v[:, [0, 1]] - v[:, [0, 1]].min(0)) / np.ptp(v[:, [0, 1]], 0)
    uv = uv * 0.98 + 0.01
    a = np.zeros((size, size, 3), np.uint8)
    a[:] = colour
    a[: size // 3] = (60, 50, 40)
    mat = trimesh.visual.material.PBRMaterial(baseColorTexture=Image.fromarray(a))
    return trimesh.Trimesh(v, m.faces, visual=trimesh.visual.TextureVisuals(uv=uv, material=mat), process=False)


def fine_box(extents=(2.0, 1.0, 1.0), subdiv=3) -> trimesh.Trimesh:
    b = trimesh.creation.box(extents=extents)
    for _ in range(subdiv):
        b = b.subdivide()
    return b


def cutouts_from(m: trimesh.Trimesh, stated=None) -> dict:
    """Perfect 'photos': the model's own outlines and colours from the four sides."""
    p = scoring.sample(m, 600_000)
    pts = p.xyz - (p.xyz.max(0) + p.xyz.min(0)) / 2
    if stated:
        pts = scoring.fit_to_size(pts, stated)
    out = {}
    for view in scoring.SIDE_VIEWS:
        az, el = scoring.VIEWS[view]
        img, hit, _ = scoring.colour_image(pts, p.rgb, az, el, 256)
        mask = scoring.close(hit)
        out[view] = np.dstack([img, mask.astype(np.uint8) * 255])
    return out


# ------------------------------------------------------------------------------------------------ frame

def test_raw_to_final_matches_the_file_true_size_writes(tmp_path, box_glb):
    src = box_glb(2.0, 0.5, 1.0)
    rep = T.true_size(src, tmp_path / "final.glb", stated_mm=(120, 60, 30), rotate_steps=1)
    raw = scoring.load_mesh(src)
    out = trimesh.transform_points(raw.vertices, T.raw_to_final(raw, (120, 60, 30), rotate_steps=1))
    final = scoring.load_mesh(tmp_path / "final.glb")
    assert np.allclose(out.min(0), final.bounds[0], atol=1e-6) and np.allclose(out.max(0), final.bounds[1], atol=1e-6)
    assert rep.final_mm == pytest.approx([120, 60, 30], abs=0.01)


def test_frame_turns_millimetres_into_raw_units():
    raw = trimesh.creation.box(extents=(2.0, 0.5, 1.0))
    f = E.Frame(T.raw_to_final(raw, (100, 50, 25)))
    assert f.mm_to_raw(10, [1, 0, 0]) == pytest.approx(10 / 50)  # 2 raw units = 100 mm along x
    assert f.mm_to_raw(10, [0, 1, 0]) == pytest.approx(10 / 50)  # 0.5 raw = 25 mm along y
    p = f.point([0, 0.025, 0])  # top centre of the final model
    assert p == pytest.approx([0, 0.25, 0])


# ------------------------------------------------------------------------------------------------ regions and ops

def test_region_follows_the_surface_and_does_not_jump_to_a_nearby_part():
    a = fine_box((1, 1, 1))
    b = fine_box((1, 1, 1)); b.apply_translation([0, 1.05, 0])  # a separate block 0.05 above
    m = trimesh.util.concatenate([a, b])
    r = E.region_at(m, [0, 0.5, 0], radius=0.3)
    assert r.vertices.any()
    assert (m.vertices[r.vertices][:, 1] <= 0.5 + 1e-9).all()  # nothing from the upper block


def test_move_region_moves_only_the_region():
    m = fine_box()
    r = E.region_at(m, [0, 0.5, 0], radius=0.3)
    e = E.move_region(m, r, [0, 0.1, 0])
    moved = np.linalg.norm(e.mesh.vertices - m.vertices, axis=1) > 1e-12
    assert moved.any() and not moved[~r.vertices].any()
    assert e.mesh.vertices[:, 1].max() == pytest.approx(0.6)
    assert m.vertices[:, 1].max() == pytest.approx(0.5)  # the input is not changed


def test_flatten_presses_a_bumpy_base_flat():
    m = fine_box()
    rng = np.random.default_rng(1)
    low = m.vertices[:, 1] < -0.49
    m.vertices[low, 1] += rng.uniform(-0.03, 0.03, low.sum())
    e = E.flatten(m, E.bottom_region(m, 0.08), plane="bottom")
    ys = e.mesh.vertices[low, 1]
    assert np.ptp(ys) < 1e-9


def test_scale_region_grows_a_part_along_an_axis():
    m = fine_box()
    r = E.region_at(m, [1.0, 0, 0], radius=0.7)
    e = E.scale_region(m, r, "x", 0.1)
    assert e.mesh.vertices[:, 0].max() > m.vertices[:, 0].max()


def test_delete_region_removes_a_tapped_fragment_whole():
    m = trimesh.util.concatenate([fine_box(), trimesh.creation.icosphere(1, 0.05).apply_translation([0, 0.7, 0])])
    r = E.region_at(m, [0, 0.75, 0], radius=0.01)
    e = E.delete_region(m, r)
    assert len(E.components(e.mesh)) == 1
    assert e.mesh.vertices[:, 1].max() == pytest.approx(0.5)
    assert len(e.kept) == len(e.mesh.vertices)


def test_remove_floaters_keeps_the_main_piece():
    m = trimesh.util.concatenate([fine_box(), trimesh.creation.icosphere(1, 0.02).apply_translation([0, 0.8, 0])])
    e = E.remove_floaters(m)
    assert len(E.components(e.mesh)) == 1 and "1 loose piece" in e.note


def test_fill_holes_closes_a_hole_facing_outwards():
    m = fine_box(subdiv=1)
    top = np.flatnonzero(m.triangles_center[:, 1] > 0.49)[:2]
    keep = np.ones(len(m.faces), bool); keep[top] = False
    m.update_faces(keep); m.remove_unreferenced_vertices()
    assert not m.is_watertight
    e = E.fill_holes(m)
    assert e.mesh.is_watertight and e.mesh.is_winding_consistent and e.mesh.volume > 0


def test_add_primitive_stands_out_of_the_surface():
    m = textured(fine_box())
    r = E.region_at(m, [0, 0.5, 0], radius=0.2)
    e = E.add_primitive(m, r, "cylinder", 0.2, depth=0.1)
    assert e.mesh.vertices[:, 1].max() == pytest.approx(0.5 + 0.085, abs=1e-6)
    assert len(e.mesh.visual.uv) == len(e.mesh.vertices)


def test_tint_region_changes_only_texture_inside_the_region():
    m = textured(fine_box())
    r = E.region_at(m, [0.9, 0.0, 0.5], radius=0.2)
    e = E.tint_region(m, r, factor=1.4)
    a, b = np.asarray(E.texture_of(m)).astype(int), np.asarray(E.texture_of(e.mesh)).astype(int)
    changed = np.abs(a - b).max(2) > 0
    assert changed.any() and not changed[~e.texels].any()


# ------------------------------------------------------------------------------------------------ scoring

def test_backend_scorer_agrees_with_the_worker_on_mouse_a():
    sc = scoring.score_file(SEED / "raw.glb", SEED / "cutouts")
    worker = json.loads((SEED / "metrics.json").read_text())["iou_before_size_fit"]
    for view, x in worker.items():
        assert sc.iou[view] == pytest.approx(x, abs=0.02), view
    assert all(c is not None and 0 <= c < 0.2 for c in sc.colour.values())


def test_close_fills_a_one_pixel_gap():
    m = np.zeros((20, 20), bool)
    m[5:15, 5:9] = True
    m[5:15, 10:14] = True  # a one-pixel gap at column 9
    assert scoring.close(m)[8, 9]


# ------------------------------------------------------------------------------------------------ acceptance

def test_deleting_a_fragment_passes_the_check():
    main = textured(fine_box())
    frag = textured(trimesh.creation.icosphere(1, 0.04).apply_translation([0.9, 0.2, 0.51]))
    m = trimesh.util.concatenate([main, frag])
    cut = cutouts_from(main)  # the photos show the product without the fragment
    r = E.region_at(m, [0.9, 0.2, 0.55], radius=0.01)
    v = acceptance.check(m, E.delete_region(m, r), cut)
    assert v.ok, v.reasons


def test_an_edit_that_breaks_the_outline_is_rejected_with_a_reason():
    m = textured(fine_box())
    cut = cutouts_from(m)
    r = E.region_at(m, [1.0, 0, 0], radius=0.45)
    v = acceptance.check(m, E.move_region(m, r, [0, 0, 0.4]), cut)
    assert not v.ok
    assert any("worse" in x or "outside" in x for x in v.reasons)


def test_an_edit_that_changes_the_stated_size_is_rejected():
    m = textured(fine_box())
    cut = cutouts_from(m, stated=(200, 100, 100))
    r = E.region_at(m, [0, 0.5, 0], radius=0.3)
    v = acceptance.check(m, E.move_region(m, r, [0, 0.2, 0]), cut, stated_mm=(200, 100, 100))
    # the refit to the stated size squashes the raised top back down, so the outline no longer matches
    assert not v.ok and v.measured["final_mm"] == pytest.approx([200, 100, 100], abs=0.01)


def test_a_colour_fix_toward_the_photos_passes_and_away_from_them_fails():
    m = textured(fine_box(), colour=(150, 120, 90))
    r = E.region_at(m, [0, -0.2, 0.5], radius=0.3)  # on the light part of the front
    cut = cutouts_from(E.tint_region(m, r, factor=1.3).mesh)  # in the photos this patch is lighter
    good = acceptance.check(m, E.tint_region(m, r, factor=1.3), cut)
    bad = acceptance.check(m, E.tint_region(m, r, factor=0.6), cut)
    assert good.ok, good.reasons
    assert not bad.ok and any("no better" in x for x in bad.reasons)
