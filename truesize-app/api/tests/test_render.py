"""The seller and GPT picture renderer (scoring.render_mesh): real triangles, a depth buffer, smooth texture."""
import numpy as np
import trimesh
from PIL import Image

from app import versions
from app.geometry import scoring

BG = 235


def textured_box(colour=(40, 90, 160)):
    """A 2 x 1 x 1 box with a plain texture, the size and layout of a generated model's."""
    m = trimesh.creation.box(extents=(2.0, 1.0, 1.0))
    m.unmerge_vertices()  # hard edges: each face keeps its own normal
    m = m.subdivide().subdivide()
    tex = Image.new("RGB", (64, 64), colour)
    uv = np.c_[(m.vertices[:, 0] + 1) / 2, (m.vertices[:, 1] + 0.5)] * 0.9 + 0.05
    m.visual = trimesh.visual.TextureVisuals(uv=uv, material=trimesh.visual.material.PBRMaterial(baseColorTexture=tex))
    return m


def test_box_fills_its_outline_with_no_specks():
    m = textured_box()
    uv, tex, vc = scoring.mesh_colours(m)
    img = scoring.render_mesh(m.vertices, m.faces, 0, 0, 256, uv, tex, vc).astype(int)
    assert img.shape == (256, 256, 3)
    inside = img[100:156, 40:216]  # well inside the 2:1 front face (it fills 85% of the width)
    assert (np.abs(inside - inside.mean((0, 1))).max()) < 3, "the face should be one even colour"
    assert (inside.sum(2) < BG * 3 - 30).all(), "no background pixel shows through"
    assert (img[:, :10] == BG).all() and (img[:20] == BG).all(), "the frame around the model is background"


def test_shading_keeps_the_texture_mean_colour():
    """A dark product must not come out silver (refine eval)."""
    m = textured_box((60, 60, 60))
    uv, tex, vc = scoring.mesh_colours(m)
    img = scoring.render_mesh(m.vertices, m.faces, 30, 20, 256, uv, tex, vc).astype(int)
    model = img[img.max(2) < 150]  # leave out the soft edge pixels, half background
    assert len(model) > 5000 and abs(model.mean() - 60) < 8
    assert img.max() <= BG, "no bright ring around the model"


def test_the_nearest_surface_wins():
    """A red box in front of a larger blue one: the red must cover the blue where they overlap."""
    near = textured_box((200, 30, 30))
    near.apply_scale(0.4)
    near.apply_translation([0, 0, 1.5])  # toward the front camera (+z)
    far = textured_box((30, 30, 200))
    both = trimesh.util.concatenate([far, near])
    uv, tex, vc = scoring.mesh_colours(both)
    # concatenate merges the textures into one atlas; fall back to vertex colours if it does not
    if tex is None:
        vc = np.r_[np.tile([30, 30, 200], (len(far.vertices), 1)), np.tile([200, 30, 30], (len(near.vertices), 1))]
    img = scoring.render_mesh(both.vertices, both.faces, 0, 0, 256, uv, tex, vc).astype(int)
    centre = img[118:138, 118:138].mean((0, 1))
    assert centre[0] > centre[2] + 80, f"the far box showed through: {centre}"


def test_render_views_and_tap_picture_draw_every_view():
    m = textured_box()
    out = versions.render_views(m, {"front": {"elevation_deg": 10, "azimuth_offset_deg": 5}}, stated=(600, 300, 400))
    assert set(out) == set(scoring.VIEWS)
    for im in out.values():
        a = np.asarray(im)
        assert a.shape == (512, 512, 3) and (a != BG).any()
    pic = np.asarray(versions.tap_picture(m, [0, 0.5, 0], [0, 1, 0], 100)).astype(int)
    red = (pic[..., 0] > 200) & (pic[..., 1] < 60)
    assert red.any(), "the tapped area is circled"
