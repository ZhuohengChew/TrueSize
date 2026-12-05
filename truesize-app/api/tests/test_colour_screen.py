"""The seller's colour screen: add a colour, its photos, its 3D job, its swatch check, and remove it."""
import io

from sqlmodel import Session, select

from app import config, storage, variants
from app.db import engine
from app.models import Job, ModelAsset, Photo, QAReport
from test_seller_flow import TOKEN, add_photos, new_listing, post_result, ready_listing, token  # noqa: F401
from test_variants import studio

SIDES = ("front", "left", "back", "right")


def add(client, pid, name="Grey", colour_hex=None):
    r = client.post(f"/api/seller/products/{pid}/colours", json={"name": name, "colour_hex": colour_hex})
    assert r.status_code == 200, r.text
    return r.json()["colour_id"]


def colour(client, pid, cid):
    return next(c for c in client.get(f"/api/seller/products/{pid}").json()["colours"] if c["id"] == cid)


def upload(client, pid, view, cid=None, rgb=(120, 130, 150)):
    b = io.BytesIO()
    studio(rgb).save(b, "JPEG", quality=95)
    data = {"view": view, **({"colour": str(cid)} if cid else {})}
    r = client.post(f"/api/seller/products/{pid}/photos", data=data, files={"file": (f"{view}.jpg", b.getvalue(), "image/jpeg")})
    assert r.status_code == 200, r.text
    return r.json()


def test_hex_codes_are_cleaned_and_compared():
    assert variants.clean_hex("#7A7A6E") == "#7a7a6e" and variants.clean_hex("7a7") == "#77aa77"
    assert variants.clean_hex("red") is None and variants.clean_hex("#12345") is None
    assert not variants.differs("#808080", "#7a7a7a")  # the same grey, a little darker in the photo
    assert variants.differs("#c0392b", "#808080")  # red chosen, grey in the photo
    assert not variants.differs(None, "#808080")


def test_seller_adds_a_colour_with_its_own_photos(client, box_glb):
    pid = ready_listing(client, box_glb)
    own = {p["view"]: p["url"] for p in client.get(f"/api/seller/products/{pid}").json()["photos"]}
    cid = add(client, pid, " Grey ", "7A7")
    c = colour(client, pid, cid)
    assert (c["name"], c["colour_hex"], c["status"], c["can_generate"]) == ("Grey", "#77aa77", "draft", False)
    assert c["missing"] == ["Add the front, left, back, right photos for Grey"]

    url = f"/api/seller/products/{pid}/colours"
    assert client.post(url, json={"name": "Grey"}).status_code == 409  # one name per colour
    assert client.post(url, json={"name": "  "}).status_code == 422
    assert client.post(url, json={"name": "Red", "colour_hex": "red"}).status_code == 422

    for v in SIDES:
        d = upload(client, pid, v, cid)
    assert {p["view"]: p["url"] for p in d["photos"]} == own  # the product's own photos are untouched
    c = colour(client, pid, cid)
    assert all(f"/variants/{cid}/" in p["url"] for p in c["photos"]) and c["can_generate"] is True

    client.delete(f"/api/seller/products/{pid}/photos/left?colour={cid}")
    c = colour(client, pid, cid)
    assert next(p for p in c["photos"] if p["view"] == "left")["url"] is None and c["can_generate"] is False
    assert {p["view"]: p["url"] for p in client.get(f"/api/seller/products/{pid}").json()["photos"]} == own


def test_colour_job_starts_cancels_and_finishes(client, box_glb):
    pid = ready_listing(client, box_glb)
    cid = add(client, pid)
    for v in SIDES:
        upload(client, pid, v, cid)
    base = f"/api/seller/products/{pid}/colours/{cid}"
    assert client.post(f"{base}/generate").status_code == 200
    assert colour(client, pid, cid)["status"] == "generating"
    assert client.post(f"{base}/generate").status_code == 409  # already running
    assert client.post(f"{base}/cancel").status_code == 200
    assert colour(client, pid, cid)["status"] == "draft"  # no model yet
    assert client.post(f"{base}/cancel").status_code == 409

    client.post(f"{base}/generate")
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    assert post_result(client, job["job_id"], box_glb(2, 1, 4, name="grey.glb")).json()["state"] == "ready"
    c = colour(client, pid, cid)
    assert c["status"] == "review" and c["glb_url"] and c["job"]["active"] is False


def test_swatch_comes_from_the_photo_and_a_clear_mismatch_is_flagged(client, box_glb):
    pid = ready_listing(client, box_glb)
    cid = add(client, pid)  # no colour picked
    upload(client, pid, "front", cid, rgb=(120, 130, 150))
    c = colour(client, pid, cid)
    assert c["colour_hex"] == c["photo_hex"] and variants.delta_e(c["photo_hex"], "#788296") < 3
    assert c["colour_differs"] is False

    url = f"/api/seller/products/{pid}/colours/{cid}"
    c = next(x for x in client.patch(url, json={"colour_hex": "#c0392b"}).json()["colours"] if x["id"] == cid)
    assert c["colour_hex"] == "#c0392b" and c["colour_differs"] is True
    c = next(x for x in client.patch(url, json={"colour_hex": ""}).json()["colours"] if x["id"] == cid)
    assert c["colour_hex"] is None and c["colour_differs"] is False
    assert client.patch(url, json={"colour_hex": "#xyz"}).status_code == 422

    add(client, pid, "Blue")
    assert client.patch(url, json={"name": "Blue"}).status_code == 409
    assert client.patch(url, json={"name": "Slate"}).json()["colours"][0]["name"] == "Slate"


