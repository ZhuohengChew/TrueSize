"""The refine chat (docs/04, phase 3b) in mock mode: no key, no GPU. The "Done when" checks (a), (c), (d), (e)
on synthetic models whose 'photos' are rendered from a known true shape."""
import io
import json

import numpy as np
import pytest
import trimesh
from PIL import Image
from sqlmodel import Session, select

from app import config, refine
from app.db import engine
from app.geometry import scoring
from app.geometry.true_size import raw_to_final
from app.models import Job
from test_edit_ops import cutouts_from, fine_box
from test_qa_texture import atlas, plain
from test_seller_flow import TOKEN, add_photos, new_listing

SIDES = ("front", "left", "back", "right")
STATED = (400, 200, 100)


@pytest.fixture(autouse=True)
def setup(monkeypatch):
    monkeypatch.setattr(config, "WORKER_TOKEN", "test-token")
    monkeypatch.setattr(config, "TEXTURE_FIXES", "off")  # the QA agent's own texture fixes are tested elsewhere


def png(a: np.ndarray) -> bytes:
    b = io.BytesIO()
    Image.fromarray(a).save(b, "PNG")
    return b.getvalue()


def listing_with(client, tmp_path, generated: trimesh.Trimesh, truth: trimesh.Trimesh, iou=0.95):
    """A listing whose generator returned `generated`; the seller's photos show `truth`."""
    pid = new_listing(client)["id"]
    add_photos(client, pid)
    client.post(f"/api/seller/products/{pid}/generate")
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    raw = tmp_path / f"raw_{pid}.glb"
    generated.export(raw)
    cut = cutouts_from(truth, stated=STATED)
    files = [("raw", ("raw.glb", raw.read_bytes(), "model/gltf-binary"))]
    files += [("cutouts", (f"{v}.png", png(cut[v]), "image/png")) for v in SIDES]
    r = client.post(f"/api/worker/jobs/{job['job_id']}/result", headers=TOKEN,
                    data={"metrics": json.dumps({"iou": {v: iou for v in SIDES}})}, files=files)
    assert r.status_code == 200, r.text
    assert client.get(f"/api/seller/products/{pid}").json()["status"] == "review"
    return pid, job["job_id"]


def final_point(raw: trimesh.Trimesh, p_raw, rotate_steps=0):
    """Where a raw-frame point shows on the buyer-facing model (what the viewer reports on a tap)."""
    return trimesh.transform_points([p_raw], raw_to_final(raw, STATED, rotate_steps))[0].tolist()


def say(client, pid, message, point=None, **extra):
    data = {"message": message, **extra}
    if point is not None:
        data["point"] = json.dumps(point)
    r = client.post(f"/api/seller/products/{pid}/refine", data=data)
    assert r.status_code == 200, r.text
    return r.json()


def box_model(subdiv=3):
    return atlas(fine_box((2.0, 1.0, 4.0), subdiv=subdiv), plain)


def lumpy(truth: trimesh.Trimesh) -> trimesh.Trimesh:
    """The box with a lumpy underside, so "the base should be flat" makes a real change."""
    m = truth.copy()
    low = m.vertices[:, 1] < -0.49
    m.vertices[low, 1] -= np.random.default_rng(3).uniform(0, 0.02, low.sum())
    return m


# ------------------------------------------------------------------------------------------------ (a) route A, seconds

