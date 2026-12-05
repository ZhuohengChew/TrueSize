from sqlmodel import Session

from app import storage
from app.db import engine
from app.geometry.true_size import true_size
from app.models import ModelAsset, Photo, Product, QAReport


def add_product(box_glb, title="Oak side table", category="Furniture", status="live", stated=(400, 200, 100)):
    with Session(engine()) as s:
        p = Product(title=title, category=category, price=120, status=status, badge="corrected",
                    length_mm=stated[0], width_mm=stated[1], height_mm=stated[2])
        s.add(p); s.commit(); s.refresh(p)
        rel = f"{storage.product_dir(p.id)}/model.glb"
        rep = true_size(box_glb(2, 1, 4), storage.abs_path(rel), stated)
        L, W, H = rep.final_mm
        s.add(ModelAsset(product_id=p.id, glb_path=rel, length_mm=L, width_mm=W, height_mm=H))
        s.add(QAReport(product_id=p.id, wl_error=rep.wl_error, hl_error=rep.hl_error, summary="ok"))
        for view in ("back", "front"):
            s.add(Photo(product_id=p.id, view=view, path=f"x/{view}.jpg"))
        s.commit()
        return p.id


def test_status(client):
    r = client.get("/api/status").json()
    assert r["ok"] and r["agent_mode"] == "mock" and r["worker_online"] is False and r["products_live"] == 0


def test_catalogue_lists_only_live_products(client, box_glb):
    add_product(box_glb, "Oak side table")
    add_product(box_glb, "Hidden draft", status="draft")
    items = client.get("/api/products").json()["items"]
    assert [i["title"] for i in items] == ["Oak side table"]
    assert items[0]["has_3d"] is True and items[0]["size_mm"] == [400.0, 200.0, 100.0]


def test_search_and_category_filter(client, box_glb):
    add_product(box_glb, "Oak side table", "Furniture")
    add_product(box_glb, "Ceramic vase", "Home Decor")
    assert [i["title"] for i in client.get("/api/products?q=VASE").json()["items"]] == ["Ceramic vase"]
    assert [i["title"] for i in client.get("/api/products?q=side oak").json()["items"]] == ["Oak side table"]
    assert [i["title"] for i in client.get("/api/products?category=Furniture").json()["items"]] == ["Oak side table"]
    assert client.get("/api/products?q=sofa").json()["items"] == []
    cats = {c["name"]: c["count"] for c in client.get("/api/categories").json()["items"]}
    assert cats["Furniture"] == 1 and cats["Home Decor"] == 1 and cats["Lighting"] == 0


def test_product_page_data(client, box_glb):
    pid = add_product(box_glb)
    r = client.get(f"/api/products/{pid}").json()
    assert r["model"]["glb_url"] == f"/files/products/{pid}/model.glb"
    assert (r["model"]["length_mm"], r["model"]["width_mm"], r["model"]["height_mm"]) == (400.0, 200.0, 100.0)
    assert r["badge"] == "corrected" and r["badge_info"]["label"] == "Size corrected"
    assert [p["view"] for p in r["photos"]] == ["front", "back"]  # fixed view order
    assert r["qa"]["tolerance"] == 0.10


def test_model_file_is_served_with_the_ar_type(client, box_glb):
    pid = add_product(box_glb)
    r = client.get(f"/files/products/{pid}/model.glb")
    assert r.status_code == 200 and r.headers["content-type"] == "model/gltf-binary"


def test_draft_and_missing_products_are_not_public(client, box_glb):
    pid = add_product(box_glb, status="draft")
    assert client.get(f"/api/products/{pid}").status_code == 404
    assert client.get("/api/products/999").status_code == 404


def test_seller_sees_every_status(client, box_glb):
    add_product(box_glb, "Live one")
    add_product(box_glb, "Draft one", status="draft")
    items = client.get("/api/seller/products").json()["items"]
    assert {i["title"]: i["status"] for i in items} == {"Live one": "live", "Draft one": "draft"}
    assert all(i["has_3d"] for i in items)
