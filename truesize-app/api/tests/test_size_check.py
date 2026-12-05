"""Size check: a card or A4 sheet on the floor measures the product's width. No GPU, no network."""
import io
import json

import numpy as np
import pytest
from PIL import Image
from sqlmodel import Session, select

from app import config, size_check, storage
from app.db import engine
from app.models import Photo, Product

from test_seller_flow import TOKEN, add_photos, new_listing, token  # noqa: F401 (token: worker auth fixture)

# a pretend camera looking down at the floor at an angle: floor mm (y towards the camera) -> photo px. Near things come out bigger.
CAMERA = np.array([[1.6, 0.3, 1000.0], [0.0, 1.2, 800.0], [0.0, -0.0009, 1.0]])
W, H = 2000, 1500


def to_photo(pt):
    x, y, w = CAMERA @ np.array([pt[0], pt[1], 1.0])
    return (x / w, y / w)


def card_at(x0, y0, ref="card"):
    """A card lying with its long side along the product's front, its far left corner at floor (x0, y0)."""
    L, S = size_check.REFS[ref]
    return [to_photo(p) for p in ((x0, y0), (x0 + L, y0), (x0 + L, y0 + S), (x0, y0 + S))]


def front_ends(left_mm, right_mm, y=0.0):
    return [to_photo((left_mm, y)), to_photo((right_mm, y))]


def scene_points(width_mm=812.8, ref="card"):
    """Normalised points as the phone sends them: product front from -300 mm, card in front of it."""
    corners = card_at(-60, 4, ref)
    ends = front_ends(-300, -300 + width_mm)
    return {"corners": [[x / W, y / H] for x, y in corners], "ends": [[x / W, y / H] for x, y in ends]}


def test_measures_a_width_through_perspective():
    corners, ends = card_at(-60, 4), front_ends(-300, 512.8)
    assert size_check.measure("card", corners, ends) == pytest.approx(812.8, abs=0.5)


def test_a_sheet_measures_the_same_width():
    assert size_check.measure("a4", card_at(-150, 4, "a4"), front_ends(-300, 512.8)) == pytest.approx(812.8, abs=0.5)


def test_corners_given_left_to_right_mirrored_measure_the_same():
    c = card_at(-60, 4)
    mirrored = [c[1], c[0], c[3], c[2]]
    assert size_check.measure("card", mirrored, front_ends(-300, 512.8)) == pytest.approx(812.8, abs=0.5)


def test_points_are_checked():
    good = scene_points()
    assert size_check.parse_points(json.dumps(good)).corners[0] == pytest.approx(tuple(good["corners"][0]))
    crossed = {**good, "corners": [good["corners"][i] for i in (0, 2, 1, 3)]}
    with pytest.raises(ValueError, match="crosses itself"):
        size_check.parse_points(json.dumps(crossed))
    tiny = {**good, "corners": [[0.5, 0.5], [0.505, 0.5], [0.505, 0.505], [0.5, 0.505]]}
    with pytest.raises(ValueError, match="too small"):
        size_check.parse_points(json.dumps(tiny))
    with pytest.raises(ValueError, match="on top of each other"):
        size_check.parse_points(json.dumps({**good, "ends": [[0.3, 0.6], [0.305, 0.6]]}))
    with pytest.raises(ValueError, match="outside the photo"):
        size_check.parse_points(json.dumps({**good, "ends": [[0.3, 0.6], [1.4, 0.6]]}))
    with pytest.raises(ValueError, match="could not be read"):
        size_check.parse_points("not json")


def test_blur_hides_the_card_and_leaves_the_rest():
    rng = np.random.default_rng(1)
    noise = rng.integers(0, 255, (H, W, 3), dtype=np.uint8)  # sharp detail everywhere, like printed digits
    im = Image.fromarray(noise)
    corners = card_at(-60, 4)
    out = np.asarray(size_check.blur(im, corners)).astype(float)
    cx, cy = np.mean(corners, axis=0).astype(int)
    inside = out[cy - 10:cy + 10, cx - 30:cx + 30]
    assert inside.std() < noise[cy - 10:cy + 10, cx - 30:cx + 30].std() * 0.35  # the digits are gone
    assert np.array_equal(out[:200, :200], noise[:200, :200])  # far from the card: untouched


def test_compare_uses_the_longer_floor_side():
    sofa = size_check.compare(805, 812.8, 635)
    assert sofa["side"] == "length" and sofa["match"] is True
    swapped = size_check.compare(805, 635, 812.8)  # typed the other way round: still the longer side
    assert swapped["side"] == "width" and swapped["match"] is True
    off = size_check.compare(742, 812.8, 635)
    assert off["match"] is False and off["diff"] == pytest.approx(-0.0871, abs=1e-3)
    # nearer the shorter side, but never compared with it: a wrong measurement is not a match
    short = size_check.compare(650, 812.8, 635)
    assert short["side"] == "length" and short["match"] is False
    assert size_check.compare(700, None, None) is None