def test_the_base_should_be_flat(client, tmp_path):
    truth = box_model()
    bumpy = truth.copy()
    rng = np.random.default_rng(3)
    low = bumpy.vertices[:, 1] < -0.49
    bumpy.vertices[low, 1] -= rng.uniform(0, 0.02, low.sum())  # a lumpy underside
    pid, first = listing_with(client, tmp_path, bumpy, truth)

    out = say(client, pid, "the base should be flat")
    assert out["ok"] and out["tool"] == "flatten", out["reply"]
    # a proposal: stored, but the listing keeps its model until the seller keeps the change
    assert [v["current"] for v in out["versions"]] == [True, False] and "Keep this change" in out["reply"]
    new = out["versions"][-1]
    assert new["kind"] == "edit" and new["by"] == "seller" and new["parent_job_id"] == first
    assert client.get(f"/api/seller/products/{pid}").json()["edits"] == []
    r = client.post(f"/api/seller/products/{pid}/versions/{new['job_id']}/use").json()
    assert [v["current"] for v in r["versions"]] == [False, True]
    d = client.get(f"/api/seller/products/{pid}").json()
    assert d["status"] == "review" and d["edits"] == ["Flattened"]
    assert (d["model"]["length_mm"], d["model"]["width_mm"], d["model"]["height_mm"]) == (400.0, 200.0, 100.0)
    roles = [t["role"] for t in out["turns"]]
    assert roles == ["seller", "agent"]


def test_delete_a_tapped_fragment(client, tmp_path):
    truth = box_model()
    frag = atlas(trimesh.creation.icosphere(1, 0.06).apply_translation([0.95, 0.3, 1.0]), plain)
    with_frag = trimesh.util.concatenate([truth, frag])
    pid, _ = listing_with(client, tmp_path, with_frag, truth)
    raw = scoring.load_mesh(tmp_path / f"raw_{pid}.glb")
    tap = final_point(raw, [0.95, 0.36, 1.0])  # top of the fragment
    out = say(client, pid, "delete this", tap)
    assert out["ok"] and out["tool"] == "delete_region", out["reply"]
    with Session(engine()) as s:
        job = s.get(Job, out["job_id"])
        assert job.kind == "edit"
        assert len(scoring.load_mesh(f"{config.FILES_DIR}/{job.raw_path}").vertices) < len(raw.vertices)


# ------------------------------------------------------------------------------------------------ (d) rejected with a reason

def test_an_edit_that_breaks_the_outline_is_rejected_with_a_plain_reason(client, tmp_path):
    truth = box_model()
    pid, first = listing_with(client, tmp_path, truth, truth)
    raw = scoring.load_mesh(tmp_path / f"raw_{pid}.glb")
    tap = final_point(raw, [1.0, 0.0, 0.0])  # the middle of a long side
    out = say(client, pid, "make this stand out 15 mm", tap, radius_mm="60")
    assert not out["ok"] and out["tool"] == "move_region"
    assert out["reply"].startswith("I did not keep that change.") and "photo" in out["reply"]
    assert [v["job_id"] for v in out["versions"]] == [first]  # nothing new was stored
    assert client.get(f"/api/seller/products/{pid}").json()["edits"] == []


# ------------------------------------------------------------------------------------------------ (c) texture

def test_the_left_side_is_lighter_in_real_life(client, tmp_path):
    def lighter_left(xyz):
        out = plain(xyz)
        out[xyz[:, 0] > 0.99] = (190, 170, 160)  # the real product's left side is lighter
        return out
    truth = atlas(fine_box((2.0, 1.0, 4.0), subdiv=3), lighter_left)
    generated = box_model()
    pid, _ = listing_with(client, tmp_path, generated, truth)
    raw = scoring.load_mesh(tmp_path / f"raw_{pid}.glb")
    tap = final_point(raw, [1.0, 0.0, 0.0])
    out = say(client, pid, "the left side is lighter in real life", tap, radius_mm="100")
    assert out["ok"] and out["tool"] == "tint_region", out["reply"]
    assert out["check"]["colour_region"][1] < out["check"]["colour_region"][0]


def test_a_change_nobody_could_see_is_not_offered(client, tmp_path, monkeypatch):
    # recliner: a tap just off a leg tinted 0.03% of the texture and came back as a new version
    from app import versions
    truth = box_model()
    pid, first = listing_with(client, tmp_path, truth, truth)
    raw = scoring.load_mesh(tmp_path / f"raw_{pid}.glb")
    monkeypatch.setattr(versions.Change, "visible", lambda self: False)
    out = say(client, pid, "the left side is lighter in real life", final_point(raw, [1.0, 0.0, 0.0]), radius_mm="100")
    assert not out["ok"] and "would not show" in out["reply"]
    assert [v["job_id"] for v in out["versions"]] == [first]  # nothing new was stored


