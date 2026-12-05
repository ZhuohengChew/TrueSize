import numpy as np
import pytest
import trimesh

from app.geometry.true_size import badge_for, measure_mm, true_size


def bounds(path):
    return trimesh.load(path, force="mesh").bounds


def test_exact_proportions_pass_and_scale(box_glb, tmp_path):
    src = box_glb(0.75, 0.42, 1.30)  # same proportions as 130 x 75 x 42, length along z
    rep = true_size(src, tmp_path / "out.glb", (130, 75, 42))
    assert rep.within_tolerance is True
    assert abs(rep.wl_error) < 1e-6 and abs(rep.hl_error) < 1e-6
    assert rep.final_mm == [130.0, 75.0, 42.0]


def test_output_is_metres_on_the_floor_and_centred(box_glb, tmp_path):
    rep = true_size(box_glb(2, 1, 4), tmp_path / "out.glb", (400, 200, 100))
    b = bounds(tmp_path / "out.glb")
    assert np.allclose(b[0], [-0.1, 0.0, -0.2], atol=1e-6)
    assert np.allclose(b[1], [0.1, 0.1, 0.2], atol=1e-6)
    assert rep.final_mm == [400.0, 200.0, 100.0]


def test_length_follows_the_longer_horizontal_axis(box_glb, tmp_path):
    true_size(box_glb(4, 1, 2), tmp_path / "out.glb", (400, 200, 100))  # length along x this time
    ext = np.ptp(bounds(tmp_path / "out.glb"), axis=0)
    assert np.allclose(ext, [0.4, 0.1, 0.2], atol=1e-6)


def test_seller_may_give_width_before_length(box_glb, tmp_path):
    rep = true_size(box_glb(2, 1, 4), tmp_path / "out.glb", (200, 400, 100))
    assert rep.stated_mm == [400.0, 200.0, 100.0]
    assert rep.within_tolerance is True


def test_wrong_height_is_reported_and_corrected(box_glb, tmp_path):
    src = box_glb(0.75, 0.42 * 1.2, 1.30)  # 20% too tall, like the Mouse B result
    rep = true_size(src, tmp_path / "out.glb", (130, 75, 42))
    assert rep.within_tolerance is False
    assert rep.hl_error == pytest.approx(0.20, abs=1e-6)
    assert rep.wl_error == pytest.approx(0.0, abs=1e-6)
    assert rep.final_mm == [130.0, 75.0, 42.0]  # fitted to the stated size anyway


def test_no_stated_size_keeps_proportions(box_glb, tmp_path):
    rep = true_size(box_glb(1, 0.5, 2), tmp_path / "out.glb", None)
    assert rep.within_tolerance is None and rep.wl_error is None
    assert rep.final_mm == [100.0, 50.0, 25.0]


def test_bad_stated_size_is_rejected(box_glb, tmp_path):
    with pytest.raises(ValueError):
        true_size(box_glb(1, 1, 2), tmp_path / "out.glb", (100, 0, 50))


def test_measure_reads_the_file(box_glb):
    assert measure_mm(box_glb(0.2, 0.1, 0.3)) == [300.0, 200.0, 100.0]


def test_badge_rule(box_glb, tmp_path):
    good = true_size(box_glb(0.75, 0.42, 1.30), tmp_path / "a.glb", (130, 75, 42))
    bad = true_size(box_glb(0.75, 0.60, 1.30), tmp_path / "b.glb", (130, 75, 42))
    none = true_size(box_glb(0.75, 0.42, 1.30), tmp_path / "c.glb", None)
    assert badge_for(good, mean_iou=0.90) == "verified"
    assert badge_for(good, mean_iou=0.70) == "corrected"  # shape does not match the photos
    assert badge_for(good, mean_iou=None) == "corrected"  # no photo score: never "verified"
    assert badge_for(bad, mean_iou=0.95) == "corrected"
    assert badge_for(none, mean_iou=0.95) == "stated"
