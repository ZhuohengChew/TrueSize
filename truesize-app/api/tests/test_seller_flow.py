"""The whole seller flow against a pretend worker: no GPU, no network."""
import io
import json
from datetime import timedelta

import pytest
from PIL import Image
from sqlmodel import Session

from app import config
from app.db import engine
from app.models import Job, now

TOKEN = {"Authorization": "Bearer test-token"}


@pytest.fixture(autouse=True)
def token(monkeypatch):
    monkeypatch.setattr(config, "WORKER_TOKEN", "test-token")


def photo(w=900, h=1200, fmt="JPEG"):
    b = io.BytesIO()
    Image.new("RGB", (w, h), (200, 190, 180)).save(b, fmt)
    return b.getvalue()


def new_listing(client, **over):
    body = {"title": "Oak side table", "category": "Furniture", "price": 120, "stock": 3,
            "length_mm": 400, "width_mm": 200, "height_mm": 100, "finish": "wood", **over}
    r = client.post("/api/seller/products", json=body)
    assert r.status_code == 200, r.text
    return r.json()


def add_photos(client, pid, views=("front", "left", "back", "right")):
    for v in views:
        r = client.post(f"/api/seller/products/{pid}/photos", data={"view": v}, files={"file": (f"{v}.jpg", photo(), "image/jpeg")})
        assert r.status_code == 200, r.text
    return r.json()


def post_result(client, jid, glb, iou=0.9, views=("front", "left", "back", "right"), **extra):
    metrics = {"iou": {v: iou for v in views}, **extra}
    return client.post(f"/api/worker/jobs/{jid}/result", headers=TOKEN, data={"metrics": json.dumps(metrics)},
                       files=[("raw", ("raw.glb", glb.read_bytes(), "model/gltf-binary")),
                              ("renders", ("front.jpg", photo(400, 400), "image/jpeg")),
                              ("cutouts", ("front.png", photo(400, 400, "PNG"), "image/png"))])


def ready_listing(client, box_glb, iou=0.9, box=(2, 1, 4)):
    d = new_listing(client)
    add_photos(client, d["id"])
    client.post(f"/api/seller/products/{d['id']}/generate")
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    assert post_result(client, job["job_id"], box_glb(*box), iou).json()["state"] == "ready"
    return d["id"]


def test_a_sample_model_cannot_go_live(client, box_glb):
    """tools/fake_worker.py returns a stored sample whatever the photos are; buyers must never see it."""
    pid = new_listing(client)["id"]
    add_photos(client, pid)
    client.post(f"/api/seller/products/{pid}/generate")
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    assert post_result(client, job["job_id"], box_glb(2, 1, 4), simulated=True).json()["state"] == "ready"
    assert client.get(f"/api/seller/products/{pid}").json()["simulated"] is True
    r = client.post(f"/api/seller/products/{pid}/publish")
    assert r.status_code == 409 and "sample model" in r.json()["detail"]
    assert client.get(f"/api/products/{pid}").status_code == 404  # still not visible to buyers


def test_draft_needs_a_name_and_valid_fields(client):
    assert client.post("/api/seller/products", json={"title": "  "}).status_code == 422
    assert client.post("/api/seller/products", json={"title": "x", "category": "Cars"}).status_code == 422
    assert client.post("/api/seller/products", json={"title": "x", "length_mm": -5}).status_code == 422
    d = client.post("/api/seller/products", json={"title": "Lamp"}).json()
    assert d["status"] == "draft" and d["can_generate"] is False
    assert d["missing"] == ["Enter the product's length, width and height", "Add the front, left, back, right photos"]