def test_faces_remapped_to_a_new_colour_count_as_changed():
    # recliner legs: Codex painted wood into a free corner of the atlas and pointed the leg faces at it.
    # The old texels hardly changed, so the summary said "Nothing visible changed".
    from app import versions
    from app.geometry.edit_ops import texture_of, with_texture
    before = box_model()
    tex = np.asarray(texture_of(before)).copy()
    tex[:8, -8:] = (60, 30, 15)  # a small wood patch in a corner no face used
    legs = np.flatnonzero(before.triangles_center[:, 1] < -0.4)  # the faces at the bottom
    uv = np.asarray(before.visual.uv).copy()
    uv[before.faces[legs].ravel()] = [1 - 4 / tex.shape[1], 1 - 4 / tex.shape[0]]
    after = with_texture(before, Image.fromarray(tex))
    after.visual.uv = uv
    ch = versions.change_between(before, after, np.eye(4))
    assert ch.summary() != "Nothing visible changed." and ch.texture_share > 0.05 and ch.visible()


def test_visible_uses_the_same_limits_as_the_summary():
    from app.versions import Change
    none = dict(after_vertices=None, before_vertices=None, after_texels=None, max_mm=0.0, area_cm2=0.0, removed_cm2=0.0, whole=False)
    assert not Change(**none, texture_share=0.0003).visible()
    assert Change(**none, texture_share=0.002).visible()
    assert Change(**{**none, "max_mm": 1.0, "area_cm2": 2.6}, texture_share=0.0).visible()


# ------------------------------------------------------------------------------------------------ undo, ask, size lock

def test_undo_brings_back_the_earlier_version(client, tmp_path):
    truth = box_model()
    pid, first = listing_with(client, tmp_path, lumpy(truth), truth)
    out = say(client, pid, "the base should be flat")
    assert out["ok"]
    client.post(f"/api/seller/products/{pid}/versions/{out['job_id']}/use")  # keep the change ...
    r = client.post(f"/api/seller/products/{pid}/versions/{first}/use").json()  # ... then undo it
    assert [v["current"] for v in r["versions"]] == [True, False]
    assert client.get(f"/api/seller/products/{pid}").json()["edits"] == []
    assert client.post(f"/api/seller/products/{pid}/versions/99999/use").status_code == 404


def test_the_agent_asks_when_it_needs_a_tap_and_keeps_the_size_locked(client, tmp_path):
    truth = box_model()
    pid, first = listing_with(client, tmp_path, truth, truth)
    out = say(client, pid, "make this knob stand out 1 mm")
    assert out["tool"] == "ask" and "Tap" in out["reply"] and not out["ok"]
    out = say(client, pid, "the whole thing is too big")
    assert out["tool"] == "answer" and "size field" in out["reply"]
    assert [v["job_id"] for v in out["versions"]] == [first]
    assert [t["role"] for t in out["turns"]] == ["seller", "agent", "seller", "agent"]


def test_a_changed_live_listing_goes_back_to_review(client, tmp_path):
    truth = box_model()
    pid, _ = listing_with(client, tmp_path, lumpy(truth), truth)
    assert client.post(f"/api/seller/products/{pid}/publish").json()["status"] == "live"
    out = say(client, pid, "the base should be flat")
    assert out["ok"]
    # proposing a change leaves the live listing alone
    assert client.get(f"/api/seller/products/{pid}").json()["status"] == "live"
    assert client.get(f"/api/products/{pid}").json()["edits"] == []
    client.post(f"/api/seller/products/{pid}/versions/{out['job_id']}/use")  # the seller keeps it
    assert client.get(f"/api/seller/products/{pid}").json()["status"] == "review"
    assert client.get(f"/api/products/{pid}").status_code == 404  # buyers wait for the seller's publish
    client.post(f"/api/seller/products/{pid}/publish")
    assert client.get(f"/api/products/{pid}").json()["edits"] == ["Flattened"]


