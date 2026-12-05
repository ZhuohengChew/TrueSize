"""The demo listings in api/seed/ load on a fresh machine, colours included, and reseeding replaces them."""
import json

from sqlmodel import Session, select

from app import config
from app.db import engine
from app.models import ModelAsset, Product, Variant
from seed import seed


def spec(key):
    return next(x for x in json.loads((config.SEED_DIR / "seed.json").read_text(encoding="utf-8"))["products"]
                if x["key"] == key)


def test_ottoman_seeds_with_its_colours_and_reseeds_cleanly(client):
    for _ in range(2):  # the second run must replace, not duplicate
        with Session(engine()) as s:
            seed.seed_one(s, spec("ottoman"))
    with Session(engine()) as s:
        [p] = s.exec(select(Product)).all()
        colours = s.exec(select(Variant)).all()
        assert p.colour_name == "Tan" and p.credit.startswith("Amazon Berkeley Objects")
        assert [(v.name, v.status) for v in colours] == [("Grey", "ready"), ("Light Blue", "ready")]
        assert len(s.exec(select(ModelAsset)).all()) == 3
    shown = client.get(f"/api/products/{p.id}").json()
    assert [v["name"] for v in shown["variants"]] == ["Grey", "Light Blue"]
    assert all(len(v["photos"]) == 4 and v["model"] for v in shown["variants"])


def test_a_renamed_demo_listing_replaces_its_old_title(client):
    """The ottoman's title dropped Amazon's brand name; a machine seeded before that must not end with two."""
    old = {**spec("ottoman"), "title": spec("ottoman")["old_titles"][0]}
    with Session(engine()) as s:
        first = seed.seed_one(s, old).id
        again = seed.seed_one(s, spec("ottoman")).id
    with Session(engine()) as s:
        assert [(p.id, p.title) for p in s.exec(select(Product)).all()] == [(first, spec("ottoman")["title"])]
    assert again == first and "Stone & Beam" not in spec("ottoman")["title"]


def test_a_listing_without_photos_takes_its_cover_from_cover_png(client):
    """The Xbox controller came as a model only: no photos, so the shop card uses seed/xbox/cover.png."""
    with Session(engine()) as s:
        p = seed.seed_one(s, spec("xbox"))
    shown = client.get(f"/api/products/{p.id}").json()
    assert shown["cover_url"] and shown["model"]
    assert shown["stated_mm"] == [153.0, 102.0, 61.0]