def test_photos_are_checked_and_replaced(client):
    pid = new_listing(client)["id"]
    url = f"/api/seller/products/{pid}/photos"
    assert client.post(url, data={"view": "inside"}, files={"file": ("a.jpg", photo(), "image/jpeg")}).status_code == 422
    assert client.post(url, data={"view": "front"}, files={"file": ("a.jpg", b"not an image", "image/jpeg")}).status_code == 422
    small = client.post(url, data={"view": "front"}, files={"file": ("a.jpg", photo(300, 300), "image/jpeg")})
    assert small.status_code == 422 and "too small" in small.json()["detail"]
    d = add_photos(client, pid, ("front", "top"))
    first = next(p for p in d["photos"] if p["view"] == "front")["url"]
    assert d["missing"] == ["Add the left, back, right photos"]
    assert [p["view"] for p in d["photos"] if p["url"]] == ["front", "top"]
    d = add_photos(client, pid, ("front",))  # replace
    assert next(p for p in d["photos"] if p["view"] == "front")["url"] != first
    assert client.get(first).status_code == 404  # old file removed
    d = client.delete(f"{url}/top").json()
    assert [p["view"] for p in d["photos"] if p["url"]] == ["front"]


def test_generate_is_refused_until_ready(client):
    pid = new_listing(client)["id"]
    r = client.post(f"/api/seller/products/{pid}/generate")
    assert r.status_code == 409 and "front, left, back, right" in r.json()["detail"]
    add_photos(client, pid)
    d = client.post(f"/api/seller/products/{pid}/generate").json()
    assert d["status"] == "generating" and d["job"]["state"] == "queued" and d["job"]["queue_position"] == 1
    assert client.post(f"/api/seller/products/{pid}/generate").status_code == 409  # one job at a time


