"""3D scan upload (app/scan.py): a LiDAR scan keeps its own size and is checked against the typed size. No GPU."""
import numpy as np
import pytest
import trimesh
from PIL import Image

from app import scan

from test_seller_flow import add_photos, new_listing, token  # noqa: F401 (token: worker auth fixture)


def glb(x, y, z, turn_deg=0.0, at=(1.2, 0.4, -0.7)) -> bytes:
    """A box scan in metres (y up), turned about the vertical axis and off-centre, as a phone scan comes."""
    m = trimesh.creation.box(extents=(x, y, z))
    m.apply_transform(trimesh.transformations.rotation_matrix(np.radians(turn_deg), [0, 1, 0]))
    m.apply_translation(at)
    return m.export(file_type="glb")


def upload(client, pid, data, name="scan.glb"):
    return client.post(f"/api/seller/products/{pid}/scan", data={"app": "TrueSize Scan 0.1"},
                       files={"file": (name, data, "model/gltf-binary")})


@pytest.mark.parametrize("deg", [0, 17, 30, 45, 71])
def test_a_turned_scan_is_squared_up_before_measuring(deg):
    m = scan.square_up(scan.read(glb(0.8, 0.3, 0.5, turn_deg=deg)))
    assert scan.size_mm(m) == pytest.approx([800, 500, 300], abs=2)


def test_a_matching_scan_keeps_its_size_and_is_verified(client):
    p = new_listing(client)  # typed 400 x 200 x 100 mm
    r = upload(client, p["id"], glb(0.2, 0.1, 0.402, turn_deg=25))
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["status"] == "review" and d["badge"] == "verified"
    assert d["job"]["kind"] == "scan"
    assert [d["model"][k] for k in ("length_mm", "width_mm", "height_mm")] == pytest.approx([402, 200, 100], abs=1)
    assert d["scan"]["match"] is True and d["scan"]["scan_mm"] == pytest.approx([402, 200, 100], abs=1)
    assert d["scan"]["app"] == "TrueSize Scan 0.1"
    assert d["cover_url"], "a listing with no photos gets a cover from the scan"
    assert d["qa"]["decision"] == "review"

    assert client.post(f"/api/seller/products/{p['id']}/publish").status_code == 200
    b = client.get(f"/api/products/{p['id']}").json()
    assert b["measured_by"] == "scan" and b["badge"] == "verified"
    assert "3D scan" in b["badge_info"]["short"]
    assert b["scan"]["match"] is True


def test_a_scan_that_differs_is_flagged_until_the_size_matches(client):
    pid = new_listing(client)["id"]  # typed 400 x 200 x 100
    d = upload(client, pid, glb(0.44, 0.1, 0.2)).json()  # 10% longer
    assert d["status"] == "needs_action" and d["badge"] == "stated"
    assert d["qa"]["decision"] == "flag" and "44 × 20 × 10 cm" in d["qa"]["action"]["reason"]
    # the model is the scan, not stretched or squeezed to the typed size
    assert d["model"]["length_mm"] == pytest.approx(440, abs=1)
    assert d["scan"]["match"] is False and d["scan"]["diff"][0] == pytest.approx(0.1, abs=0.01)

    assert client.post(f"/api/seller/products/{pid}/confirm-size").status_code == 409
    assert client.post(f"/api/seller/products/{pid}/publish").status_code == 409

    # another typed size that still differs keeps the flag
    d = client.patch(f"/api/seller/products/{pid}", json={"length_mm": 410}).json()
    assert d["status"] == "needs_action" and d["badge"] == "stated"
    assert d["model"]["length_mm"] == pytest.approx(440, abs=1)

    # "Use the scan's size": only the measured numbers are accepted, floor sides in either order
    bad = client.patch(f"/api/seller/products/{pid}", json={"length_mm": 500, "width_mm": 200, "height_mm": 100,
                                                            "size_source": "scan"})
    assert bad.status_code == 422
    mm = d["scan"]["scan_mm"]
    d = client.patch(f"/api/seller/products/{pid}", json={"length_mm": mm[1], "width_mm": mm[0], "height_mm": mm[2],
                                                          "size_source": "scan"}).json()
    assert d["status"] == "review" and d["badge"] == "verified" and d["size_source"] == "scan"
    assert d["model"]["length_mm"] == pytest.approx(440, abs=1)
    assert client.post(f"/api/seller/products/{pid}/publish").status_code == 200