# ------------------------------------------------------------------------------------------------ route C through the worker

def test_a_missing_part_goes_to_the_worker_and_a_worse_result_is_not_kept(client, tmp_path):
    truth = box_model()
    pid, first = listing_with(client, tmp_path, truth, truth)
    raw = scoring.load_mesh(tmp_path / f"raw_{pid}.glb")
    out = say(client, pid, "the scroll wheel is missing", final_point(raw, [0.0, 0.5, 1.0]))
    assert out["ok"] and out["tool"] == "rerun_prepared" and out["status"] == "generating"
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    assert job["kind"] == "rerun_prepared" and job["prepare"]["view"] in SIDES
    x0, y0, x1, y1 = job["prepare"]["box"]
    assert 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1
    assert job["settings"]["octree_resolution"] > 380  # a finer surface for the thin part

    out2 = say(client, pid, "and the base should be flat")  # the seller cannot pile up changes while one runs
    assert "still running" in out2["reply"]

    files = [("raw", ("raw.glb", (tmp_path / f"raw_{pid}.glb").read_bytes(), "model/gltf-binary"))]
    r = client.post(f"/api/worker/jobs/{job['job_id']}/result", headers=TOKEN,
                    data={"metrics": json.dumps({"iou": {v: 0.80 for v in SIDES}})}, files=files)
    assert r.status_code == 200
    st = client.get(f"/api/seller/products/{pid}/refine").json()
    assert st["status"] == "review"
    assert [v["current"] for v in st["versions"]] == [True]  # the worse version is not offered to compare or use
    started = next(t for t in st["turns"] if t["job_id"] == job["job_id"])  # the bubble that started the job
    assert "Not offered" in started["text"] and "worse" in started["text"] and "I will tell you" not in started["text"]
    assert sum(t["job_id"] == job["job_id"] for t in st["turns"]) == 1  # no second bubble for the same change



def test_a_kept_version_starts_a_new_request(client, tmp_path):
    """recliner: a kept Codex leg recolour made the agent refuse Codex for a new request about the leg angle."""
    from app import refine
    from app.models import Product, RefineTurn
    truth = box_model()
    pid, first = listing_with(client, tmp_path, truth, truth)
    with Session(engine()) as s:
        p = s.get(Product, pid)
        base = s.get(Job, first)
        tried = Job(product_id=pid, kind="codex_edit", parent_job_id=first, state="ready")
        s.add(tried); s.commit(); s.refresh(tried)
        refine.say(s, p, None, "seller", "the legs are the wrong colour")
        refine.say(s, p, None, "agent", "ready", job_id=tried.id)
        turns = list(s.exec(select(RefineTurn).where(RefineTurn.product_id == pid)).all())
        assert refine.tried_for_request(s, turns, base) == ["codex_edit"]  # not kept yet: still this request
        refine.say(s, p, None, "agent", "Showing it again.", job_id=tried.id)  # the seller kept it
        refine.say(s, p, None, "seller", "the legs point inward, they should go straight down")
        turns = list(s.exec(select(RefineTurn).where(RefineTurn.product_id == pid)).all())
        assert refine.tried_for_request(s, turns, tried) == []  # a new request: Codex may be tried again


