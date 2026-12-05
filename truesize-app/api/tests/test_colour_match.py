"""The texture is matched to the photos' colour when the model is built (generators paint warmer and darker)."""
import numpy as np
import trimesh
from PIL import Image

from app.geometry.true_size import GAIN_MAX, match_colour, true_size


def textured_box(colour=(190, 170, 140), unused=True):
    """A box whose texture has the product colour, plus a black strip of unused atlas space."""
    m = trimesh.creation.box(extents=(0.4, 0.2, 0.3))
    tex = Image.new("RGB", (64, 64), colour)
    if unused:
        tex.paste((0, 0, 0), (0, 48, 64, 64))
    uv = np.random.default_rng(1).uniform(0.05, 0.7, (len(m.vertices), 2))
    m.visual = trimesh.visual.TextureVisuals(uv=uv, material=trimesh.visual.material.PBRMaterial(baseColorTexture=tex))
    return m


def pixels(m):
    return np.asarray(m.visual.material.baseColorTexture.convert("RGB")).astype(int)


def test_texture_is_matched_to_the_photo_colour_and_unused_space_stays_black():
    m = textured_box()
    gain = match_colour(m, (209, 196, 175))
    a = pixels(m)
    assert abs(a[10, 10] - np.array([209, 196, 175])).max() <= 1
    assert a[60, 10].max() == 0  # the unused black strip is not brightened
    assert gain == [1.1, 1.153, 1.25]


def test_a_wild_target_is_capped():
    m = textured_box((100, 100, 100))
    gain = match_colour(m, (255, 20, 100))
    assert max(gain) == GAIN_MAX and min(gain) == 0.7
    assert tuple(pixels(m)[10, 10]) == (140, 70, 100)


def test_no_photo_colour_leaves_the_texture_alone():
    m = textured_box()
    assert match_colour(m, None) is None and tuple(pixels(m)[10, 10]) == (190, 170, 140)


def test_true_size_reports_the_gain(tmp_path):
    src, dst = tmp_path / "raw.glb", tmp_path / "out.glb"
    textured_box().export(src)
    rep = true_size(src, dst, (400, 300, 200), photo_rgb=(209, 196, 175), max_texture=256)
    assert rep.colour_gain == [1.1, 1.153, 1.25]
    tex = trimesh.load(dst, force="mesh").visual.material.baseColorTexture.convert("RGB")
    assert abs(np.asarray(tex)[10, 10].astype(int) - np.array([209, 196, 175])).max() <= 3  # JPEG rounding
