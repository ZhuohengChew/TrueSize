"""Capture copilot: the code checks, the GPT contract, and the photo upload that runs it. No network."""
import io
import json

import pytest
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from app.agents import base, capture_copilot as cc
from test_seller_flow import new_listing, token  # noqa: F401  (token is a fixture)


def product_photo(w=1200, h=900) -> Image.Image:
    """A sharp, well lit stand-in: a dark box with stripes on a light floor."""
    im = Image.new("RGB", (w, h), (235, 232, 228))
    d = ImageDraw.Draw(im)
    d.rectangle((300, 250, 900, 700), fill=(60, 70, 90))
    for x in range(320, 880, 40):
        d.line((x, 270, x, 680), fill=(200, 120, 40), width=6)
    return im


def jpg(im: Image.Image) -> bytes:
    b = io.BytesIO()
    im.save(b, "JPEG", quality=92)
    return b.getvalue()


def test_good_level_photo_is_accepted():
    c = cc.check("front", product_photo(), tilt_deg=3)
    assert c.accept and c.issues == [] and c.instruction is None and c.source == "mock"


def test_photo_from_above_is_rejected_with_a_height_instruction():
    c = cc.check("left", product_photo(), tilt_deg=32)
    assert not c.accept and "32° above" in c.issues[0]
    assert "Lower the phone" in c.instruction and "wrong height" in c.instruction


def test_photo_from_below_says_raise():
    c = cc.check("back", product_photo(), tilt_deg=-20)
    assert not c.accept and "Raise the phone" in c.instruction


def test_top_photo_must_point_down_but_side_tilt_rule_does_not_apply():
    assert cc.check("top", product_photo(), tilt_deg=80).accept
    c = cc.check("top", product_photo(), tilt_deg=30)
    assert not c.accept and "straight down" in c.instruction


def test_laptop_upload_without_tilt_only_gets_image_checks():
    assert cc.check("front", product_photo(), tilt_deg=None).accept


def test_blurred_photo_is_rejected():
    c = cc.check("front", product_photo().filter(ImageFilter.GaussianBlur(4)), tilt_deg=0)
    assert not c.accept and "blurry" in c.issues


def test_dark_photo_is_rejected():
    c = cc.check("front", ImageEnhance.Brightness(product_photo()).enhance(0.25), tilt_deg=0)
    assert not c.accept and "too dark" in c.issues and "light" in c.instruction


def test_several_problems_listed_first_one_explained():
    dark_blur = ImageEnhance.Brightness(product_photo().filter(ImageFilter.GaussianBlur(4))).enhance(0.25)
    c = cc.check("right", dark_blur, tilt_deg=40)
    assert c.issues[0].startswith("taken from") and {"blurry", "too dark"} <= set(c.issues)
    assert "Lower the phone" in c.instruction


# --------------------------------------------------------------------------------------- live mode

@pytest.fixture
def live(monkeypatch):
    monkeypatch.setattr(base, "live", lambda: True)


def fake_gpt(monkeypatch, **args):
    def call(system, content, tools):
        assert tools[0]["name"] == "report_check"
        assert "Expected view" in content[0]["text"]
        return base.ToolCall("report_check", args, tokens=123)
    monkeypatch.setattr(base, "call_tool", call)


def test_gpt_adds_what_code_cannot_see(live, monkeypatch):
    fake_gpt(monkeypatch, accept=False, issues=["top cut off"], instruction="Step back so the whole chair fits.")
    c = cc.check("front", product_photo(), tilt_deg=0)
    assert not c.accept and c.issues == ["top cut off"] and c.source == "gpt" and c.tokens == 123


def test_gpt_cannot_accept_what_code_rejected(live, monkeypatch):
    fake_gpt(monkeypatch, accept=True, issues=[])
    c = cc.check("front", product_photo(), tilt_deg=35)
    assert not c.accept and "Lower the phone" in c.instruction and c.source == "gpt"


def test_gpt_reject_without_instruction_gets_one(live, monkeypatch):
    fake_gpt(monkeypatch, accept=False, issues=[])
    c = cc.check("front", product_photo(), tilt_deg=0)
    assert not c.accept and c.issues and c.instruction


def test_gpt_failure_falls_back_to_code(live, monkeypatch):
    def boom(*a):
        raise base.AgentError("no credit")
    monkeypatch.setattr(base, "call_tool", boom)
    c = cc.check("front", product_photo(), tilt_deg=0)
    assert c.accept and c.source == "rules" and c.note == "no credit"


# ------------------------------------------------------------------------------------- upload route