def test_a_job_that_crashed_does_not_count_as_tried(client, tmp_path):
    """Mouse B eval: an upload error failed a Codex job, and the agent then refused to try Codex again."""
    from app import refine
    from app.models import Product, RefineTurn
    truth = box_model()
    pid, first = listing_with(client, tmp_path, truth, truth)
    with Session(engine()) as s:
        p = s.get(Product, pid)
        crashed = Job(product_id=pid, kind="codex_edit", parent_job_id=first, state="failed")
        s.add(crashed); s.commit(); s.refresh(crashed)
        refine.say(s, p, None, "agent", "I will tell you when it is ready.", job_id=crashed.id)
        turns = list(s.exec(select(RefineTurn).where(RefineTurn.product_id == pid)).all())
        assert refine.tried_for_request(s, turns, s.get(Job, first)) == []

def test_a_codex_job_gets_the_scripts_that_worked_on_other_products(client, tmp_path, monkeypatch):
    """A Codex fix that worked on one product is offered to the next Codex job on another, so the same kind of fix
    starts from a script that already worked instead of from nothing."""
    from app import storage, versions
    from app.agents import base
    truth = box_model()
    other, other_first = listing_with(client, tmp_path, truth, truth)
    pid, first = listing_with(client, tmp_path, truth, truth)

    def done_codex(product, parent, words, offered=True):
        with Session(engine()) as s:
            info = {"op": "codex_edit", "seller_words": words, "spec": {"part": "base", "change": "flat"}}
            if not offered:
                info["offered"] = False
            j = Job(product_id=product, kind="codex_edit", parent_job_id=parent, state="ready", edit_json=json.dumps(info))
            s.add(j); s.commit(); s.refresh(j)
            f = storage.abs_path(f"{versions.job_dir(j)}/script.py")
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(f"# fix for: {words}\n")

    done_codex(other, other_first, "the base wobbles, make it flat")
    done_codex(other, other_first, "make the top rounder", offered=False)  # scored worse: never offered, not reused
    done_codex(pid, first, "this product's own earlier fix")  # same product: already sent as history

    monkeypatch.setattr(config, "AGENT_MODE", "live")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "test-key")
    spec = {"part": "base", "change": "flat", "done_when": "it sits flat"}
    monkeypatch.setattr(base, "call_tool", lambda *a, **k: base.ToolCall("codex_edit", {"reply": "Asking Codex.", "spec": spec}, 1))
    raw = scoring.load_mesh(tmp_path / f"raw_{pid}.glb")
    out = say(client, pid, "the base should be flat", final_point(raw, [0.0, -2.0, 0.0]))
    assert out["tool"] == "codex_edit", out
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    assert job["kind"] == "codex_edit"
    [entry] = job["library"]
    assert entry["seller_words"] == "the base wobbles, make it flat"
    assert entry["script"] == "# fix for: the base wobbles, make it flat\n" and entry["spec"]["part"] == "base"


# ------------------------------------------------------------------------------------------------ photos in the chat

def jpg() -> bytes:
    b = io.BytesIO()
    Image.new("RGB", (640, 480), (120, 90, 60)).save(b, "JPEG")
    return b.getvalue()


def test_pasted_photos_are_stored_with_the_message(client, tmp_path):
    truth = box_model()
    pid, _ = listing_with(client, tmp_path, truth, truth)
    files = [("detail_photos", (f"paste{i}.png", jpg(), "image/png")) for i in range(2)]
    r = client.post(f"/api/seller/products/{pid}/refine", data={"message": "the logo is blurry"}, files=files)
    assert r.status_code == 200, r.text
    seller = [t for t in r.json()["turns"] if t["role"] == "seller"][-1]
    assert len(seller["images"]) == 2 and all(client.get(u).status_code == 200 for u in seller["images"])

    r = client.post(f"/api/seller/products/{pid}/refine", data={"message": ""},
                    files=[("detail_photos", ("a.png", jpg(), "image/png"))])
    assert r.status_code == 200  # a photo alone is a message too
    assert client.post(f"/api/seller/products/{pid}/refine", data={"message": "  "}).status_code == 422
    five = [("detail_photos", (f"{i}.png", jpg(), "image/png")) for i in range(5)]
    assert client.post(f"/api/seller/products/{pid}/refine", data={"message": "x"}, files=five).status_code == 422
    bad = [("detail_photos", ("notes.png", b"not a photo", "image/png"))]
    assert client.post(f"/api/seller/products/{pid}/refine", data={"message": "x"}, files=bad).status_code == 422


