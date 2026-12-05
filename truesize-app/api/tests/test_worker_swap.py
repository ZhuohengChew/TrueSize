"""The worker's top and bottom photo swap (worker/stage_texture.py): the photo is lined up by its outline, then by its
detail, so a raised part (a scroll wheel) lands on its crease in the mesh, not beside it. stage_texture.py downloads
models when imported, so only the alignment functions are loaded here. CPU only, no GPU or model needed."""
import ast
import pathlib

import numpy as np
import pytest
from PIL import Image, ImageDraw

SRC = pathlib.Path(__file__).resolve().parents[2] / "worker" / "stage_texture.py"
WANT = {"_box", "silhouette", "_place", "_iou", "_edges", "refine_alignment", "align_photo"}


@pytest.fixture()
def swap():
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    body = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name in WANT) or (
        isinstance(n, ast.Assign) and any(getattr(t, "id", "").startswith(("REFINE_", "SWAP")) for t in n.targets))]
    ns = {"np": np, "Image": Image}
    exec(compile(ast.Module(body=body, type_ignores=[]), str(SRC), "exec"), ns)
    return ns


BODY = (60, 40, 196, 216)  # the product's outline in a 256 x 256 view


def normal_map(groove_x: int) -> Image.Image:
    """The mesh seen from above as Hunyuan renders it: white background, the surface, and a slot (a crease) at x."""
    im = Image.new("RGB", (256, 256), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.ellipse(BODY, fill=(128, 128, 250))
    d.rectangle((groove_x - 6, 70, groove_x - 3, 150), fill=(40, 150, 220))
    d.rectangle((groove_x + 3, 70, groove_x + 6, 150), fill=(220, 150, 40))
    return im


def photo() -> Image.Image:
    """The seller's top photo cut out: the same outline, the wheel in the middle."""
    im = Image.new("RGBA", (400, 520), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, 399, 519), fill=(70, 70, 75, 255))
    d.rectangle((188, 90, 212, 330), fill=(200, 200, 205, 255))  # the wheel: bright between dark sides
    return im


def wheel_x(canvas: Image.Image) -> float:
    a = np.asarray(canvas).astype(int)
    bright = (a[..., 3] > 127) & (a[..., 0] > 150)
    return float(np.nonzero(bright)[1].mean())


def test_a_photo_that_already_lines_up_is_left_alone(swap):
    nm = normal_map(128)
    iou, canvas, info = swap["align_photo"](photo(), swap["silhouette"](nm), nm)
    assert iou > 0.95 and "detail_fit" not in info
    assert abs(wheel_x(canvas) - 128) < 2


def test_the_wheel_is_moved_onto_its_slot(swap):
    swap["REFINE_MAX_IOU_LOSS"] = 0.2  # this test moves the wheel further than real photos need
    nm = normal_map(116)  # the slot is 12 px left of where the outline puts the photo's wheel
    iou, canvas, info = swap["align_photo"](photo(), swap["silhouette"](nm), nm)
    assert "detail_fit" in info and info["detail_fit"]["gain"] >= 0.1
    assert abs(wheel_x(canvas) - 116) < 4  # was 12 px off


def test_detail_never_costs_much_of_the_outline(swap):
    nm = normal_map(116)
    target = swap["silhouette"](nm)
    iou, canvas, info = swap["align_photo"](photo(), target, nm)
    assert iou >= 0.95 - swap["REFINE_MAX_IOU_LOSS"] - 0.02  # outline fit alone is about 0.97


def test_no_normal_map_keeps_the_outline_fit(swap):
    nm = normal_map(116)
    iou, canvas, info = swap["align_photo"](photo(), swap["silhouette"](nm))
    assert info == {"turn": 0, "mirror": False} and abs(wheel_x(canvas) - 128) < 2
