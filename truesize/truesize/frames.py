"""Prepare input images: photos or an orbit video -> sharp, resized, upright JPEGs."""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:  # HEIC support is optional
    pass

PHOTO_EXT = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp"}
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".webm", ".avi", ".mkv"}


def sharpness(img_bgr: np.ndarray) -> float:
    """Variance of Laplacian on a 640px version: higher = sharper."""
    g = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    s = 640 / max(g.shape)
    if s < 1:
        g = cv2.resize(g, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


def _load_upright(path: Path, max_side: int) -> np.ndarray:
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    s = max_side / max(im.size)
    if s < 1:
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    return cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)


def _extract_video(video: Path, tmp: Path, fps: float, start: float | None,
                   end: float | None) -> list[Path]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH (needed for video input)")
    trim = (["-ss", str(start)] if start else []) + (["-to", str(end)] if end else [])
    subprocess.run([ffmpeg, "-loglevel", "error", *trim, "-i", str(video), "-vf", f"fps={fps}",
                    "-q:v", "2", str(tmp / "f_%05d.jpg")], check=True)
    return sorted(tmp.glob("f_*.jpg"))


def prepare_images(src: Path, out_dir: Path, max_side: int = 2000, target_frames: int = 70,
                   video_fps: float = 4.0, blur_ratio: float = 0.35,
                   start: float | None = None, end: float | None = None) -> dict:
    """Write cleaned images to out_dir. Returns stats for the report."""
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_ctx = None
    if src.is_file() and src.suffix.lower() in VIDEO_EXT:
        tmp_ctx = tempfile.TemporaryDirectory()
        files = _extract_video(src, Path(tmp_ctx.name), video_fps, start, end)
        kind = "video"
    elif src.is_dir():
        files = sorted(p for p in src.iterdir() if p.suffix.lower() in PHOTO_EXT)
        kind = "photos"
    else:
        raise RuntimeError(f"Input must be a folder of photos or a video file: {src}")
    if len(files) < 10:
        raise RuntimeError(f"Only {len(files)} images found; need at least 10 (40-80 recommended)")

    sharp = np.array([sharpness(_load_upright(p, 1000)) for p in files])  # streamed, low memory
    med = float(np.median(sharp))

    if kind == "video" and len(files) > target_frames:
        # keep the sharpest frame from each of `target_frames` equal time windows
        bins = np.array_split(np.arange(len(files)), target_frames)
        chosen = [int(b[np.argmax(sharp[b])]) for b in bins if len(b)]
    else:
        chosen = list(range(len(files)))
    chosen = [i for i in chosen if sharp[i] >= blur_ratio * med]
    dropped_blurry = len(files) - len(chosen) if kind == "photos" else None

    sizes = set()
    for n, i in enumerate(chosen):
        img = _load_upright(files[i], max_side)
        sizes.add(img.shape[:2])
        cv2.imwrite(str(out_dir / f"img_{n:04d}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
    if tmp_ctx:
        tmp_ctx.cleanup()
    return {
        "input_kind": kind,
        "input_count": len(files),
        "used_count": len(chosen),
        "dropped_blurry": dropped_blurry,
        "single_size": len(sizes) == 1,
        "image_size": list(next(iter(sizes)))[::-1] if len(sizes) == 1 else None,
        "median_sharpness": round(med, 1),
    }