def test_no_typed_size_takes_the_scan_size(client):
    pid = new_listing(client, length_mm=None, width_mm=None, height_mm=None)["id"]
    d = upload(client, pid, glb(0.9, 0.75, 0.6, turn_deg=10)).json()
    assert d["size_source"] == "scan" and d["badge"] == "verified" and d["status"] == "review"
    assert [d["length_mm"], d["width_mm"], d["height_mm"]] == pytest.approx([900, 600, 750], abs=2)


def test_turning_and_a_new_finish_keep_the_scanned_size(client):
    pid = new_listing(client)["id"]
    upload(client, pid, glb(0.44, 0.1, 0.2))
    d = client.post(f"/api/seller/products/{pid}/orient", json={"steps": 1}).json()
    assert d["rotate_steps"] == 1
    assert [d["model"][k] for k in ("length_mm", "width_mm", "height_mm")] == pytest.approx([440, 200, 100], abs=1)
    d = client.patch(f"/api/seller/products/{pid}", json={"finish": "glossy"}).json()
    assert d["model"]["length_mm"] == pytest.approx(440, abs=1) and d["status"] == "needs_action"


def test_a_live_listing_stays_live_when_its_size_is_edited(client):
    pid = new_listing(client)["id"]
    upload(client, pid, glb(0.4, 0.1, 0.2))
    assert client.post(f"/api/seller/products/{pid}/publish").status_code == 200
    d = client.patch(f"/api/seller/products/{pid}", json={"length_mm": 480}).json()
    assert d["status"] == "live" and d["badge"] == "stated"  # no longer "verified": the scan says 40 cm
    assert client.get(f"/api/products/{pid}").json()["badge_info"]["short"].startswith("The seller's 3D scan")


@pytest.mark.parametrize("data,words", [
    (b"not a model", "not a 3D scan"),
    (glb(0.005, 0.004, 0.003), "only"),
    (glb(6, 1, 1), "bigger than one product"),
])
def test_files_that_are_not_one_product_are_refused(client, data, words):
    pid = new_listing(client)["id"]
    r = upload(client, pid, data)
    assert r.status_code == 422 and words in r.json()["detail"]
    assert client.get(f"/api/seller/products/{pid}").json()["model"] is None


def test_a_file_over_the_limit_is_refused(client, monkeypatch):
    monkeypatch.setattr(scan, "MAX_BYTES", 500)
    pid = new_listing(client)["id"]
    assert upload(client, pid, glb(0.4, 0.1, 0.2)).status_code == 413


def test_no_scan_while_photos_are_being_generated(client):
    pid = new_listing(client)["id"]
    add_photos(client, pid)
    assert client.post(f"/api/seller/products/{pid}/generate").status_code == 200
    assert upload(client, pid, glb(0.4, 0.1, 0.2)).status_code == 409


def test_scan_size_needs_a_scan(client):
    assert client.post("/api/seller/products", json={"title": "Lamp", "length_mm": 1, "width_mm": 1, "height_mm": 1,
                                                     "size_source": "scan"}).status_code == 422
    pid = new_listing(client)["id"]
    r = client.patch(f"/api/seller/products/{pid}", json={"length_mm": 400, "width_mm": 200, "height_mm": 100,
                                                          "size_source": "scan"})
    assert r.status_code == 422


