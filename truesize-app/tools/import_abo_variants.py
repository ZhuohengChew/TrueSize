"""Make a demo listing in several colours from the Amazon Berkeley Objects (ABO) dataset, and queue one
3D generation job per colour for the Colab worker.

ABO is CC BY-NC 4.0 (https://amazon-berkeley-objects.s3.amazonaws.com/index.html). Its "spin" photo sets are
72 level photos taken all around a product on a turntable; four of them, a quarter turn apart, are exactly the
four side photos the generator wants.

Run from truesize-app/api/ (light: downloads 36 photos a colour, no GPU):
    .venv\\Scripts\\python ..\\tools\\import_abo_variants.py ottoman ABO_DIR             a new listing
    .venv\\Scripts\\python ..\\tools\\import_abo_variants.py ottoman ABO_DIR --listing 8  new photos for listing 8
ABO_DIR holds listings_0.json.gz from
    https://amazon-berkeley-objects.s3.amazonaws.com/listings/metadata/listings_0.json.gz
Photos are cached in ABO_DIR/photos/, so running it again does not download them again.
When the jobs finish, each colour waits for the seller: publish it on the listing's review page in Seller Centre.
"""

import gzip
import io
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

from PIL import Image  # noqa: E402
from sqlmodel import Session  # noqa: E402

from app import config, jobs, variants  # noqa: E402
from app.db import engine, init_db  # noqa: E402
from app.models import Product  # noqa: E402

BASE = "https://amazon-berkeley-objects.s3.amazonaws.com"
CREDIT = "Amazon Berkeley Objects (ABO) dataset, CC BY-NC 4.0. Used for this prototype's demo only."
# The turntable takes 72 photos, 5 degrees apart, but photo 0 is not square to the product ( the ottoman
# was about 20 degrees off, and the model came out 28% too wide). For a box-like product, two photos a quarter
# turn apart show the narrowest total width when both are square on, so the start photo is chosen by measuring.
# The products here are symmetric left to right, so which side is called left does not change the model; the
# QA's mirror check would catch it otherwise.
QUARTER = 18


def silhouette_width(im: Image.Image) -> float:
    """Share of the photo's width the product takes, on ABO's white studio background."""
    g = im.convert("L")
    g.thumbnail((400, 400))
    cols = [x for x in range(g.width) if sum(1 for y in range(g.height) if g.getpixel((x, y)) < 235) > g.height * 0.01]
    return (cols[-1] - cols[0] + 1) / g.width if cols else 1.0


def square_views(sid: str, abo: Path) -> dict[str, Image.Image]:
    shots = {}
    for n in range(2 * QUARTER):
        path = f"{sid[:2]}/{sid}/{sid}_{n:02d}.jpg"  # the path spins.csv.gz lists for each photo
        shots[n] = Image.open(io.BytesIO(fetch(f"{BASE}/spins/original/{path}", abo / "photos" / path).read_bytes())).convert("RGB")
    w = {n: silhouette_width(im) for n, im in shots.items()}
    k = min(range(QUARTER), key=lambda n: w[n] + w[n + QUARTER])
    # the front is the wider of the two square views (the long side faces the buyer)
    front, side = (k, k + QUARTER) if w[k] >= w[k + QUARTER] else (k + QUARTER, k)
    pick = {"front": front, "left": side, "back": (front + 2 * QUARTER) % 72, "right": (side + 2 * QUARTER) % 72}
    out = {}
    for view, n in pick.items():
        path = f"{sid[:2]}/{sid}/{sid}_{n:02d}.jpg"
        out[view] = shots.get(n) or Image.open(io.BytesIO(fetch(f"{BASE}/spins/original/{path}", abo / "photos" / path).read_bytes())).convert("RGB")
    print(f"  spin {sid}: square on at photos {sorted(pick.values())} ({k * 5} degrees from photo 0)", flush=True)
    return out

# Each set: the ABO model number, the order of colours (the first is the listing's own), and the size printed
# in the listing text. ABO's item_dimensions field holds the shipping box for these, so it is not used.
SETS = {
    "ottoman": {
        "model_number": "D35000OTTO",
        "colours": ["Tan", "Grey", "Light Blue"],
        "title": "Modern rectangle fabric ottoman, 81 cm wide",  # no Amazon brand name in a Shopee-style demo
        "category": "Furniture",
        "price": 899.0,  # prototype shop: no real price in ABO
        "finish": "fabric",
        "size_in": (32, 25, 21),  # listing text: 32"W x 25"D x 21"H
    },
}


