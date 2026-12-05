"""Load the pre-generated demo listings. Safe to run again: existing demo listings are rebuilt.

Run from api/:  .venv\\Scripts\\python -m seed.seed
Generated assets go through the usual true-size step. Authored assets already at real size keep their GLB.
"""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

from sqlmodel import Session, col, select

from PIL import Image

from app import config, jobs, storage, variants
from app.db import engine, init_db
from app.geometry.true_size import TrueSizeReport, badge_for, measure_mm
from app.models import AgentEvent, Job, ModelAsset, Photo, Product, QAReport, Variant

VIEWS = ["front", "left", "back", "right", "top", "bottom"]


def seed_one(s: Session, spec: dict, *, if_missing: bool = False) -> Product:
    src = config.SEED_DIR / spec["key"]
    # a renamed demo listing lists its earlier titles, so reseeding replaces it instead of adding a second one
    titles = [spec["title"], *spec.get("old_titles", [])]
    old = s.exec(select(Product).where(col(Product.title).in_(titles))).first()
    if old and if_missing:
        return old
    stated = spec.get("stated_mm")
    measured = measure_mm(src / "raw.glb") if spec.get("glb_already_sized") else None
    if measured is not None and measured != stated:
        raise ValueError(f"Authored GLB dimensions {measured} do not match the demo listing: {src}")
    keep_id = old.id if old else None  # reseeding keeps the listing's link
    if old:
        for table in (ModelAsset, Photo, QAReport, AgentEvent, Job, Variant):
            for row in s.exec(select(table).where(table.product_id == old.id)):
                s.delete(row)
        s.commit()
        s.delete(old)
        s.commit()
        shutil.rmtree(storage.abs_path(storage.product_dir(keep_id)), ignore_errors=True)

    p = Product(
        id=keep_id, title=spec["title"], category=spec["category"], price=spec["price"], description=spec["description"],
        stock=spec.get("stock", 1), sold=spec.get("sold", 0), finish=spec.get("finish", "matte"),
        length_mm=stated[0] if stated else None, width_mm=stated[1] if stated else None,
        height_mm=stated[2] if stated else None, size_source="typed" if stated else "none", status="live",
        colour_name=spec.get("colour_name"), colour_hex=spec.get("colour_hex"), credit=spec.get("credit"),
    )
    s.add(p); s.commit(); s.refresh(p)
    d = storage.product_dir(p.id)

    rep, iou = finished_job(s, p, src, measured=measured)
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


def finished_job(s: Session, p: Product, src: Path, variant: Variant | None = None, *, measured: list[float] | None = None):
    """Store a finished job and publish its measured model. Authored GLBs can preserve their original materials."""
    d = storage.product_dir(p.id)
    mfile = src / "metrics.json"
    metrics = json.loads(mfile.read_text()) if mfile.exists() else {}
    iou = jobs.mean_iou(metrics)
    job = Job(product_id=p.id, variant_id=variant.id if variant else None, state="ready", progress=100,
              metrics_json=json.dumps(metrics))
    s.add(job); s.commit(); s.refresh(job)
    job.raw_path = storage.copy_in(src / "raw.glb", f"{d}/jobs/{job.id}/raw.glb")
    for cut in sorted((src / "cutouts").glob("*.png")):
        storage.copy_in(cut, f"{d}/jobs/{job.id}/cutouts/{cut.name}")
    for r in sorted((src / "renders").glob("*.jpg")):
        storage.copy_in(r, f"{d}/jobs/{job.id}/renders/{r.name}")
    s.add(job)
    if measured is not None:
        # Re-exporting as one mesh would discard the separate emissive bulb that AR controls.
        rep = TrueSizeReport(measured, None, None, None, measured)
        glb = storage.copy_in(src / "raw.glb", f"{d}/model_{job.id}_{time.time_ns() // 1000}.glb")
        ios_model = src / "model.usdz"
        usdz = storage.copy_in(ios_model, Path(glb).with_suffix(".usdz").as_posix()) if ios_model.is_file() else None
        length, width, height = measured
        s.add(ModelAsset(product_id=p.id, job_id=job.id, variant_id=job.variant_id, glb_path=glb, usdz_path=usdz,
                         length_mm=length, width_mm=width, height_mm=height))
        target = variant or p
        target.badge = badge_for(rep, iou, config.VERIFIED_MIN_IOU)
        s.add(target)
        summary = "Dimensions measured from the supplied GLB. This demo has no seller photos to score."
    else:
        rep = jobs.build_model(s, p, job)
        summary = jobs.qa_summary(rep, iou, (variant or p).badge)
    s.add(QAReport(job_id=job.id, product_id=p.id, variant_id=job.variant_id, wl_error=rep.wl_error,
                   hl_error=rep.hl_error, mean_iou=iou, decision="publish",
                   summary=summary))
    s.commit()
    return rep, iou


def main():
    specs = json.loads((config.SEED_DIR / "seed.json").read_text(encoding="utf-8"))["products"]
    parser = argparse.ArgumentParser(description="Seed demo listings into the shop.")
    parser.add_argument("--only", choices=[spec["key"] for spec in specs], help="Seed just this listing.")
    parser.add_argument("--if-missing", action="store_true", help="Keep existing listings and their edits.")
    args = parser.parse_args()
    init_db()
    with Session(engine()) as s:
        print("Seeding demo listings:")
        for spec in specs:
            if args.only and spec["key"] != args.only:
                continue
            if not (config.SEED_DIR / spec["key"] / "raw.glb").exists():
                print(f"  skipped {spec['key']}: no raw.glb", file=sys.stderr)
                continue
            seed_one(s, spec, if_missing=args.if_missing)


if __name__ == "__main__":
    main()