def test_reading_takes_a_textured_scene():
    """A phone scan is a scene with a textured part; it is read as one mesh."""
    m = trimesh.creation.box(extents=(0.3, 0.2, 0.1))
    m.visual = trimesh.visual.TextureVisuals(uv=np.random.rand(len(m.vertices), 2),
                                             image=Image.new("RGB", (8, 8), (200, 50, 50)))
    data = trimesh.Scene(m).export(file_type="glb")
    got = scan.read(data)
    assert len(got.faces) == 12 and scan.size_mm(got) == pytest.approx([300, 100, 200], abs=1)


def test_a_new_scan_on_a_live_listing_waits_for_publish(client):
    pid = new_listing(client)["id"]
    upload(client, pid, glb(0.4, 0.1, 0.2))
    client.post(f"/api/seller/products/{pid}/orient", json={"steps": 1})
    assert client.post(f"/api/seller/products/{pid}/publish").status_code == 200
    d = upload(client, pid, glb(0.44, 0.1, 0.2)).json()  # differs: flagged, off the shop
    assert d["status"] == "needs_action" and d["rotate_steps"] == 0
    assert client.get(f"/api/products/{pid}").status_code == 404
    d = upload(client, pid, glb(0.4, 0.1, 0.2)).json()  # matches again: back to review, not straight to buyers
    assert d["status"] == "review" and d["badge"] == "verified"



# ------------------------------------------------------------------------------------------------ edits of a scan

def scan_job(pid):
    from sqlmodel import Session, select
    from app.db import engine
    from app.models import Job
    with Session(engine()) as s:
        return s.exec(select(Job).where(Job.product_id == pid, Job.kind == "scan")).one()


def keep_edit_of_scan(pid, mesh: trimesh.Trimesh):
    """A refine edit of the scan (kind "edit", made from it), kept by the seller, as refine.keep_version does."""
    from sqlmodel import Session
    from app import refine, storage
    from app.db import engine
    from app.models import Job, Product
    with Session(engine()) as s:
        parent = s.get(Job, scan_job(pid).id)
        job = Job(product_id=pid, kind="edit", parent_job_id=parent.id, state="uploaded",
                  metrics_json=parent.metrics_json, edit_json='{"op": "delete_region", "by": "seller"}')
        s.add(job); s.commit(); s.refresh(job)
        rel = f"{storage.product_dir(pid)}/jobs/{job.id}/raw.glb"
        storage.abs_path(rel).parent.mkdir(parents=True, exist_ok=True)
        mesh.export(storage.abs_path(rel))
        job.raw_path = rel
        s.add(job); s.commit()
        refine.keep_version(s, s.get(Product, pid), job, "Kept by the seller.")


def test_a_kept_edit_of_a_scan_keeps_its_own_size_and_the_scan_check(client):
    pid = new_listing(client)["id"]  # typed 400 x 200 x 100
    upload(client, pid, glb(0.44, 0.1, 0.2))  # 10% longer: flagged
    keep_edit_of_scan(pid, trimesh.creation.box(extents=(0.44, 0.095, 0.2)))  # a sliver off the bottom
    d = client.get(f"/api/seller/products/{pid}").json()
    # still a scan: built at its own size (not stretched to 400 mm), still flagged, still not publishable
    assert d["model"]["length_mm"] == pytest.approx(440, abs=1) and d["model"]["height_mm"] == pytest.approx(95, abs=1)
    assert d["scan"]["match"] is False and d["scan"]["scan_mm"] == pytest.approx([440, 200, 95], abs=1)
    assert d["status"] == "needs_action" and d["qa"]["decision"] == "flag" and d["badge"] == "stated"
    assert client.post(f"/api/seller/products/{pid}/publish").status_code == 409

    d = client.post(f"/api/seller/products/{pid}/orient", json={"steps": 1}).json()  # rebuilds keep it too
    assert d["model"]["length_mm"] == pytest.approx(440, abs=1)