def test_worker_needs_the_token(client):
    assert client.post("/api/worker/claim").status_code == 401
    assert client.post("/api/worker/claim", headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert client.post("/api/worker/claim", headers=TOKEN).status_code == 204  # nothing queued
    assert client.get("/api/status").json()["worker_online"] is True


def test_full_flow_to_a_live_listing(client, box_glb):
    d = new_listing(client)
    pid = d["id"]
    add_photos(client, pid, ("front", "left", "back", "right", "bottom"))
    client.post(f"/api/seller/products/{pid}/generate")

    job = client.post("/api/worker/claim", headers=TOKEN).json()
    assert sorted(p["view"] for p in job["photos"]) == ["back", "bottom", "front", "left", "right"]
    assert client.get(job["photos"][0]["url"]).status_code == 200
    jid = job["job_id"]
    assert client.post(f"/api/worker/jobs/{jid}/progress", headers=TOKEN, json={"state": "shape", "percent": 40}).status_code == 200
    st = client.get(f"/api/seller/products/{pid}/job").json()
    assert st["job"]["state"] == "shape" and st["job"]["progress"] == 40 and st["worker_online"] is True

    assert post_result(client, jid, box_glb(2, 1, 4)).json()["state"] == "ready"
    d = client.get(f"/api/seller/products/{pid}").json()
    assert d["status"] == "review" and d["badge"] == "verified"
    assert (d["model"]["length_mm"], d["model"]["width_mm"], d["model"]["height_mm"]) == (400.0, 200.0, 100.0)
    assert d["qa"]["mean_iou"] == 0.9 and d["renders"]["front"] and d["cover_url"]
    assert client.get(d["model"]["glb_url"]).headers["content-type"] == "model/gltf-binary"
    assert client.get(f"/api/products/{pid}").status_code == 404  # not public before the seller's click

    assert client.post(f"/api/seller/products/{pid}/publish").json()["status"] == "live"
    assert client.get(f"/api/products/{pid}").json()["badge"] == "verified"
    items = client.get(f"/api/seller/products/{pid}/timeline").json()["items"]
    assert [e["agent"] for e in items[:4]] == ["capture_copilot"] * 4  # each photo is checked as it arrives
    events = [e["decision"] for e in items if e["agent"] != "capture_copilot"]
    assert events[0] == "3D generation queued" and "Badge set by rule: verified" in events and events[-1] == "Published by the seller"


def test_badge_follows_the_rule_not_the_worker(client, box_glb):
    # A good worker score cannot buy "verified" when the proportions are off (20% too tall here).
    off = ready_listing(client, box_glb, iou=0.95, box=(2, 1.2, 4))
    retries = 0
    while (r := client.post("/api/worker/claim", headers=TOKEN)).status_code == 200:
        # the QA agent retries; the pretend worker returns the same shape, so the score never improves
        post_result(client, r.json()["job_id"], box_glb(2, 1.2, 4), 0.95)
        retries += 1
    assert retries == config.NO_GAIN_STOP  # stops after two attempts in a row with no gain
    d = client.get(f"/api/seller/products/{off}").json()
    assert d["status"] == "review" and d["badge"] == "corrected" and d["qa"]["hl_error"] == pytest.approx(0.2)
    assert d["model"]["height_mm"] == 100.0  # still fitted to the stated size


def test_turning_the_model_and_fixing_the_size_need_no_gpu(client, box_glb):
    pid = ready_listing(client, box_glb)
    before = client.get(f"/api/seller/products/{pid}").json()["model"]["glb_url"]
    d = client.post(f"/api/seller/products/{pid}/orient", json={"steps": 1}).json()
    assert d["rotate_steps"] == 1 and d["model"]["glb_url"] != before
    assert (d["model"]["length_mm"], d["model"]["width_mm"]) == (400.0, 200.0)  # a quarter turn keeps the size
    assert client.get(before).status_code == 404
    d = client.patch(f"/api/seller/products/{pid}", json={"height_mm": 150}).json()
    assert d["model"]["height_mm"] == 150.0 and d["badge"] == "corrected"  # 50% off the generated proportions


def test_silent_worker_loses_the_job_and_cannot_post_late(client, box_glb):
    pid = new_listing(client)["id"]
    add_photos(client, pid)
    client.post(f"/api/seller/products/{pid}/generate")
    jid = client.post("/api/worker/claim", headers=TOKEN).json()["job_id"]
    with Session(engine()) as s:  # pretend the last heartbeat was 4 minutes ago
        job = s.get(Job, jid)
        job.heartbeat_at = now() - timedelta(minutes=4)
        s.add(job); s.commit()
    assert client.get(f"/api/seller/products/{pid}/job").json()["job"]["state"] == "queued"
    assert client.post(f"/api/worker/jobs/{jid}/progress", headers=TOKEN, json={"state": "shape"}).status_code == 409
    again = client.post("/api/worker/claim", headers=TOKEN).json()
    assert again["job_id"] == jid  # the same job is handed out again; nothing was lost
    assert post_result(client, jid, box_glb(2, 1, 4)).status_code == 200
    assert post_result(client, jid, box_glb(2, 1, 4)).status_code == 409  # a second result is refused


def test_bad_results_and_failures(client, box_glb, tmp_path):
    pid = new_listing(client)["id"]
    add_photos(client, pid)
    client.post(f"/api/seller/products/{pid}/generate")
    jid = client.post("/api/worker/claim", headers=TOKEN).json()["job_id"]
    r = client.post(f"/api/worker/jobs/{jid}/result", headers=TOKEN, files=[("raw", ("raw.glb", b"junk", "model/gltf-binary"))])
    assert r.status_code == 422
    assert client.post(f"/api/worker/jobs/{jid}/fail", headers=TOKEN, json={"error": "CUDA out of memory"}).status_code == 200
    d = client.get(f"/api/seller/products/{pid}").json()
    assert d["status"] == "needs_action" and d["job"]["error"] == "CUDA out of memory" and d["can_generate"] is True


def test_regenerate_cancel_unpublish_delete(client, box_glb):
    pid = ready_listing(client, box_glb)
    client.post(f"/api/seller/products/{pid}/publish")
    d = client.post(f"/api/seller/products/{pid}/regenerate").json()
    assert d["job"]["attempt"] == 2 and d["status"] == "generating" and d["model"] is not None
    assert client.post(f"/api/seller/products/{pid}/publish").status_code == 409
    assert client.post(f"/api/seller/products/{pid}/cancel").json()["status"] == "review"
    assert client.post(f"/api/worker/claim", headers=TOKEN).status_code == 204  # the cancelled job is not handed out
    client.post(f"/api/seller/products/{pid}/publish")
    assert client.post(f"/api/seller/products/{pid}/unpublish").json()["status"] == "review"
    glb = client.get(f"/api/seller/products/{pid}").json()["model"]["glb_url"]
    assert client.delete(f"/api/seller/products/{pid}").status_code == 200
    assert client.get(f"/api/seller/products/{pid}").status_code == 404 and client.get(glb).status_code == 404