def upload(client, pid, view, im, tilt=None):
    data = {"view": view} if tilt is None else {"view": view, "tilt_deg": str(tilt)}
    return client.post(f"/api/seller/products/{pid}/photos", data=data, files={"file": ("p.jpg", jpg(im), "image/jpeg")})


def test_upload_stores_and_returns_the_check(client):
    pid = new_listing(client)["id"]
    r = upload(client, pid, "front", product_photo(), tilt=30)
    assert r.status_code == 200
    front = next(x for x in r.json()["photos"] if x["view"] == "front")
    assert front["check"]["accept"] is False and front["check"]["tilt_deg"] == 30
    assert "Lower the phone" in front["check"]["instruction"]
    # a level retake replaces it
    r = upload(client, pid, "front", product_photo(), tilt=2)
    assert next(x for x in r.json()["photos"] if x["view"] == "front")["check"]["accept"] is True
    events = client.get(f"/api/seller/products/{pid}/timeline").json()["items"]
    mine = [e for e in events if e["agent"] == "capture_copilot"]
    assert [e["decision"] for e in mine] == ["Front photo: retake suggested (taken from about 30° above)",
                                             "Front photo accepted"]


def test_a_rejected_photo_does_not_block_generating(client):
    """The copilot advises; the seller decides. A rejected photo still counts as added."""
    pid = new_listing(client)["id"]
    for v in ("front", "left", "back", "right"):
        upload(client, pid, v, product_photo(), tilt=40)
    assert client.get(f"/api/seller/products/{pid}").json()["can_generate"] is True


def test_tilt_out_of_range_is_refused(client):
    pid = new_listing(client)["id"]
    assert upload(client, pid, "front", product_photo(), tilt=120).status_code == 422


def test_check_is_stored_as_json(client):
    from sqlmodel import Session, select
    from app.db import engine
    from app.models import Photo
    pid = new_listing(client)["id"]
    upload(client, pid, "left", product_photo(), tilt=0)
    with Session(engine()) as s:
        row = s.exec(select(Photo).where(Photo.product_id == pid)).one()
    assert json.loads(row.check_result)["measured"]["view"] == "left"


# ------------------------------------------------------------------------------- distance (framing)

def shot(view="front", box=(0.3, 0.25, 0.7, 0.75), height=None, tilt=0.0):
    """A clean measurement with the product's box given, as framing.find would return it."""
    x0, y0, x1, y1 = box
    frame = {"box": list(box), "height": height if height is not None else y1 - y0, "area": 0.2}
    return cc.Shot(view, 1440, 1920, tilt, 2.0, 140.0, 220, 0.01, frame)


def test_well_framed_photo_passes():
    assert cc.by_rule(shot()).accept


def test_product_touching_the_edge_is_cut_off():
    c = cc.by_rule(shot(box=(0.0, 0.2, 0.6, 1.0)))
    assert not c.accept and c.issues == ["runs off the bottom and left edge"]
    assert "touching the product away" in c.instruction and "step back" in c.instruction


def test_product_filling_the_frame_is_too_close():
    c = cc.by_rule(shot(box=(0.03, 0.3, 0.97, 0.7)))
    assert not c.accept and c.issues == ["too close"] and "bend" in c.instruction


def test_off_centre_top_photo_is_a_retake_but_a_side_photo_is_not():
    off = (0.55, 0.3, 0.95, 0.7)  # centre 0.25 right of the middle
    c = cc.by_rule(shot("top", box=off, tilt=88))
    assert not c.accept and c.issues == ["product off centre"] and "straight above the middle" in c.instruction
    assert "straight below" in cc.by_rule(shot("bottom", box=off, tilt=-88)).instruction
    assert cc.by_rule(shot("top", box=(0.35, 0.3, 0.75, 0.7), tilt=88)).accept  # 0.05 off: fine
    assert cc.by_rule(shot("front", box=off)).accept  # side photos: where it sits does not matter


def test_tiny_product_is_too_far():
    c = cc.by_rule(shot(box=(0.45, 0.45, 0.6, 0.55)))
    assert not c.accept and "too small" in c.issues[0] and "2× zoom" in c.instruction


def test_different_distance_from_the_front_is_a_tip_not_a_retake():
    front = {"box": [0.3, 0.3, 0.7, 0.6], "height": 0.30, "area": 0.1}
    same = cc.by_rule(shot("left", height=0.40), {"front": front})  # 33%: no note
    assert same.accept and same.tip is None
    near = cc.by_rule(shot("left", height=0.48), {"front": front})
    assert near.accept and near.issues == [] and near.instruction is None
    assert "closer than for the front photo" in near.tip and "60% bigger" in near.tip
    far = cc.by_rule(shot("right", height=0.18), {"front": front})
    assert far.accept and "further away than for the front photo" in far.tip and "40% smaller" in far.tip