def test_the_refine_chat_will_not_repaint_or_rebuild_a_scan(client):
    pid = new_listing(client)["id"]
    upload(client, pid, glb(0.402, 0.1, 0.2))
    r = client.post(f"/api/seller/products/{pid}/refine", data={"message": "Make the whole thing darker"})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["tool"] == "retexture" and out["job_id"] is None and "scan of the real product" in out["reply"]
    assert client.post("/api/worker/claim", headers={"Authorization": "Bearer test-token"}).status_code == 204
    assert out["versions"][0]["label"] == "From your 3D scan"


# ------------------------------------------------------------------------------------------------ refine chat on a scan

def chat(client, pid, message):
    r = client.post(f"/api/seller/products/{pid}/refine", data={"message": message})
    assert r.status_code == 200, r.text
    return r.json()


def test_cleanup_tools_work_on_a_scan_with_no_photos(client):
    pid = new_listing(client)["id"]
    product = trimesh.creation.box(extents=(0.402, 0.1, 0.2)).subdivide().subdivide().subdivide()  # a scan has many faces
    speck = trimesh.creation.box(extents=(0.01, 0.01, 0.01))
    speck.apply_translation((0.3, 0.0, 0.0))  # a loose piece floating beside the product, as scans pick up
    upload(client, pid, trimesh.util.concatenate([product, speck]).export(file_type="glb"))
    out = chat(client, pid, "Remove the loose pieces")
    assert out["tool"] == "remove_floaters" and out["ok"] and out["job_id"], out["reply"]
    assert "Loose pieces removed" in [v["label"] for v in out["versions"]]


def fake_codex(make):
    """Stands in for `codex exec`: writes edit.py and out.glb made by `make(source mesh)`."""
    def run(work, prompt, log, timeout, job_id=None):
        assert "LiDAR" in prompt and "Never scale the model" in prompt
        src = scan.read((work / "source.glb").read_bytes())
        (work / "edit.py").write_text("# the script Codex wrote\n")
        make(src).export(work / "out.glb")
        log.write_text("codex done\n")
        return 0
    return run


def test_a_free_form_fix_on_a_scan_runs_codex_on_this_computer(client, monkeypatch):
    from app import codex_local
    monkeypatch.setattr(codex_local, "RUN_IN_THREAD", False)
    # Codex cuts the 10 mm slice of table off the bottom: the scan gets shorter, never bigger
    monkeypatch.setattr(codex_local, "run_codex", fake_codex(lambda m: trimesh.creation.box(extents=(0.402, 0.09, 0.2))))
    pid = new_listing(client)["id"]  # typed 400 x 200 x 100
    upload(client, pid, glb(0.402, 0.1, 0.2))
    out = chat(client, pid, "Cut off the bit of table stuck under it")
    assert out["tool"] == "codex_edit" and out["job_id"], out["reply"]
    assert client.post("/api/worker/claim", headers={"Authorization": "Bearer test-token"}).status_code == 204
    state = client.get(f"/api/seller/products/{pid}/refine").json()
    codex = [v for v in state["versions"] if v["kind"] == "codex_edit"]
    assert codex and codex[0]["label"] == "Changed by Codex" and codex[0]["script_url"]
    assert any("Ready (Changed by Codex)" in t["text"] for t in state["turns"] if t["role"] == "agent")
    assert state["status"] == "review"  # a proposal: the listing keeps its model until the seller keeps it

    r = client.post(f"/api/seller/products/{pid}/versions/{out['job_id']}/use")
    assert r.status_code == 200, r.text
    d = client.get(f"/api/seller/products/{pid}").json()
    assert d["model"]["height_mm"] == pytest.approx(90, abs=1)  # built at its own size, not stretched back
    assert d["scan"]["scan_mm"] == pytest.approx([402, 200, 90], abs=1)
    assert d["status"] == "needs_action" and d["scan"]["match"] is False  # 90 vs 100 typed: the size check reopens


