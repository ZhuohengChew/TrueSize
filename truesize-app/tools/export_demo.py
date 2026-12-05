"""Export the pitcher's real saved results into static files for the /demo walkthrough page.

The demo page plays the seller flow with no backend and no waiting: every 3D build, check and fix it shows was
really run earlier (Colab jobs 90 and 93 of product 33). This script copies those results out and makes them
small enough to open at once:

- the seller's photos and the screenshot she sent in the refine chat
- the model as generated (job 90, facing sideways), after the seller's quarter turn, and after the refine fix
  (job 93, painted again), each built at true size like the backend does and shrunk with gltf-transform (npx)
- the real badge of each stage, from the backend's own rule and scores
- a picture of each model from the side of each photo, drawn from the real triangles (versions.render_views)
- the listing text, size and refine chat, read from the database, in demo.json

Run from truesize-app/ (reads the data folder, never writes to it):
    api\\.venv\\Scripts\\python tools\\export_demo.py --data api\\data
Options: --product 33  --before 90  --after 93  --turn 1  --out web/public/demo/pitcher  --ratio 0.08  --texture 2048
Needs Node (npx downloads @gltf-transform/cli once; nothing is added to the project's dependencies).
"""
import argparse
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))

import numpy as np  # noqa: E402
import trimesh  # noqa: E402

from app import config  # noqa: E402
from app.geometry import scoring  # noqa: E402
from app.geometry.true_size import badge_for, true_size  # noqa: E402
from app.versions import render_views  # noqa: E402

SIDES = ["front", "left", "back", "right"]


def photo_colour(cutouts: dict) -> list[float] | None:
    """The product's median colour over the side cut-outs, as jobs.photo_colour gives true_size."""
    px = [c[c[..., 3] > 127][:, :3] for v, c in cutouts.items() if v in SIDES]
    px = [x for x in px if len(x)]
    return np.median(np.concatenate(px), axis=0).tolist() if px else None


def save_jpg(src: Path, dst: Path, max_side=1200, quality=85):
    im = Image.open(src).convert("RGB")
    im.thumbnail((max_side, max_side))
    im.save(dst, "JPEG", quality=quality)


