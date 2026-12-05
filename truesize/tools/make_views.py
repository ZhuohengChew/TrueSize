"""Cut out product photos -> 1024x1024 RGBA front/left/back/right.png + zip for the Colab notebook.
usage: python tools/make_views.py OUT_DIR front=a.jpg left=b.jpg back=c.jpg right=d.jpg
"""
import sys, zipfile, pathlib
import numpy as np
from PIL import Image, ImageOps
from rembg import new_session, remove

out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
sess = new_session("isnet-general-use")
for arg in sys.argv[2:]:
    view, src = arg.split("=", 1)
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im.thumbnail((1600, 1600))
    cut = remove(im, session=sess)
    a = np.array(cut)
    a[..., 3] = np.where(a[..., 3] > 127, 255, 0)  # hard edge
    cut = Image.fromarray(a)
    bbox = cut.getbbox()
    obj = cut.crop(bbox)
    side = int(max(obj.size) / 0.85)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(obj, ((side - obj.width) // 2, (side - obj.height) // 2))
    canvas.resize((1024, 1024), Image.LANCZOS).save(out / f"{view}.png")
    print(view, src, "bbox", bbox)
with zipfile.ZipFile(out.with_suffix(".zip"), "w") as z:
    for v in ["front", "left", "back", "right"]:
        if (out / f"{v}.png").exists():
            z.write(out / f"{v}.png", f"{v}.png")
print("zip:", out.with_suffix(".zip"))
