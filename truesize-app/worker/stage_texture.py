"""Stage 2 of the Colab worker: shape.glb + cut-out views -> textured.glb (Hunyuan3D-Paint turbo).

Runs as its own process, after stage_shape.py has exited, so the two models never share memory.
usage (in Colab, from /content/Hunyuan3D-2):  python stage_texture.py VIEWS_DIR SHAPE.glb OUT.glb
Same fixes as the tested notebook cells 4b and 5.
"""
import gc
import os
import pathlib
import sys
import threading
import time

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HY3DGEN_MODELS", "/content/models")

import psutil
import torch
import trimesh
from huggingface_hub import hf_hub_download, snapshot_download
from PIL import Image

views = pathlib.Path(sys.argv[1])
shape_path, out = sys.argv[2], sys.argv[3]
root = "/content/models/tencent/Hunyuan3D-2"


def retry(fn, what):
    for attempt in range(8):
        try:
            return fn()
        except Exception as e:  # Colab connections sometimes drop mid-file
            print(f"  {what}: attempt {attempt + 1} failed ({type(e).__name__}), retrying in 10 s", flush=True)
            time.sleep(10)
    sys.exit(f"stage_texture: {what} kept failing")


# Texture models (about 6 GB, skipped if already there). The 7.3 GB .bin is fetched separately below.
retry(lambda: snapshot_download(
    "tencent/Hunyuan3D-2",
    allow_patterns=["hunyuan3d-delight-v2-0/*", "hunyuan3d-paint-v2-0-turbo/*"],
    ignore_patterns=["*/unet/diffusion_pytorch_model.bin"],
    local_dir=root, max_workers=2), "texture model download")

ub = pathlib.Path(root, "hunyuan3d-paint-v2-0-turbo/unet/diffusion_pytorch_model.bin")
if not ub.exists():
    print("downloading UNet .bin (7.3 GB, 3-5 min)...", flush=True)
    retry(lambda: hf_hub_download("tencent/Hunyuan3D-2", "hunyuan3d-paint-v2-0-turbo/unet/diffusion_pytorch_model.bin",
                                  local_dir=root), "UNet download")

# Paint UNet fixes:
#  - weights are a 7.3 GB fp32 .bin -> memory-map it and build the model in fp16 (fits Colab's 12.7 GB RAM)
#  - the checkpoint also holds image-prompt (IP-adapter) layers this code never uses -> skip only those
mod = ub.parent / "modules.py"
src = mod.read_text()
lines = []
for ln in src.split("\n"):
    s = ln.strip()
    if s.startswith("unet = UNet2DConditionModel(**config)") and "set_default_dtype" not in lines[-1]:
        lines += ["        _dt = torch.get_default_dtype(); torch.set_default_dtype(torch_dtype)", ln]; continue
    if s.startswith("unet = UNet2p5DConditionModel(unet)") and "set_default_dtype(_dt)" not in src:
        lines += [ln, "        torch.set_default_dtype(_dt)"]; continue
    if s.startswith("from safetensors.torch import load_file"):
        continue
    if s.startswith("unet_ckpt = "):
        lines.append("        unet_ckpt = torch.load(unet_ckpt_path, map_location='cpu', weights_only=True, mmap=True)"); continue
    if s.startswith("unet.load_state_dict(unet_ckpt"):
        lines += ["        _r = unet.load_state_dict(unet_ckpt, strict=False)",
                  "        assert not _r.missing_keys, f'missing UNet weights: {_r.missing_keys[:5]}'",
                  "        assert all(('_ip' in k) or ('image_proj' in k) for k in _r.unexpected_keys), _r.unexpected_keys[:5]",
                  "        print(f'UNet loaded; skipped {len(_r.unexpected_keys)} unused image-prompt weights')"]; continue
    lines.append(ln)
mod.write_text("\n".join(lines))
print("UNet loader patched", flush=True)

stop = threading.Event()


def heartbeat():
    t0 = time.time()
    while not stop.wait(30):
        print(f"  [{time.time() - t0:4.0f}s] RAM {psutil.virtual_memory().used / 1e9:.1f} GB | "
              f"GPU {torch.cuda.memory_allocated() / 1e9:.1f} GB", flush=True)


threading.Thread(target=heartbeat, daemon=True).start()

import json

import numpy as np

# ------------------------------------------------------------------------------------------------ top and bottom swap
# docs/02, section 4.3: Hunyuan-Paint generates six views (4 sides, straight down, straight up) and bakes them into
# the texture. If the seller gave a top or bottom photo, the generated top or bottom image is replaced by that photo,
# aligned to the mesh's own outline from that camera, and its bake weight is raised so the real photo wins on that face.
SWAP = {4: "top", 5: "bottom"}  # index in candidate_camera_elevs: 90 = looking down, -90 = looking up
SWAP_MIN_IOU = 0.80
SWAP_WEIGHT = 1.0  # Hunyuan's default for these two views is 0.05


