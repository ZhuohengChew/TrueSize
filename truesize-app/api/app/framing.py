"""Where the product is in a photo, for the capture copilot's distance checks.

Real seller photos have busy backgrounds (a desk, a shelf, a room), so simple colour rules cannot find the
product. A small cut-out model does: u2netp (4.6 MB, the light model rembg ships), run on the CPU with
onnxruntime at 320 x 320, about 0.4 s a photo. The file is fetched once into MODELS_DIR. If it cannot be
loaded the copilot skips the distance checks; it never blocks an upload.
"""
import hashlib
import logging
import threading
import urllib.request

import numpy as np
from PIL import Image, ImageFilter

from . import config

log = logging.getLogger(__name__)

URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx"
SHA256 = "309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8"
SIZE = 320
MIN_AREA = 0.005  # less than this share of the photo: the model found nothing we can trust

_lock = threading.Lock()
_session = None
_failed: str | None = None


def model_file():
    return config.MODELS_DIR / "u2netp.onnx"


def _fetch(dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".part")
    with urllib.request.urlopen(URL, timeout=30) as r:
        data = r.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("downloaded cut-out model does not match its checksum")
    tmp.write_bytes(data)
    tmp.replace(dst)


def session():
    """The loaded model, or None when framing is off or the model cannot be had."""
    global _session, _failed
    if config.FRAMING != "on" or _failed:
        return None
    with _lock:
        if _session is None and not _failed:
            try:
                import onnxruntime as ort
                f = model_file()
                if not f.exists():
                    log.info("fetching the cut-out model for photo checks (4.6 MB)")
                    _fetch(f)
                _session = ort.InferenceSession(str(f), providers=["CPUExecutionProvider"])
            except Exception as e:  # noqa: BLE001  any failure only turns the distance checks off
                _failed = f"{type(e).__name__}: {e}"
                log.warning("photo framing checks off: %s", _failed)
    return _session


def warm_up():
    """Load the model in the background at start-up, so the first photo is not slow."""
    if config.FRAMING == "on":
        threading.Thread(target=session, daemon=True).start()


def parts(m: np.ndarray) -> np.ndarray:
    """Label the 4-connected parts of a mask: 0 is empty, 1.. are the parts."""
    lab = np.zeros(m.shape, np.int32)
    h, w = m.shape
    n = 0
    for sy, sx in zip(*np.nonzero(m)):
        if lab[sy, sx]:
            continue
        n += 1
        lab[sy, sx] = n
        stack = [(sy, sx)]
        while stack:
            y, x = stack.pop()
            for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = n
                    stack.append((ny, nx))
    return lab


def main_part(m: np.ndarray) -> np.ndarray:
    """Keep the product, drop clutter the model also picked up (a cloth beside a mouse, a laptop edge).
    Thin bridges are cut by shrinking the mask first; of the parts left, the one that is big and near the
    middle of the frame wins (the camera guide asks for the product in the middle). It then grows back
    to its full outline inside the original mask."""
    small = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize((160, 160), Image.NEAREST)) > 0
    core = np.asarray(Image.fromarray(small.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(5))) > 0
    lab = parts(core)
    if lab.max() <= 1:
        return m
    yy, xx = np.mgrid[0:160, 0:160]
    near = 1.0 - np.hypot((yy - 80) / 80, (xx - 80) / 80) / np.sqrt(2)  # 1 in the middle, 0 in a corner
    score = np.bincount(lab.ravel(), weights=near.ravel() ** 2)
    score[0] = 0
    keep = lab == int(score.argmax())
    grown = np.asarray(Image.fromarray(keep.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(9))) > 0
    grown = np.asarray(Image.fromarray(grown.astype(np.uint8) * 255).resize(m.shape[::-1], Image.NEAREST)) > 0
    return m & grown


def mask(im: Image.Image) -> np.ndarray | None:
    """Where the product is, as a SIZE x SIZE boolean mask, or None when the model is off or unavailable."""
    sess = session()
    if sess is None:
        return None
    x = np.asarray(im.convert("RGB").resize((SIZE, SIZE), Image.BILINEAR), dtype=np.float32)
    x = x / max(float(x.max()), 1e-6)
    x = (x - (0.485, 0.456, 0.406)) / (0.229, 0.224, 0.225)
    y = sess.run(None, {sess.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0, 0]
    return main_part((y - y.min()) / max(float(y.max() - y.min()), 1e-6) > 0.5)


def product_colour(im: Image.Image) -> tuple[int, int, int] | None:
    """The median colour of the product itself, background left out. None without the model or a product."""
    m = mask(im)
    if m is None or m.mean() < MIN_AREA:
        return None
    px = np.asarray(im.convert("RGB").resize((SIZE, SIZE), Image.BILINEAR))[m]
    return tuple(int(v) for v in np.median(px, axis=0).round())


def find(im: Image.Image) -> dict | None:
    """The product's box as fractions of the photo (x0, y0, x1, y1), its height as a share of the photo's
    long side (comparable between portrait and landscape shots from the same phone), and its area share."""
    m = mask(im)
    if m is None:
        return None
    area = float(m.mean())
    rows, cols = np.where(m.sum(1) > 2)[0], np.where(m.sum(0) > 2)[0]
    if area < MIN_AREA or not len(rows) or not len(cols):
        return None
    x0, x1, y0, y1 = cols[0] / SIZE, (cols[-1] + 1) / SIZE, rows[0] / SIZE, (rows[-1] + 1) / SIZE
    return {"box": [round(float(v), 3) for v in (x0, y0, x1, y1)],
            "height": round(float((y1 - y0) * im.height / max(im.size)), 3),
            "area": round(area, 3)}