def test_codex_may_not_make_a_scan_bigger(client, monkeypatch):
    from app import codex_local
    monkeypatch.setattr(codex_local, "RUN_IN_THREAD", False)
    monkeypatch.setattr(codex_local, "run_codex", fake_codex(lambda m: m.apply_scale(1.1) or m))
    pid = new_listing(client)["id"]
    upload(client, pid, glb(0.402, 0.1, 0.2))
    out = chat(client, pid, "Straighten the edge of the lid")
    assert out["tool"] == "codex_edit"
    state = client.get(f"/api/seller/products/{pid}/refine").json()
    assert not [v for v in state["versions"] if v["kind"] == "codex_edit"]
    assert any("bigger" in t["text"] for t in state["turns"] if t["role"] == "agent")
    assert state["status"] == "review"  # the listing is back as it was


def test_a_codex_edit_cut_off_by_a_restart_is_failed_not_left_running(client):
    from datetime import timedelta
    from sqlmodel import Session
    from app import jobs
    from app.db import engine
    from app.models import Job
    pid = new_listing(client)["id"]
    upload(client, pid, glb(0.402, 0.1, 0.2))
    with Session(engine()) as s:
        job = Job(product_id=pid, kind="codex_edit", state="codex", heartbeat_at=jobs.now() - timedelta(minutes=10),
                  parent_job_id=scan_job(pid).id, edit_json='{"by": "seller", "status_before": "review"}')
        s.add(job); s.commit(); s.refresh(job)
        jobs.requeue_stale(s)
        s.refresh(job)
        assert job.state == "failed" and "restarted" in job.error


def test_a_scan_that_differs_cannot_be_published_again_after_going_offline(client):
    pid = new_listing(client)["id"]
    upload(client, pid, glb(0.4, 0.1, 0.2))
    assert client.post(f"/api/seller/products/{pid}/publish").status_code == 200
    client.patch(f"/api/seller/products/{pid}", json={"length_mm": 480})  # stays live, badge "stated" (as designed)
    assert client.post(f"/api/seller/products/{pid}/unpublish").status_code == 200
    r = client.post(f"/api/seller/products/{pid}/publish")
    assert r.status_code == 409 and "differ" in r.json()["detail"]


def test_cancelling_a_codex_edit_keeps_the_flag_and_drops_its_result(client, monkeypatch):
    from sqlmodel import Session
    from app import codex_local, jobs
    from app.db import engine
    from app.models import Product
    pid = new_listing(client)["id"]
    upload(client, pid, glb(0.44, 0.1, 0.2))  # 10% longer: flagged, needs_action
    with Session(engine()) as s:
        p = s.get(Product, pid)
        job = jobs.create_job(s, p, kind="codex_edit", parent=scan_job(pid), state="codex",
                              edit_info={"by": "seller", "status_before": "needs_action", "seller_words": "x"})
        job_id = job.id
    assert client.get(f"/api/seller/products/{pid}").json()["status"] == "generating"
    d = client.post(f"/api/seller/products/{pid}/cancel").json()
    assert d["status"] == "needs_action" and d["qa"]["decision"] == "flag"
    assert client.post(f"/api/seller/products/{pid}/publish").status_code == 409
    # the Codex run that was under way finishes after the cancel: its result is dropped, not offered
    monkeypatch.setattr(codex_local, "run_codex", fake_codex(lambda m: m))
    codex_local.run(job_id)
    state = client.get(f"/api/seller/products/{pid}/refine").json()
    assert not [v for v in state["versions"] if v["kind"] == "codex_edit"]
    assert state["status"] == "needs_action"


def test_codex_gets_no_backend_keys(monkeypatch, tmp_path):
    from app import codex_local
    seen = {}

    class Proc:
        pid = 0
        def wait(self, timeout=None):
            return 0

    def popen(cmd, env, **kw):
        seen.update(env)
        return Proc()

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("WORKER_TOKEN", "secret")
    monkeypatch.setattr(codex_local.subprocess, "Popen", popen)
    assert codex_local.run_codex(tmp_path, "prompt", tmp_path / "log", 5) == 0
    assert "OPENAI_API_KEY" not in seen and "WORKER_TOKEN" not in seen and "PATH" in seen
