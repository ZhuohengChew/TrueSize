"""Colour variants: each colour has its own photos, job and model, and never disturbs the product's own."""
import pytest
from PIL import Image
from sqlmodel import Session, select

from app import jobs, variants
from app.db import engine
from app.models import Job, Photo, Product, Variant
from test_seller_flow import TOKEN, add_photos, new_listing, post_result, ready_listing, token  # noqa: F401


def studio(colour=(120, 130, 150)) -> Image.Image:
    im = Image.new("RGB", (900, 1200), (250, 250, 250))
    im.paste(colour, (250, 400, 650, 900))
    return im


def add_grey(pid, views=("front", "left", "back", "right"), colour=(120, 130, 150)):
    with Session(engine()) as s:
        p = s.get(Product, pid)
        v = variants.add_colour(s, p, "Grey", variants.colour_of(studio(colour)))
        for view in views:
            variants.save_photo(s, p, view, studio(colour), v)
        return v.id


def live(client, pid):
    assert client.post(f"/api/seller/products/{pid}/publish").json()["status"] == "live"


def test_swatch_colour_comes_from_the_product_not_the_background():
    assert variants.colour_of(studio((120, 130, 150))) == "#788296"
    assert variants.clean_hex("#A1B2C3") == "#a1b2c3" and variants.clean_hex("red") is None


def test_a_colour_needs_its_own_four_photos(client):
    pid = new_listing(client)["id"]
    vid = add_grey(pid, views=("front", "left"))
    with Session(engine()) as s:
        p, v = s.get(Product, pid), s.get(Variant, vid)
        assert variants.missing(s, p, v) == ["Add the back, right photos for Grey"]
        with pytest.raises(ValueError):
            variants.generate(s, p, v)


def test_variant_photos_stay_out_of_the_product(client):
    pid = new_listing(client)["id"]
    add_grey(pid)
    seller = client.get(f"/api/seller/products/{pid}").json()
    assert all(x["url"] is None for x in seller["photos"])  # the product itself still has no photos
    assert seller["can_generate"] is False
    with Session(engine()) as s:
        assert len(jobs.own_photos(s, pid)) == 0 and len(s.exec(select(Photo)).all()) == 4


def test_colour_job_builds_its_own_model_and_leaves_the_product_alone(client, box_glb):
    pid = ready_listing(client, box_glb)
    live(client, pid)
    before = client.get(f"/api/products/{pid}").json()
    vid = add_grey(pid)
    with Session(engine()) as s:
        p, v = s.get(Product, pid), s.get(Variant, vid)
        job = variants.generate(s, p, v)
        assert job.variant_id == vid and v.status == "generating" and p.status == "live"

    claimed = client.post("/api/worker/claim", headers=TOKEN).json()
    assert claimed["job_id"] == job.id
    assert {x["view"] for x in claimed["photos"]} == {"front", "left", "back", "right"}
    assert all(f"/variants/{vid}/" in x["url"] for x in claimed["photos"])  # this colour's photos only
    assert claimed["stated_mm"] == [400.0, 200.0, 100.0]

    assert post_result(client, job.id, box_glb(2, 1, 4, name="grey.glb")).json()["state"] == "ready"
    assert client.get(f"/api/products/{pid}").json()["variants"] == []  # waits for the seller's click
    with Session(engine()) as s:
        assert s.get(Variant, vid).status == "review"
    assert client.post(f"/api/seller/products/{pid}/publish-colours").status_code == 200
    after = client.get(f"/api/products/{pid}").json()
    assert after["model"] == before["model"] and after["cover_url"] == before["cover_url"]
    assert after["badge"] == before["badge"]
    [grey] = after["variants"]
    assert grey["name"] == "Grey" and grey["colour_hex"] == "#788296" and grey["badge"] == "verified"
    assert grey["model"]["glb_url"] != after["model"]["glb_url"]
    assert len(grey["photos"]) == 4 and grey["qa"]["decision"] == "publish"
    with Session(engine()) as s:
        assert s.get(Product, pid).status == "live" and s.get(Variant, vid).status == "ready"


def finish_grey(client, box_glb, pid, vid, **metrics):
    """Run one colour job through the worker API, as the Colab worker would."""
    with Session(engine()) as s:
        jid = variants.generate(s, s.get(Product, pid), s.get(Variant, vid)).id
    client.post("/api/worker/claim", headers=TOKEN)
    assert post_result(client, jid, box_glb(2, 1, 4, name="grey.glb"), **metrics).json()["state"] == "ready"


def buyer_colours(client, pid):
    return client.get(f"/api/products/{pid}").json()["variants"]


