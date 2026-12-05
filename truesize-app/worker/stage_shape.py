"""Stage 1 of the Colab worker: 4 cut-out side views -> shape.glb (Hunyuan3D-2mv).

Runs as its own process so all its memory is returned when it exits.
usage (in Colab, from /content/Hunyuan3D-2):  python stage_shape.py VIEWS_DIR OUT.glb [SEED] [SETTINGS_JSON]
With no settings: the same values as the tested notebook cell 4. The QA agent may send
steps, octree_resolution and guidance_scale for a regeneration; the backend keeps them in a safe range.
"""
import json
import os
import pathlib
import sys
import time

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HY3DGEN_MODELS", "/content/models")

import torch
from PIL import Image

views = pathlib.Path(sys.argv[1])
out = sys.argv[2]
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 12345
settings = json.loads(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] else {}
steps = int(settings.get("steps", 50))
resolution = int(settings.get("octree_resolution", 380))
extra = {"guidance_scale": float(settings["guidance_scale"])} if "guidance_scale" in settings else {}
print(f"settings: seed {seed}, steps {steps}, octree_resolution {resolution}, {extra or 'default guidance'}", flush=True)

from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline

# The shape model has exactly these four view slots. Top and bottom photos are not accepted.
images = {}
for k in ["front", "left", "back", "right"]:
    p = views / f"{k}.png"
    if p.exists():
        im = Image.open(p)
        if im.mode != "RGBA":
            from hy3dgen.rembg import BackgroundRemover
            im = BackgroundRemover()(im.convert("RGB"))
        images[k] = im.convert("RGBA")
if "front" not in images:
    sys.exit("stage_shape: front.png is required")
print("views used:", list(images), flush=True)

pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
    "tencent/Hunyuan3D-2mv", subfolder="hunyuan3d-dit-v2-mv", variant="fp16", use_safetensors=True)
t = time.time()
mesh = pipe(image=images, num_inference_steps=steps, octree_resolution=resolution, num_chunks=20000,
            generator=torch.manual_seed(seed), output_type="trimesh", **extra)[0]
print(f"shape done in {time.time() - t:.0f}s, {len(mesh.faces)} faces", flush=True)
mesh.export(out)
