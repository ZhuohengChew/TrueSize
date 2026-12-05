"""The QA agent's texture fixes (docs/02, section 5.2): the shape is kept, the texture is brought closer to the
photos, every version is checked by code, and the run stops when the score stops improving."""
import io
import json

import numpy as np
import trimesh
from PIL import Image
from sqlmodel import Session, select

from app import config
from app.agents import qa_agent
from app.db import engine
from app.models import Job
from test_edit_ops import cutouts_from, fine_box
from test_qa_agent import evidence
from test_seller_flow import TOKEN, add_photos, new_listing

SIDES = ("front", "left", "back", "right")


def png(a: np.ndarray) -> bytes:
    b = io.BytesIO()
    Image.fromarray(a).save(b, "PNG")
    return b.getvalue()


def atlas(m: trimesh.Trimesh, paint, size=1024) -> trimesh.Trimesh:
    """Give every triangle its own cell of the texture (like a generator's UV atlas) and paint each texel with
    `paint(xyz) -> rgb` at the 3D point it covers, so a pattern is the same from every view."""
    n = len(m.faces)
    cols = int(np.ceil(np.sqrt(n)))
    cell = 1.0 / cols
    verts = m.vertices[m.faces].reshape(-1, 3)
    faces = np.arange(n * 3).reshape(-1, 3)
    corner = np.array([[0.1, 0.1], [0.9, 0.1], [0.1, 0.9]])
    i = np.arange(n)
    origin = np.c_[i % cols, i // cols] * cell
    uv = (origin[:, None, :] + corner[None] * cell).reshape(-1, 2)
    tex = np.zeros((size, size, 3), np.uint8)
    yy, xx = np.mgrid[0:size, 0:size]
    u, v = (xx + 0.5) / size, 1 - (yy + 0.5) / size
    ci, cj = np.minimum((u / cell).astype(int), cols - 1), np.minimum((v / cell).astype(int), cols - 1)
    f = cj * cols + ci
    ok = f < n
    lu, lv = (u - ci * cell) / cell, (v - cj * cell) / cell
    a_, b_ = (lu - 0.1) / 0.8, (lv - 0.1) / 0.8  # barycentric over the cell's right triangle
    tri = m.vertices[m.faces[np.where(ok, f, 0)]]
    xyz = tri[..., 0, :] + a_[..., None] * (tri[..., 1, :] - tri[..., 0, :]) + b_[..., None] * (tri[..., 2, :] - tri[..., 0, :])
    tex[ok] = paint(xyz[ok])
    mat = trimesh.visual.material.PBRMaterial(baseColorTexture=Image.fromarray(tex))
    return trimesh.Trimesh(verts, faces, visual=trimesh.visual.TextureVisuals(uv=uv, material=mat), process=False)


def stripes(xyz):
    """The real product: fine dark ribs (like a grip pattern) about 20 mm apart along its length. Fine detail is
    what project_photos copies; broad light and dark areas are left to the model, because in a photo they are
    mostly the room's lighting."""
    out = np.tile(np.array([170, 150, 130], np.uint8), (len(xyz), 1))
    out[(xyz[:, 2] / 0.2) % 1.0 < 0.35] = (60, 50, 45)
    return out


def plain(xyz):
    return np.tile(np.array([125, 110, 100], np.uint8), (len(xyz), 1))


def test_rule_tries_projection_then_repaint_when_only_the_colours_are_off():
    ev = evidence(colour={v: 0.12 for v in SIDES})
    d = qa_agent.decide(ev)
    assert d.tool == "project_photos" and d.views == list(SIDES)
    ev = evidence(colour={v: 0.12 for v in SIDES}, fixes_tried=["project_photos"])
    assert qa_agent.decide(ev).tool == "retexture"
    ev = evidence(colour={v: 0.12 for v in SIDES}, fixes_tried=["project_photos", "retexture"])
    assert qa_agent.decide(ev).tool == "publish"
    assert qa_agent.decide(evidence(colour={v: 0.03 for v in SIDES})).tool == "publish"  # colours are fine


def test_texture_fixes_need_attempts_and_good_views():
    ev = evidence(colour={v: 0.12 for v in SIDES}, regenerations_left=0)
    assert qa_agent.decide(ev).tool == "publish"
    ev = evidence(colour={v: 0.12 for v in SIDES}, iou={v: 0.7 for v in SIDES}, mean_iou=0.7)
    assert qa_agent.decide(ev).tool != "project_photos"  # no view matches well enough to copy from


def test_guard_cleans_a_gpt_texture_proposal():
    ev = evidence(colour={v: 0.12 for v in SIDES})
    d = qa_agent.guard(qa_agent.Decision("tint_region", "Left side too dark", view="left",
                                         region=[-0.2, 0.1, 0.6, 1.4], colour=[300, 20, 20]), ev)
    assert d.tool == "tint_region" and d.region == [0.0, 0.1, 0.6, 1.0] and d.colour == [255.0, 20.0, 20.0]
    d = qa_agent.guard(qa_agent.Decision("tint_region", "x", view="top", region=[0, 0, 1, 1]), ev)
    assert d.source == "rules" and "photo the seller gave" in d.note
    d = qa_agent.guard(qa_agent.Decision("project_photos", "x", views=["front", "top"]), ev)
    assert d.views == ["front"]
    d = qa_agent.guard(qa_agent.Decision("retexture", "x"), evidence(colour={}, fixes_tried=["retexture"]))
    assert d.tool != "retexture" and "already tried" in d.note


def test_a_blurry_texture_is_fixed_from_the_photos_and_the_shape_is_kept(client, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "WORKER_TOKEN", "test-token")
    pid = new_listing(client)["id"]  # 400 x 200 x 100 mm
    add_photos(client, pid)
    client.post(f"/api/seller/products/{pid}/generate")
    job = client.post("/api/worker/claim", headers=TOKEN).json()

    shape = fine_box((2.0, 1.0, 4.0), subdiv=3)
    truth = atlas(shape, stripes)
    generated = atlas(shape, plain)  # right shape, stripes lost
    raw = tmp_path / "raw.glb"
    generated.export(raw)
    cut = cutouts_from(truth, stated=(400, 200, 100))
    files = [("raw", ("raw.glb", raw.read_bytes(), "model/gltf-binary"))]
    files += [("cutouts", (f"{v}.png", png(cut[v]), "image/png")) for v in SIDES]
    metrics = {"iou": {v: 0.95 for v in SIDES}}
    r = client.post(f"/api/worker/jobs/{job['job_id']}/result", headers=TOKEN, data={"metrics": json.dumps(metrics)},
                    files=files)
    assert r.status_code == 200, r.text

    events = [e["decision"] for e in client.get(f"/api/seller/products/{pid}/timeline").json()["items"]]
    assert any(e.startswith("QA agent") or "Copy detail from the photos" in e for e in events), events
    assert any(e.startswith("Texture fixed, shape kept") for e in events), events
    with Session(engine()) as s:
        jobs = s.exec(select(Job).where(Job.product_id == pid).order_by(Job.id)).all()
        edited = [j for j in jobs if j.kind == "edit"]
        assert edited and edited[0].parent_job_id == job["job_id"]
        # the texture moved toward the real product's (same shape and atlas, so texel for texel). Rendered scores
        # are too coarse for thin ribs: a one-pixel shift reads as worse, so the texture itself is compared
        from app import config as cfg
        from app.geometry import edit_ops as E, scoring as S
        real = np.asarray(E.texture_of(truth)).astype(float)
        err = lambda j: np.abs(np.asarray(E.texture_of(S.load_mesh(cfg.FILES_DIR / j.raw_path))).astype(float) - real).mean()
        assert err(edited[0]) < 0.97 * err(jobs[0])
    # still not close enough: the QA agent asks the worker to paint the kept shape again
    again = client.post("/api/worker/claim", headers=TOKEN).json()
    assert again["kind"] == "retexture" and again["source_url"].endswith(f"/jobs/{edited[0].id}/raw.glb")
    r = client.post(f"/api/worker/jobs/{again['job_id']}/result", headers=TOKEN,
                    data={"metrics": json.dumps(metrics)}, files=files)  # the repaint came out as bad as the first
    assert r.status_code == 200, r.text
    assert client.post("/api/worker/claim", headers=TOKEN).status_code == 204  # both fixes tried: the run ends
    d = client.get(f"/api/seller/products/{pid}").json()
    assert d["status"] == "review"
    assert (d["model"]["length_mm"], d["model"]["width_mm"], d["model"]["height_mm"]) == (400.0, 200.0, 100.0)
    with Session(engine()) as s:
        from app.models import ModelAsset
        shown = s.exec(select(ModelAsset).where(ModelAsset.product_id == pid)).one()
        assert shown.job_id == edited[0].id  # the best-scoring version is the one shown, not the latest