def silhouette(*maps) -> np.ndarray:
    """The mesh's outline in a rendered normal or position map (background is pure white)."""
    m = None
    for im in maps:
        a = np.asarray(im.convert("RGB")).astype(int)
        s = (a < 250).any(2)
        m = s if m is None else (m | s)
    return m


def _box(mask):
    ys, xs = np.nonzero(mask)
    return (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1) if len(xs) else None


REFINE_SIZE = 256  # the detail search runs on small images: a few seconds on Colab's CPU
REFINE_MIN_GAIN = 0.1  # the detail match must rise this much, or the outline fit is kept
REFINE_MAX_IOU_LOSS = 0.03  # and the outline overlap may drop at most this much


def _place(q: Image.Image, box, size, dx=0.0, dy=0.0, sx=1.0, sy=1.0) -> Image.Image:
    """q stretched to the box (times sx, sy), its centre moved by (dx, dy) box sizes, on a clear canvas of `size`."""
    bw, bh = box[2] - box[0], box[3] - box[1]
    w, h = max(1, round(bw * sx)), max(1, round(bh * sy))
    cx, cy = (box[0] + box[2]) / 2 + dx * bw, (box[1] + box[3]) / 2 + dy * bh
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    canvas.paste(q.resize((w, h), Image.LANCZOS), (round(cx - w / 2), round(cy - h / 2)))
    return canvas


def _iou(canvas: Image.Image, target: np.ndarray) -> float:
    a = np.asarray(canvas)[..., 3] > 127
    union = (a | target).sum()
    return float((a & target).sum() / union) if union else 0.0


def _edges(img: Image.Image, inner: np.ndarray) -> np.ndarray:
    """Where the image changes sharply (seams, gaps, the wheel's slot), blurred a little and normalised inside `inner`."""
    from PIL import ImageFilter
    g = np.asarray(img.convert("L").filter(ImageFilter.GaussianBlur(1))).astype(float)
    gx, gy = np.zeros_like(g), np.zeros_like(g)
    gx[:, 1:-1], gy[1:-1] = g[:, 2:] - g[:, :-2], g[2:] - g[:-2]
    e = np.clip(np.hypot(gx, gy) * inner * 4, 0, 255).astype(np.uint8)
    e = np.asarray(Image.fromarray(e).filter(ImageFilter.GaussianBlur(1.5))).astype(float)
    return (e - e[inner].mean()) / (e[inner].std() + 1e-6) * inner


def refine_alignment(q: Image.Image, box, target: np.ndarray, normal: Image.Image):
    """Line the photo up by its detail, not only its outline. A photo taken a little off-centre, or a generated shape
    whose proportions are a few percent off, puts the inside of the photo (a scroll wheel, a seam) beside the matching
    crease in the shape even when the outlines match, and the bake then shows it twice. This searches a small shift and
    per-axis scale that best matches the photo's edges to the creases of the mesh's normal map (pure geometry), while
    the outline overlap stays within REFINE_MAX_IOU_LOSS. Returns (dx, dy, sx, sy, gain) or None to keep the outline fit."""
    from PIL import ImageFilter
    h, w = target.shape
    r = REFINE_SIZE / max(w, h)
    size = (max(1, round(w * r)), max(1, round(h * r)))
    tgt = np.asarray(Image.fromarray(target.astype(np.uint8) * 255).resize(size, Image.NEAREST)) > 127
    inner = np.asarray(Image.fromarray(tgt.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(7))) > 127
    if inner.sum() < 500:
        return None
    geo = _edges(normal.convert("RGB").resize(size, Image.BILINEAR), inner)
    sbox = tuple(v * r for v in box)
    qs = q.resize((max(1, round(q.width * r)), max(1, round(q.height * r))), Image.LANCZOS)
    grey = Image.new("RGBA", size, (128, 128, 128, 255))
    iou0 = None

    def score(dx, dy, sx, sy):
        nonlocal iou0
        c = _place(qs, sbox, size, dx, dy, sx, sy)
        iou = _iou(c, tgt)
        iou0 = iou if iou0 is None else iou0
        e = float((_edges(Image.alpha_composite(grey, c), inner) * geo)[inner].mean())
        return e if iou >= iou0 - REFINE_MAX_IOU_LOSS else e - 10

    e0 = score(0.0, 0.0, 1.0, 1.0)
    best = (e0, 0.0, 0.0, 1.0, 1.0)
    for step, n in ((0.04, 2), (0.02, 1), (0.01, 1), (0.005, 1)):  # coarse to fine, around the best so far
        _, bx, by, bsx, bsy = best
        r_ = np.arange(-n, n + 1) * step
        for sx in bsx + r_:
            for sy in bsy + r_:
                for dx in bx + r_:
                    for dy in by + r_:
                        if 0.8 <= sx <= 1.2 and 0.8 <= sy <= 1.2 and abs(dx) <= 0.15 and abs(dy) <= 0.15:
                            best = max(best, (score(dx, dy, sx, sy), dx, dy, sx, sy))
    e, dx, dy, sx, sy = best
    if e - e0 < REFINE_MIN_GAIN:
        return None
    return float(dx), float(dy), float(sx), float(sy), float(e - e0)


