"""Load the pre-generated demo listings. Safe to run again: existing demo listings are rebuilt.

Run from api/:  .venv\\Scripts\\python -m seed.seed
Each listing goes through the same true-size step as a real job: raw.glb -> checked and scaled model.glb.
"""
import json
import shutil
import sys
from pathlib import Path

from sqlmodel import Session, col, select

from PIL import Image

from app import config, jobs, storage, variants
from app.db import engine, init_db
from app.models import AgentEvent, Job, ModelAsset, Photo, Product, QAReport, Variant

VIEWS = ["front", "left", "back", "right", "top", "bottom"]


def seed_one(s: Session, spec: dict) -> Product:
    src = config.SEED_DIR / spec["key"]
    # a renamed demo listing lists its earlier titles, so reseeding replaces it instead of adding a second one
    titles = [spec["title"], *spec.get("old_titles", [])]
    old = s.exec(select(Product).where(col(Product.title).in_(titles))).first()
    keep_id = old.id if old else None  # reseeding keeps the listing's link
    if old:
        for table in (ModelAsset, Photo, QAReport, AgentEvent, Job, Variant):
            for row in s.exec(select(table).where(table.product_id == old.id)):
                s.delete(row)
        s.commit()
        s.delete(old)
        s.commit()
        shutil.rmtree(storage.abs_path(storage.product_dir(keep_id)), ignore_errors=True)

    stated = spec.get("stated_mm")
    p = Product(
        id=keep_id, title=spec["title"], category=spec["category"], price=spec["price"], description=spec["description"],
        stock=spec.get("stock", 1), sold=spec.get("sold", 0), finish=spec.get("finish", "matte"),
        length_mm=stated[0] if stated else None, width_mm=stated[1] if stated else None,
        height_mm=stated[2] if stated else None, size_source="typed" if stated else "none", status="live",
        colour_name=spec.get("colour_name"), colour_hex=spec.get("colour_hex"), credit=spec.get("credit"),
    )
    s.add(p); s.commit(); s.refresh(p)
    d = storage.product_dir(p.id)

    rep, iou = finished_job(s, p, src)
    L, W, H = rep.final_mm
    for view in VIEWS:
        f = src / "photos" / f"{view}.jpg"
        if f.exists():
            rel = storage.save_photo(f, f"{d}/photos/{view}.jpg")
            thumb = storage.make_thumb(rel, f"{d}/photos/{view}_thumb.jpg")
            s.add(Photo(product_id=p.id, view=view, path=rel, thumb_path=thumb))
    front = src / "cutouts" / "front.png"
    if not front.exists():  # a listing with no photos can give a cut-out cover of the model instead
        front = src / "cover.png"
    if front.exists():
        p.cover_path = storage.make_cover(front, f"{d}/cover.jpg")
    s.add(p); s.commit(); s.refresh(p)
    print(f"  {p.id}: {p.title[:48]:48}  {L} x {W} x {H} mm  badge={p.badge}")

    # colour variants: each has its own photos and generator output in <key>/colours/<colour key>/
    for c in spec.get("colours", []):
        csrc = src / "colours" / c["key"]
        v = variants.add_colour(s, p, c["name"], c.get("hex"))
        for view in VIEWS:
            f = csrc / "photos" / f"{view}.jpg"
            if f.exists():
                variants.save_photo(s, p, view, Image.open(f), v)
        rep, _ = finished_job(s, p, csrc, v)
        v.status = "ready"
        s.add(v); s.commit()
        print(f"      colour {v.name:12} badge={v.badge}")
    return p


def finished_job(s: Session, p: Product, src: Path, variant: Variant | None = None):
    """Same path a real job takes: a finished job holding the generator's raw output, then the true-size step
    (which also matches the texture colour to the cut-outs). metrics.json and renders/ were produced by
    worker/stage_render.py on this model and these cut-outs."""
    d = storage.product_dir(p.id)
    mfile = src / "metrics.json"
    metrics = json.loads(mfile.read_text()) if mfile.exists() else {}
    job = Job(product_id=p.id, variant_id=variant.id if variant else None, state="ready", progress=100,
              metrics_json=json.dumps(metrics))
    s.add(job); s.commit(); s.refresh(job)
    job.raw_path = storage.copy_in(src / "raw.glb", f"{d}/jobs/{job.id}/raw.glb")
    for cut in sorted((src / "cutouts").glob("*.png")):
        storage.copy_in(cut, f"{d}/jobs/{job.id}/cutouts/{cut.name}")
    for r in sorted((src / "renders").glob("*.jpg")):
        storage.copy_in(r, f"{d}/jobs/{job.id}/renders/{r.name}")
    s.add(job)
    rep = jobs.build_model(s, p, job)
    iou = jobs.mean_iou(metrics)
    s.add(QAReport(job_id=job.id, product_id=p.id, variant_id=job.variant_id, wl_error=rep.wl_error,
                   hl_error=rep.hl_error, mean_iou=iou, decision="publish",
                   summary=jobs.qa_summary(rep, iou, (variant or p).badge)))
    s.commit()
    return rep, iou


def main():
    init_db()
    specs = json.loads((config.SEED_DIR / "seed.json").read_text(encoding="utf-8"))["products"]
    with Session(engine()) as s:
        print("Seeding demo listings:")
        for spec in specs:
            if not (config.SEED_DIR / spec["key"] / "raw.glb").exists():
                print(f"  skipped {spec['key']}: no raw.glb", file=sys.stderr)
                continue
            seed_one(s, spec)


if __name__ == "__main__":
    main()
