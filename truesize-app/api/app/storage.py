"""File storage under data/files. Database rows keep paths relative to that folder."""
import shutil
from pathlib import Path

from PIL import Image, ImageOps

from . import config


def abs_path(rel: str) -> Path:
    p = (config.FILES_DIR / rel).resolve()
    if config.FILES_DIR.resolve() not in p.parents:
        raise ValueError("Path leaves the storage folder")
    return p


def url(rel: str | None) -> str | None:
    return f"/files/{rel}" if rel else None


def view_url(rel: str | None) -> str | None:
    """The URL a 3D viewer loads: the lighter <name>.web.glb copy beside a big GLB when there is one
    (tools/shrink_models.py), else the file itself. Measuring, repairs and the worker keep using url()."""
    if rel and rel.endswith(".glb") and not rel.endswith(".web.glb"):
        web = rel[: -len(".glb")] + ".web.glb"
        if abs_path(web).exists():
            return url(web)
    return url(rel)


def product_dir(product_id: int) -> str:
    return f"products/{product_id}"


def copy_in(src: Path, rel: str) -> str:
    dst = abs_path(rel)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    return rel


def save_photo(src: Path, rel: str, max_side=1600) -> str:
    """Store a photo upright (phone rotation applied) and no larger than max_side."""
    dst = abs_path(rel)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im.thumbnail((max_side, max_side))
    im.save(dst, quality=88)
    return rel


def make_thumb(rel: str, thumb_rel: str, side=480) -> str:
    im = Image.open(abs_path(rel)).convert("RGB")
    im.thumbnail((side, side))
    dst = abs_path(thumb_rel)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, quality=82)
    return thumb_rel


def make_cover(cutout: Path, rel: str, side=640, pad=0.86) -> str:
    """Catalogue image: the cut-out product centred on white, like a studio shot."""
    cut = Image.open(cutout).convert("RGBA")
    box = cut.getbbox()
    if box:
        cut = cut.crop(box)
    cut.thumbnail((int(side * pad), int(side * pad)), Image.LANCZOS)
    canvas = Image.new("RGB", (side, side), (255, 255, 255))
    canvas.paste(cut, ((side - cut.width) // 2, (side - cut.height) // 2), cut)
    dst = abs_path(rel)
    dst.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst, quality=88)
    return rel