def test_a_mismatch_takes_checked_away():
    assert size_check.shown_badge("verified", {"match": False}) == "corrected"
    assert size_check.shown_badge("verified", {"match": True}) == "verified"
    assert size_check.shown_badge("verified", None) == "verified"
    assert size_check.shown_badge("stated", {"match": False}) == "stated"


def photo_bytes():
    b = io.BytesIO()
    Image.fromarray(np.random.default_rng(2).integers(0, 255, (H, W, 3), dtype=np.uint8)).save(b, "JPEG")
    return b.getvalue()


def post_size(client, pid, points, ref="card"):
    return client.post(f"/api/seller/products/{pid}/size-check", data={"ref": ref, "points": json.dumps(points)},
                       files={"file": ("size.jpg", photo_bytes(), "image/jpeg")})


def test_seller_measures_the_width_and_the_card_is_blurred(client):
    pid = new_listing(client, length_mm=812.8, width_mm=635, height_mm=533.4)["id"]
    r = post_size(client, pid, scene_points())
    assert r.status_code == 200, r.text
    c = r.json()["size_check"]
    assert c["measured_mm"] == pytest.approx(812.8, abs=2) and c["match"] is True and c["side"] == "length"
    assert c["ref"] == "card" and c["url"] and c["thumb_url"]
    # not one of the 3D photos: the photos list, the missing list and the generator never see it
    d = r.json()
    assert "size" not in [p["view"] for p in d["photos"]]
    assert d["missing"] == ["Add the front, left, back, right photos"]
    # the stored photo is the blurred one
    with Session(engine()) as s:
        ph = s.exec(select(Photo).where(Photo.product_id == pid, Photo.view == "size")).one()
        stored = np.asarray(Image.open(storage.abs_path(ph.path))).astype(float)
    corners = card_at(-60, 4)
    cx, cy = np.mean(corners, axis=0).astype(int)
    assert stored[cy - 10:cy + 10, cx - 30:cx + 30].std() < 30
    # a retake replaces it; removing it uses the photo route
    assert post_size(client, pid, scene_points(), ref="card").status_code == 200
    with Session(engine()) as s:
        assert len(s.exec(select(Photo).where(Photo.product_id == pid, Photo.view == "size")).all()) == 1
    assert client.delete(f"/api/seller/products/{pid}/photos/size").json()["size_check"] is None


def test_the_worker_never_gets_the_size_photo(client):
    pid = new_listing(client)["id"]
    add_photos(client, pid)
    assert post_size(client, pid, scene_points(width_mm=400)).status_code == 200
    client.post(f"/api/seller/products/{pid}/generate")
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    assert sorted(p["view"] for p in job["photos"]) == ["back", "front", "left", "right"]


def test_bad_points_are_refused_and_nothing_is_saved(client):
    pid = new_listing(client)["id"]
    pts = scene_points()
    pts["corners"] = [pts["corners"][i] for i in (0, 2, 1, 3)]
    r = post_size(client, pid, pts)
    assert r.status_code == 422 and "crosses itself" in r.json()["detail"]
    assert client.get(f"/api/seller/products/{pid}").json()["size_check"] is None


def test_buyers_see_the_check_and_a_mismatch_is_not_checked(client, box_glb):
    from test_buyer_api import add_product
    pid = add_product(box_glb, stated=(812.8, 635, 533.4))
    with Session(engine()) as s:
        p = s.get(Product, pid); p.badge = "verified"; s.add(p); s.commit()
    assert client.get(f"/api/products/{pid}").json()["badge"] == "verified"
    assert post_size(client, pid, scene_points(width_mm=742)).status_code == 200  # 742 measured vs 812.8 typed
    d = client.get(f"/api/products/{pid}").json()
    assert d["badge"] == "corrected" and d["badge_info"]["label"] == "Size corrected"
    assert d["size_check"]["match"] is False and "url" not in d["size_check"]
    card = next(x for x in client.get("/api/products").json()["items"] if x["id"] == pid)
    assert card["badge"] == "corrected"
    # the seller types the measured size: the model is rebuilt to it, and the check agrees again
    client.patch(f"/api/seller/products/{pid}", json={"length_mm": 742})
    assert client.get(f"/api/products/{pid}").json()["size_check"]["match"] is True


def test_tolerance_is_a_setting(monkeypatch):
    monkeypatch.setattr(config, "SIZE_CHECK_TOLERANCE", 0.10)
    assert size_check.compare(742, 812.8, 635)["match"] is True