def test_before_and_after_says_what_changed_and_paints_it(client, tmp_path):
    truth = box_model()
    bumpy = truth.copy()
    low = bumpy.vertices[:, 1] < -0.49
    bumpy.vertices[low, 1] -= np.random.default_rng(5).uniform(0, 0.015, low.sum())  # up to 1.5 mm of bumps
    pid, first = listing_with(client, tmp_path, bumpy, truth)
    out = say(client, pid, "the base should be flat")
    assert out["ok"], out["reply"]
    ch = out["check"]["change"]
    assert 0.5 < ch["max_mm"] < 2.0 and ch["small"] and "orange" in out["reply"]
    assert f"up to {ch['max_mm']:.1f} mm" in out["reply"]
    c = client.get(f"/api/seller/products/{pid}/versions/{out['job_id']}/compare").json()
    assert c["before"]["job_id"] == first and c["after"]["job_id"] == out["job_id"]
    assert c["change"]["summary"].startswith("Moved the surface by up to")
    for side in ("before", "after"):
        for k in ("glb_url", "highlight_url"):
            r = client.get(c[side][k])
            assert r.status_code == 200 and r.content[:4] == b"glTF", (side, k)
    assert client.get(f"/api/seller/products/{pid}/versions/{first}/compare").status_code == 409  # no earlier one


def test_a_repaint_can_leave_the_top_photo_out(client, tmp_path):
    """Mouse B: the top photo, pasted over Hunyuan's top view, painted a second scroll wheel beside the real
    one. A repaint that leaves it out gets no top photo, so the worker paints the top from the side photos."""
    from app import jobs
    from app.models import Product
    truth = box_model()
    pid, first = listing_with(client, tmp_path, truth, truth)
    add_photos(client, pid, views=("top",))
    with Session(engine()) as s:
        p = s.get(Product, pid)
        jobs.create_job(s, p, settings=None, variant=None, kind="retexture", parent=s.get(Job, first),
                        edit_info={"op": "retexture", "skip_views": ["top"]})
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    assert job["kind"] == "retexture"
    assert {x["view"] for x in job["photos"]} == set(SIDES)


def test_paint_jobs_get_no_top_photo_unless_turned_on(client, tmp_path, monkeypatch):
    """The top-photo paste put a second scroll wheel on Mouse B, so paint jobs leave it out by default.
    Codex jobs still get it: they compare with the photos and paste nothing."""
    from app import jobs
    from app.models import Product
    pid = new_listing(client)["id"]
    add_photos(client, pid, views=("front", "left", "back", "right", "top"))
    client.post(f"/api/seller/products/{pid}/generate")
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    assert "top" not in {x["view"] for x in job["photos"]}
    monkeypatch.setattr(config, "SEND_TOP_PHOTO", True)
    with Session(engine()) as s:
        jobs.create_job(s, s.get(Product, pid), settings=None, variant=None, kind="generate")
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    assert "top" in {x["view"] for x in job["photos"]}


def test_one_paint_job_can_ask_for_the_top_photo(client, tmp_path):
    """With the top photo off, a single job can still ask for it (Mouse B, a repaint with the detail
    alignment that came after the first tries)."""
    from app import jobs
    from app.models import Product
    pid = new_listing(client)["id"]
    add_photos(client, pid, views=("front", "left", "back", "right", "top"))
    with Session(engine()) as s:
        jobs.create_job(s, s.get(Product, pid), settings=None, variant=None, kind="generate",
                        edit_info={"send_top_photo": True})
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    assert "top" in {x["view"] for x in job["photos"]}