def en(values):
    for v in values or []:
        if str(v.get("language_tag", "")).startswith("en"):
            return v.get("value")
    return (values or [{}])[0].get("value")


def fetch(url: str, dst: Path) -> Path:
    if dst.exists() and dst.stat().st_size > 0:
        return dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(5):  # slow connections drop now and then
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                data = r.read()
            dst.write_bytes(data)
            return dst
        except OSError as e:
            print(f"  {dst.name}: attempt {attempt + 1} failed ({e}), retrying", flush=True)
            time.sleep(3)
    sys.exit(f"Could not download {url}")


def main():
    args = sys.argv[1:]
    listing = None
    if "--listing" in args:
        i = args.index("--listing")
        listing = int(args[i + 1])
        del args[i:i + 2]
    if len(args) != 2 or args[0] not in SETS:
        sys.exit(f"usage: import_abo_variants.py {{{'|'.join(SETS)}}} ABO_DIR [--listing ID]")
    spec, abo = SETS[args[0]], Path(args[1])

    items = {}
    for line in gzip.open(abo / "listings_0.json.gz", "rt", encoding="utf-8"):
        r = json.loads(line)
        if (r.get("model_number") or [{}])[0].get("value") == spec["model_number"] and r.get("spin_id"):
            items.setdefault(en(r.get("color")), r)
    missing = [c for c in spec["colours"] if c not in items]
    if missing:
        sys.exit(f"Not in listings_0: {missing}. Found: {sorted(items)}")

    photos: dict[str, dict[str, Image.Image]] = {}
    for colour in spec["colours"]:
        photos[colour] = square_views(items[colour]["spin_id"], abo)
        small = [v for v, im in photos[colour].items() if min(im.size) < config.MIN_PHOTO_SIDE]
        if small:
            sys.exit(f"{colour} {small}: below the {config.MIN_PHOTO_SIDE} px minimum")
        print(f"{colour}: 4 square-on photos", flush=True)

    init_db()
    if listing:
        replace_photos(listing, spec, photos)
        return
    first = spec["colours"][0]
    bullets = [en([b]) for b in items[first].get("bullet_point") or [] if str(b.get("language_tag", "")).startswith("en")]
    L, W, H = (round(x * 25.4, 1) for x in spec["size_in"])
    with Session(engine()) as s:
        p = Product(title=spec["title"], category=spec["category"], price=spec["price"], stock=5,
                    description="\n".join(f"• {b}" for b in bullets[:5]), length_mm=L, width_mm=W, height_mm=H,
                    finish=spec["finish"], colour_name=first, colour_hex=variants.colour_of(photos[first]["front"]),
                    credit=CREDIT)
        s.add(p); s.commit(); s.refresh(p)
        for view, im in photos[first].items():
            variants.save_photo(s, p, view, im)
        base_job = jobs.create_job(s, p)
        print(f"listing {p.id}: {first} queued as job {base_job.id}", flush=True)
        for colour in spec["colours"][1:]:
            v = variants.add_colour(s, p, colour, variants.colour_of(photos[colour]["front"]))
            for view, im in photos[colour].items():
                variants.save_photo(s, p, view, im, v)
            job = variants.generate(s, p, v)
            print(f"listing {p.id}: {colour} ({v.colour_hex}) queued as job {job.id}", flush=True)
        print(f"\nDone. Start the Colab worker; each colour takes about 13 minutes. Then publish listing {p.id} "
              f"from the Seller Centre (the colours follow on their own).")




def replace_photos(listing: int, spec: dict, photos: dict[str, dict[str, Image.Image]]):
    """New photos for an imported listing's colours, and a new job for each."""
    with Session(engine()) as s:
        p = s.get(Product, listing)
        if not p or p.colour_name != spec["colours"][0]:
            sys.exit(f"Listing {listing} is not this set")
        for view, im in photos[p.colour_name].items():
            variants.save_photo(s, p, view, im)
        print(f"listing {p.id}: {p.colour_name} queued as job {jobs.create_job(s, p).id}", flush=True)
        for v in variants.colours(s, p):
            for view, im in photos[v.name].items():
                variants.save_photo(s, p, view, im, v)
            print(f"listing {p.id}: {v.name} queued as job {variants.generate(s, p, v).id}", flush=True)


if __name__ == "__main__":
    main()