def test_without_a_front_the_first_other_side_is_the_reference():
    left = {"box": [0.3, 0.3, 0.7, 0.6], "height": 0.30, "area": 0.1}
    assert "the left photo" in cc.by_rule(shot("back", height=0.5), {"left": left}).tip


def test_top_photo_is_not_compared_for_distance():
    front = {"box": [0.3, 0.3, 0.7, 0.6], "height": 0.20, "area": 0.1}
    c = cc.by_rule(shot("top", height=0.5, tilt=80), {"front": front})
    assert c.accept and c.tip is None


def test_rejected_photo_gets_no_tip():
    front = {"box": [0.3, 0.3, 0.7, 0.6], "height": 0.20, "area": 0.1}
    c = cc.by_rule(shot("left", box=(0.3, 0.1, 0.7, 0.7), tilt=30), {"front": front})
    assert not c.accept and c.tip is None


def test_gpt_keeps_the_code_tip(live, monkeypatch):
    fake_gpt(monkeypatch, accept=True, issues=[])
    monkeypatch.setattr(cc.framing, "find", lambda im: {"box": [0.2, 0.1, 0.8, 0.9], "height": 0.6, "area": 0.3})
    front = {"box": [0.3, 0.3, 0.7, 0.6], "height": 0.3, "area": 0.1}
    c = cc.check("left", product_photo(), tilt_deg=0, frames={"front": front})
    assert c.accept and c.source == "gpt" and "closer" in c.tip


def test_tilt_is_still_explained_first():
    c = cc.by_rule(shot(box=(0.0, 0.2, 0.6, 0.8), tilt=35))
    assert c.issues[0].startswith("taken from") and "runs off the left edge" in c.issues and "Lower the phone" in c.instruction


def test_no_product_found_skips_the_distance_checks():
    s = shot()
    s.frame = None
    assert cc.by_rule(s, {"front": {"box": [0, 0, 1, 1], "height": 0.9, "area": 0.5}}).accept


def test_upload_compares_with_the_stored_front_box(client, monkeypatch):
    boxes = iter([{"box": [0.3, 0.3, 0.7, 0.6], "height": 0.3, "area": 0.1},
                  {"box": [0.2, 0.2, 0.8, 0.8], "height": 0.6, "area": 0.3}])
    monkeypatch.setattr(cc.framing, "find", lambda im: next(boxes))
    pid = new_listing(client)["id"]
    r = upload(client, pid, "front", product_photo(), tilt=0)
    front = next(x for x in r.json()["photos"] if x["view"] == "front")["check"]
    assert front["box"] == [0.3, 0.3, 0.7, 0.6] and front["aspect"] == round(1200 / 900, 4)
    r = upload(client, pid, "left", product_photo(), tilt=0)
    left = next(x for x in r.json()["photos"] if x["view"] == "left")["check"]
    assert left["accept"] is True and left["issues"] == [] and "100% bigger" in left["tip"]


def test_real_model_finds_the_box(monkeypatch):
    """Runs the real cut-out model when it is on this machine; skipped otherwise (no network in tests)."""
    from app import config, framing
    if not framing.model_file().exists():
        pytest.skip("cut-out model not downloaded")
    monkeypatch.setattr(config, "FRAMING", "on")
    f = framing.find(product_photo())
    assert f is not None
    x0, y0, x1, y1 = f["box"]  # the dark box is drawn at 300-900 x 250-700 of 1200 x 900
    assert abs(x0 - 0.25) < 0.06 and abs(x1 - 0.75) < 0.06 and abs(y0 - 0.28) < 0.06 and abs(y1 - 0.78) < 0.06


def test_clutter_beside_the_product_is_dropped():
    """A cloth touching the mouse by a thin strip, running off the right edge: only the mouse is kept."""
    import numpy as np
    from app import framing
    m = np.zeros((320, 320), bool)
    m[140:200, 100:220] = True  # the product, in the middle
    m[100:180, 236:320] = True  # clutter, off the right edge
    m[160:164, 220:236] = True  # a thin bridge between them
    keep = framing.main_part(m)
    cols = np.where(keep.any(0))[0]
    assert cols[0] == 100 and cols[-1] < 236 and keep[140:200, 100:220].all()


def test_one_solid_product_is_kept_whole():
    import numpy as np
    from app import framing
    m = np.zeros((320, 320), bool)
    m[60:300, 80:240] = True
    assert (framing.main_part(m) == m).all()
