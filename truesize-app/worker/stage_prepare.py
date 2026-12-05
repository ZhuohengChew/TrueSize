"""Route C of the refine chat (docs/04, phase 3b): prepare one cut-out before the shape is generated again.

usage:  python stage_prepare.py VIEWS_DIR VIEW X0 Y0 X1 Y1
The seller pointed at a part that is clearly in the photo but missing from the model. The shape model sees the
views at about 512 px, so a thin part can vanish. This sharpens the marked box of that view (fractions of the
cut-out, 0..1) and lifts its local contrast, so the part's edges survive the downscale. The framing is left as it
is: the four views must keep the same scale. The backend asks for a finer octree_resolution with this job.
"""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageFilter, ImageOps

views, view = pathlib.Path(sys.argv[1]), sys.argv[2]
x0, y0, x1, y1 = (float(x) for x in sys.argv[3:7])
f = views / f"{view}.png"
if not f.exists():
    sys.exit(f"stage_prepare: there is no {view} cut-out")
im = Image.open(f).convert("RGBA")
w, h = im.size
box = (max(0, int(x0 * w)), max(0, int(y0 * h)), min(w, int(x1 * w)), min(h, int(y1 * h)))
if box[2] - box[0] < 8 or box[3] - box[1] < 8:
    sys.exit("stage_prepare: the marked box is too small")
rgb, alpha = im.convert("RGB"), im.getchannel("A")
part = rgb.crop(box)
part = ImageOps.autocontrast(part, cutoff=1)
part = part.filter(ImageFilter.UnsharpMask(radius=2, percent=160, threshold=2))
# feather the box edge so no seam appears in the view
mask = Image.new("L", part.size, 0)
pad = max(2, min(part.size) // 10)
mask.paste(255, (pad, pad, part.size[0] - pad, part.size[1] - pad))
mask = mask.filter(ImageFilter.GaussianBlur(pad / 2))
rgb.paste(part, box[:2], mask)
out = rgb.convert("RGBA")
out.putalpha(alpha)
out.save(f)
changed = np.abs(np.asarray(out).astype(int) - np.asarray(im).astype(int)).max(2) > 0
print(f"prepared {view}: box {box}, {changed.mean():.1%} of pixels changed", flush=True)