def shrink_glb(src: Path, dst: Path, ratio: float, texture: int):
    """Fewer triangles and smaller textures, no compression extension, so model-viewer and phones need no decoder."""
    cmd = ["npx", "--yes", "@gltf-transform/cli", "optimize", str(src), str(dst),
           "--compress", "false", "--simplify-ratio", str(ratio), "--simplify-error", "0.0005",
           "--texture-compress", "webp", "--texture-size", str(texture)]
    subprocess.run(cmd, check=True, shell=sys.platform == "win32")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "api" / "data"), help="folder with truesize.db and files/")
    ap.add_argument("--product", type=int, default=33)
    ap.add_argument("--before", type=int, default=90, help="job id of the first model")
    ap.add_argument("--after", type=int, default=93, help="job id of the fixed model")
    ap.add_argument("--out", default=str(ROOT / "web" / "public" / "demo" / "pitcher"))
    ap.add_argument("--ratio", type=float, default=0.08, help="share of triangles to keep")
    ap.add_argument("--texture", type=int, default=2048)
    ap.add_argument("--turn", type=int, default=1, help="quarter turns that make the model face like the photos")
    ap.add_argument("--skip-glb", action="store_true", help="keep the shrunk models already exported")
    a = ap.parse_args()

    data, out = Path(a.data).resolve(), Path(a.out).resolve()
    files = data / "files"
    out.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(f"file:{data / 'truesize.db'}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row

    p = db.execute("select * from product where id=?", (a.product,)).fetchone()
    if p is None:
        sys.exit(f"product {a.product} is not in {data / 'truesize.db'}")
    stated = (p["length_mm"], p["width_mm"], p["height_mm"])

    # photos
    photos = {}
    for r in db.execute("select view, path from photo where product_id=? and variant_id is null", (a.product,)):
        name = "detail.jpg" if r["view"] == "detail" else f"photo_{r['view']}.jpg"
        save_jpg(files / r["path"], out / name)
        photos[r["view"]] = name
    missing = [s for s in SIDES if s not in photos]
    if missing:
        sys.exit(f"missing side photos: {missing}")

    # Three stages, each built and checked the way the backend does it (jobs.build_model):
    #   generated : job `before` as the generator left it, facing sideways
    #   turned    : the same model after the seller's quarter turn (rotate_steps), no GPU
    #   fixed     : job `after`, the surface painted again from the photos, turned the same way
    # Each gets the real badge (true_size.badge_for: proportions within 10% and outline match of 80% or more),
    # pictures from the side of each photo, and a shrunk true-size model.
    stages = [("generated", a.before, 0), ("turned", a.before, a.turn), ("fixed", a.after, a.turn)]
    versions = {}
    with tempfile.TemporaryDirectory() as tmp:
        for tag, job_id, steps in stages:
            jdir = files / "products" / str(a.product) / "jobs" / str(job_id)
            cut = scoring.cutouts_of(jdir / "cutouts")
            mesh = scoring.load_mesh(jdir / "raw.glb")
            if steps % 4:
                mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2 * steps, [0, 1, 0]))
            sc = scoring.score_points(scoring.sample(mesh), cut, stated)
            full = Path(tmp) / f"{tag}.glb"
            rep = true_size(jdir / "raw.glb", full, stated, tol=config.RATIO_TOLERANCE, rotate_steps=steps,
                            finish=p["finish"], max_texture=config.MAX_TEXTURE, photo_rgb=photo_colour(cut))
            badge = badge_for(rep, sc.mean_iou(), config.VERIFIED_MIN_IOU)
            renders = render_views(mesh, sc.pose, stated, size=640)
            names = {}
            for view in SIDES:
                names[view] = f"{tag}_render_{view}.jpg"
                renders[view].save(out / names[view], "JPEG", quality=88)
            glb = f"{tag}.glb"
            if not (a.skip_glb and (out / glb).exists()):
                shrink_glb(full, out / glb, a.ratio, a.texture)
            versions[tag] = {
                "job_id": job_id, "turns": steps, "glb": glb, "renders": names, "badge": badge,
                "outline_match": sc.mean_iou(), "iou": sc.iou, "size_within_10pct": rep.within_tolerance,
                "wl_error": rep.wl_error, "hl_error": rep.hl_error,
                "final_mm": [round(x) for x in rep.final_mm],
                "size_mb": round((out / glb).stat().st_size / 1e6, 1),
            }
            print(f"{tag}: job {job_id}, turns {steps}, outline {sc.mean_iou()}, badge {badge}, "
                  f"{versions[tag]['size_mb']} MB")

    # the refine chat as the seller saw it (the hidden "showing again" note is left out)
    chat = []
    for r in db.execute("select role, text, job_id, images_json from refineturn where product_id=? order by id",
                        (a.product,)):
        if r["role"] == "agent" and (r["text"] or "").startswith("Showing the version"):
            continue
        turn = {"role": r["role"], "text": r["text"]}
        if r["images_json"]:
            turn["image"] = photos.get("detail")
        chat.append(turn)

    demo = {
        "product": {
            "id": a.product, "title": p["title"], "category": p["category"], "price": p["price"],
            "description": p["description"], "finish": p["finish"], "colour_name": p["colour_name"],
            "colour_hex": p["colour_hex"], "stock": p["stock"],
            "size_mm": {"length": stated[0], "width": stated[1], "height": stated[2]},
        },
        "photos": photos,
        "versions": versions,
        "chat": chat,
    }
    (out / "demo.json").write_text(json.dumps(demo, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {out / 'demo.json'}")


if __name__ == "__main__":
    main()