def test_removing_a_colour_deletes_its_rows_and_files(client, box_glb):
    pid = ready_listing(client, box_glb)
    cid = add(client, pid)
    for v in SIDES:
        upload(client, pid, v, cid)
    client.post(f"/api/seller/products/{pid}/colours/{cid}/generate")
    assert client.delete(f"/api/seller/products/{pid}/colours/{cid}").status_code == 409  # running: cancel first
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    post_result(client, job["job_id"], box_glb(2, 1, 4, name="grey.glb"))

    d = client.delete(f"/api/seller/products/{pid}/colours/{cid}").json()
    assert d["colours"] == [] and d["model"]  # the product's own model stays
    with Session(engine()) as s:
        for table in (Photo, ModelAsset, QAReport, Job):
            assert s.exec(select(table).where(table.variant_id == cid)).all() == []
    assert not storage.abs_path(f"{storage.product_dir(pid)}/variants/{cid}").exists()
    items = [e["decision"] for e in client.get(f"/api/seller/products/{pid}/timeline").json()["items"]]
    assert "Colour removed by the seller: Grey" in items


def test_the_product_names_its_own_colour(client, box_glb):
    pid = ready_listing(client, box_glb)
    url = f"/api/seller/products/{pid}"
    d = client.patch(url, json={"colour_name": " Tan ", "colour_hex": "#C6B8A6"}).json()
    assert (d["colour_name"], d["colour_hex"]) == ("Tan", "#c6b8a6")
    assert client.patch(url, json={"colour_hex": "tan"}).status_code == 422
    d = client.patch(url, json={"colour_name": "", "colour_hex": ""}).json()
    assert d["colour_name"] is None and d["colour_hex"] is None
    assert d["photo_hex"] and d["colour_differs"] is False  # nothing picked, nothing to warn about
    assert config.SIDE_VIEWS == list(SIDES)


def build_colour(client, box_glb, pid, cid, iou=0.9, **metrics):
    client.post(f"/api/seller/products/{pid}/colours/{cid}/generate")
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    post_result(client, job["job_id"], box_glb(2, 1, 4, name="grey.glb"), iou, **metrics)


def flagged_listing(client, box_glb):
    """A listing whose stated height is double the real one, so the QA agent questions the size of the product
    and of its colour."""
    doubt = {"iou_before_size_fit": {v: 0.93 for v in SIDES}}
    pid = new_listing(client, height_mm=200)["id"]
    add_photos(client, pid)
    client.post(f"/api/seller/products/{pid}/generate")
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    post_result(client, job["job_id"], box_glb(2, 1, 4), 0.7, **doubt)
    cid = add(client, pid)
    for v in SIDES:
        upload(client, pid, v, cid)
    build_colour(client, box_glb, pid, cid, 0.7, **doubt)
    d = client.get(f"/api/seller/products/{pid}").json()
    assert d["status"] == "needs_action" and d["qa"]["decision"] == "flag"
    assert colour(client, pid, cid)["status"] == "needs_action"
    assert client.post(f"/api/seller/products/{pid}/publish").status_code == 409
    return pid, cid


def test_correcting_the_size_clears_a_flagged_colour(client, box_glb):
    """A colour takes the product's size, so the seller's answer to the size question answers it for the colour."""
    pid, cid = flagged_listing(client, box_glb)
    d = client.patch(f"/api/seller/products/{pid}", json={"height_mm": 100}).json()
    c = colour(client, pid, cid)
    assert d["status"] == "review" and c["status"] == "review"
    assert client.post(f"/api/seller/products/{pid}/publish").json()["status"] == "live"
    assert [v["name"] for v in client.get(f"/api/products/{pid}").json()["variants"]] == ["Grey"]


def test_confirming_the_size_clears_a_flagged_colour(client, box_glb):
    pid, cid = flagged_listing(client, box_glb)
    assert client.post(f"/api/seller/products/{pid}/confirm-size").json()["status"] == "review"
    assert colour(client, pid, cid)["status"] == "review"


def test_colour_names_are_unique_ignoring_case(client, box_glb):
    pid = ready_listing(client, box_glb)
    client.patch(f"/api/seller/products/{pid}", json={"colour_name": "Tan"})
    url = f"/api/seller/products/{pid}/colours"
    assert client.post(url, json={"name": "tan"}).status_code == 409  # the product's own colour
    grey = add(client, pid, "Grey")
    assert client.post(url, json={"name": "GREY"}).status_code == 409
    blue = add(client, pid, "Blue")
    assert client.patch(f"{url}/{blue}", json={"name": "grey"}).status_code == 409
    assert client.patch(f"{url}/{grey}", json={"name": "grey"}).status_code == 200  # its own name, other case


def test_buyers_see_the_photo_colour_when_no_swatch_was_picked(client, box_glb):
    pid = ready_listing(client, box_glb)
    cid = add(client, pid)
    for v in SIDES:
        upload(client, pid, v, cid)
    client.patch(f"/api/seller/products/{pid}/colours/{cid}", json={"colour_hex": ""})  # the seller cleared it
    build_colour(client, box_glb, pid, cid)
    assert client.post(f"/api/seller/products/{pid}/publish").json()["status"] == "live"
    seller = client.get(f"/api/seller/products/{pid}").json()
    buyer = client.get(f"/api/products/{pid}").json()
    assert seller["colour_hex"] is None and buyer["colour_hex"] == seller["photo_hex"]
    [grey] = buyer["variants"]
    assert colour(client, pid, cid)["colour_hex"] is None and grey["colour_hex"] == colour(client, pid, cid)["photo_hex"]