def test_archived_listings_are_left_out_of_the_seller_list(client):
    """Eval copies are kept for their reports but must not crowd the seller's list."""
    from app.models import Product
    pid = new_listing(client)["id"]
    with Session(engine()) as s:
        p = s.get(Product, pid)
        p.status = "archived"
        s.add(p); s.commit()
    ids = {x["id"] for x in client.get("/api/seller/products").json()["items"]}
    assert pid not in ids


def test_a_colab_change_keeps_one_bubble_that_says_when_it_is_ready(client, tmp_path):
    """a Colab change posted one bubble when it started and another when it ended, both with a "before and
    after" button, so one change read as two. Now the starting bubble is finished in place."""
    truth = box_model()
    pid, first = listing_with(client, tmp_path, truth, truth)
    raw = scoring.load_mesh(tmp_path / f"raw_{pid}.glb")
    say(client, pid, "the scroll wheel is missing", final_point(raw, [0.0, 0.5, 1.0]))
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    st = client.get(f"/api/seller/products/{pid}/refine").json()
    assert job["job_id"] not in {v["job_id"] for v in st["versions"]}  # nothing to compare while it runs
    files = [("raw", ("raw.glb", (tmp_path / f"raw_{pid}.glb").read_bytes(), "model/gltf-binary"))]
    client.post(f"/api/worker/jobs/{job['job_id']}/result", headers=TOKEN,
                data={"metrics": json.dumps({"iou": {v: 0.99 for v in SIDES}})}, files=files)
    st = client.get(f"/api/seller/products/{pid}/refine").json()
    mine = [t for t in st["turns"] if t["job_id"] == job["job_id"]]
    assert len(mine) == 1 and "I will tell you" not in mine[0]["text"]  # the page shows "Ready to compare" under it
    assert job["job_id"] in {v["job_id"] for v in st["versions"]}


def test_a_crashed_colab_change_says_so_in_its_bubble(client, tmp_path):
    truth = box_model()
    pid, first = listing_with(client, tmp_path, truth, truth)
    raw = scoring.load_mesh(tmp_path / f"raw_{pid}.glb")
    say(client, pid, "the scroll wheel is missing", final_point(raw, [0.0, 0.5, 1.0]))
    job = client.post("/api/worker/claim", headers=TOKEN).json()
    client.post(f"/api/worker/jobs/{job['job_id']}/fail", headers=TOKEN, json={"error": "CUDA out of memory"})
    st = client.get(f"/api/seller/products/{pid}/refine").json()
    mine = [t for t in st["turns"] if t["job_id"] == job["job_id"]]
    assert len(mine) == 1 and "did not finish" in mine[0]["text"]
    assert job["job_id"] not in {v["job_id"] for v in st["versions"]}


def test_the_chat_shows_one_bubble_per_change_without_status_sentences():
    """Older chats stored a second "ready" bubble and a "Showing the version again" note, and
    every bubble repeated how Keep works. The seller sees one bubble per change with only the agent's own words."""
    from types import SimpleNamespace as T
    from datetime import datetime
    at = datetime(2026, 12, 5)
    row = lambda i, role, text, job=None: T(id=i, role=role, text=text, job_id=job, point_json=None, images_json=None, at=at)
    turns = [row(1, "seller", "move the wheel"),
             row(2, "agent", "Moving it." + refine.WAITING, 7),
             row(3, "agent", "Changed by Codex: the new version is ready." + refine.PROPOSED, 7),
             row(4, "agent", 'Showing the version "Changed by Codex" again.', 7),
             row(5, "agent", "Surface painted again: the new version is ready." + refine.PROPOSED, 8),
             row(6, "seller", "logo please"),
             row(7, "agent", "Copying the logo. Changed under 1% of the texture." + refine.PROPOSED, 9)]
    out = refine.shown_turns(turns)
    assert [(t["id"], t["text"]) for t in out] == [
        (1, "move the wheel"), (2, "Moving it."), (5, "Surface painted again."), (6, "logo please"),
        (7, "Copying the logo. Changed under 1% of the texture.")]
