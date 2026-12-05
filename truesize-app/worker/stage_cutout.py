"""Stage 0 of the Colab worker: seller photos -> cut-out views (1024 x 1024 RGBA, product centred, 85% of the frame).

usage:  python stage_cutout.py PHOTOS_DIR VIEWS_DIR
Same steps as the tested make_views.py. Top and bottom photos are cut out too; they are used for checks.
"""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageOps
from rembg import new_session, remove

src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
sess = new_session("isnet-general-use")
for view in ["front", "left", "back", "right", "top", "bottom"]:
    f = next((p for p in src.glob(f"{view}.*")), None)
    if not f:
        continue
    im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
    im.thumbnail((1600, 1600))
    a = np.array(remove(im, session=sess))
    a[..., 3] = np.where(a[..., 3] > 127, 255, 0)  # hard edge
    cut = Image.fromarray(a)
    bbox = cut.getbbox()
    if not bbox:
        sys.exit(f"stage_cutout: no product found in the {view} photo")
    obj = cut.crop(bbox)
    frac = (obj.width * obj.height) / (im.width * im.height)
    side = int(max(obj.size) / 0.85)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(obj, ((side - obj.width) // 2, (side - obj.height) // 2))
    canvas.resize((1024, 1024), Image.LANCZOS).save(out / f"{view}.png")
    print(f"{view}: bbox {bbox}, fills {frac:.0%} of the photo", flush=True)