def align_photo(photo: Image.Image, target: np.ndarray, normal: Image.Image | None = None):
    """Fit the photo's cut-out onto the target outline: 4 quarter turns x mirror, each scaled and shifted to the
    outline's box. Then, given the mesh's normal map from the same camera, line up the detail (refine_alignment).
    Returns (overlap, RGBA image the size of target, info)."""
    h, w = target.shape
    tb = _box(target)
    if tb is None:
        return 0.0, None, {}
    best = (0.0, None, None)
    for flip in (False, True):
        p = photo.transpose(Image.FLIP_LEFT_RIGHT) if flip else photo
        for k in range(4):
            q = p.rotate(90 * k, expand=True)
            pb = q.getbbox()
            if not pb:
                continue
            q = q.crop(pb)
            iou = _iou(_place(q, tb, (w, h)), target)
            if iou > best[0]:
                best = (iou, q, (k, flip))
    if best[1] is None:
        return 0.0, None, {}
    iou, q, (k, flip) = best
    info = {"turn": k, "mirror": flip}
    fit = refine_alignment(q, tb, target, normal) if normal is not None else None
    if fit:
        dx, dy, sx, sy, gain = fit
        canvas = _place(q, tb, (w, h), dx, dy, sx, sy)
        info["detail_fit"] = {"shift": [round(dx, 3), round(dy, 3)], "scale": [round(sx, 3), round(sy, 3)],
                              "gain": round(gain, 3), "outline_before": round(iou, 4)}
        return _iou(canvas, target), canvas, info
    return iou, _place(q, tb, (w, h)), info


def install_swap(paint, views_dir: pathlib.Path, report: pathlib.Path):
    photos = {i: views_dir / f"{name}.png" for i, name in SWAP.items() if (views_dir / f"{name}.png").exists()}
    if not photos:
        return
    model = paint.models["multiview_model"]
    done = {}

    def wrapped(images_prompt, maps, camera_info):
        out = model(images_prompt, maps, camera_info)
        n = len(out)
        for i, path in photos.items():
            name = SWAP[i]
            try:
                size = out[i].size
                target = silhouette(maps[i].resize(size), maps[n + i].resize(size))
                iou, aligned, info = align_photo(Image.open(path).convert("RGBA"), target, maps[i].resize(size))
                done[name] = {"iou": round(iou, 4), "used": iou >= SWAP_MIN_IOU, **info}
                if iou < SWAP_MIN_IOU:
                    print(f"swap {name}: overlap {iou:.2f} < {SWAP_MIN_IOU}, kept the generated view", flush=True)
                    continue
                base = out[i].convert("RGB")
                base.paste(aligned.convert("RGB"), (0, 0), aligned)
                out[i] = base
                paint.config.candidate_view_weights[i] = SWAP_WEIGHT
                print(f"swap {name}: overlap {iou:.2f}, seller photo used, bake weight {SWAP_WEIGHT}", flush=True)
            except Exception as e:  # the swap only improves the texture; never fail the job over it
                done[name] = {"error": f"{type(e).__name__}: {e}"[:200], "used": False}
                print(f"swap {name} skipped: {e}", flush=True)
        report.write_text(json.dumps(done))
        return out

    paint.models["multiview_model"] = wrapped


from hy3dgen.shapegen import DegenerateFaceRemover, FaceReducer, FloaterRemover
from hy3dgen.texgen import Hunyuan3DPaintPipeline

try:
    images = [Image.open(views / f"{k}.png").convert("RGBA")
              for k in ["front", "left", "back", "right"] if (views / f"{k}.png").exists()]
    print("views:", len(images), flush=True)
    mesh = trimesh.load(shape_path, force="mesh")
    mesh = FaceReducer()(DegenerateFaceRemover()(FloaterRemover()(mesh)), max_facenum=40000)
    gc.collect(); torch.cuda.empty_cache()

    print("loading paint models...", flush=True)
    paint = Hunyuan3DPaintPipeline.from_pretrained("tencent/Hunyuan3D-2", subfolder="hunyuan3d-paint-v2-0-turbo")
    install_swap(paint, views, pathlib.Path(out + ".swap.json"))
    # No CPU offload: it moves about 9 GB of models into Colab's 12.7 GB RAM and crashes. They fit on the T4.
    print("models loaded, painting (5-15 min on a T4)...", flush=True)
    t = time.time()
    textured = paint(mesh, image=images)
    print(f"texture done in {time.time() - t:.0f}s", flush=True)
    textured.export(out)
finally:
    stop.set()