def test_colour_waits_for_the_seller_and_goes_live_with_the_listing(client, box_glb):
    pid = ready_listing(client, box_glb)  # not published yet
    vid = add_grey(pid)
    finish_grey(client, box_glb, pid, vid)
    seller = client.get(f"/api/seller/products/{pid}").json()
    assert [(c["name"], c["status"], c["badge"]) for c in seller["colours"]] == [("Grey", "review", "verified")]
    r = client.post(f"/api/seller/products/{pid}/publish-colours")
    assert r.status_code == 409 and "Publish the listing first" in r.json()["detail"]
    live(client, pid)  # the listing's own Publish click takes its waiting colours with it
    assert [v["name"] for v in buyer_colours(client, pid)] == ["Grey"]
    assert client.post(f"/api/seller/products/{pid}/publish-colours").status_code == 409  # nothing left waiting


def test_a_sample_colour_never_goes_live(client, box_glb):
    pid = ready_listing(client, box_glb)
    live(client, pid)
    vid = add_grey(pid)
    finish_grey(client, box_glb, pid, vid, simulated=True)
    assert client.get(f"/api/seller/products/{pid}").json()["colours"][0]["simulated"] is True
    assert client.post(f"/api/seller/products/{pid}/publish-colours").status_code == 409
    client.post(f"/api/seller/products/{pid}/unpublish")
    live(client, pid)  # publishing the listing again skips the sample too
    assert buyer_colours(client, pid) == []


def test_size_fix_and_turn_rebuild_every_colour(client, box_glb):
    pid = ready_listing(client, box_glb)
    live(client, pid)
    vid = add_grey(pid)
    finish_grey(client, box_glb, pid, vid)
    client.post(f"/api/seller/products/{pid}/publish-colours")
    before = buyer_colours(client, pid)[0]["model"]["glb_url"]
    client.patch(f"/api/seller/products/{pid}", json={"length_mm": 500, "width_mm": 250, "height_mm": 125})
    client.post(f"/api/seller/products/{pid}/orient", json={"steps": 1})
    [grey] = buyer_colours(client, pid)
    assert [grey["model"][k] for k in ("length_mm", "width_mm", "height_mm")] == [500.0, 250.0, 125.0]
    assert grey["model"]["glb_url"] != before and grey["stated_mm"] == [500.0, 250.0, 125.0]
    items = [e["decision"] for e in client.get(f"/api/seller/products/{pid}/timeline").json()["items"]]
    assert "Grey: Size or finish changed; model rebuilt" in items and "Grey: Model turned by the seller" in items


def test_unfinished_colour_is_not_offered_to_buyers(client, box_glb):
    pid = ready_listing(client, box_glb)
    live(client, pid)
    vid = add_grey(pid)
    with Session(engine()) as s:
        variants.generate(s, s.get(Product, pid), s.get(Variant, vid))
    assert client.get(f"/api/products/{pid}").json()["variants"] == []


def test_failed_colour_job_marks_only_the_colour(client, box_glb):
    pid = ready_listing(client, box_glb)
    live(client, pid)
    vid = add_grey(pid)
    with Session(engine()) as s:
        jid = variants.generate(s, s.get(Product, pid), s.get(Variant, vid)).id
    client.post("/api/worker/claim", headers=TOKEN)
    client.post(f"/api/worker/jobs/{jid}/fail", headers=TOKEN, json={"error": "out of memory"})
    with Session(engine()) as s:
        assert s.get(Variant, vid).status == "needs_action" and s.get(Product, pid).status == "live"


def test_regeneration_of_a_colour_stays_with_that_colour(client, box_glb):
    pid = ready_listing(client, box_glb)
    live(client, pid)
    vid = add_grey(pid)
    with Session(engine()) as s:
        jid = variants.generate(s, s.get(Product, pid), s.get(Variant, vid)).id
    client.post("/api/worker/claim", headers=TOKEN)
    post_result(client, jid, box_glb(2, 1, 4, name="grey.glb"), iou=0.5)  # poor overlap: the QA regenerates
    with Session(engine()) as s:
        nxt = jobs.latest_job(s, pid, vid)
        assert nxt.id != jid and nxt.variant_id == vid and nxt.auto_attempt == 1
        assert jobs.latest_job(s, pid).variant_id is None  # the product's own latest job is untouched
        assert s.get(Product, pid).status == "live"


def test_two_colours_cannot_share_a_name(client):
    pid = new_listing(client)["id"]
    add_grey(pid)
    with Session(engine()) as s, pytest.raises(ValueError):
        variants.add_colour(s, s.get(Product, pid), "Grey")


def test_seller_timeline_names_the_colour(client, box_glb):
    pid = ready_listing(client, box_glb)
    vid = add_grey(pid)
    with Session(engine()) as s:
        variants.generate(s, s.get(Product, pid), s.get(Variant, vid))
    items = client.get(f"/api/seller/products/{pid}/timeline").json()["items"]
    assert any(e["decision"] == "Grey: 3D generation queued" for e in items)
    with Session(engine()) as s:
        assert s.exec(select(Job).where(Job.variant_id == vid)).one().state == "queued"
