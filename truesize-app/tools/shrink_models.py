"""Make a lighter copy of every big 3D model a buyer or seller views, beside the original, as <name>.web.glb.

The API sends viewers the .web.glb copy when one exists (storage.view_url); the originals stay as they are for
measuring, repairs and the worker. Only files over --min-mb are copied: the rest already load fast.

Settings ("medium"): a fifth of the triangles and WebP textures up to 4096 px. On the pitcher this took 56 MB to
10.7 MB with no visible change; the outline and size stay the same. Same tool as tools/export_demo.py
(gltf-transform, no compression extension, so model-viewer and phones need no decoder).

    api/.venv/bin/python tools/shrink_models.py            # from truesize-app/
    api/.venv/bin/python tools/shrink_models.py --dry-run  # list what would be made

Run it again after new models are generated: it skips copies that are newer than their original.
Once a copy exists, the big original can move to api/data/originals/ (see its README) with the listing's
glb_path pointed at the .web.glb copy.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FILES = Path(__file__).resolve().parents[1] / "api" / "data" / "files"


def wanted(root: Path, min_mb: float) -> list[Path]:
    """The models viewers load: each listing's model and the true-size previews that Before and after shows."""
    found = [*root.glob("products/*/model_*.glb"), *root.glob("products/*/jobs/*/preview*.glb")]
    return sorted(f for f in found if not f.name.endswith(".web.glb") and f.stat().st_size > min_mb * 1024 * 1024)


def web_copy(src: Path) -> Path:
    return src.with_name(src.name[: -len(".glb")] + ".web.glb")


def shrink(src: Path, ratio: float, texture: int) -> str:
    dst = web_copy(src)
    tmp = dst.with_name(dst.name + ".part.glb")
    cmd = ["npx", "--yes", "@gltf-transform/cli", "optimize", str(src), str(tmp),
           "--compress", "false", "--simplify-ratio", str(ratio), "--simplify-error", "0.0002",
           "--texture-compress", "webp", "--texture-size", str(texture)]
    subprocess.run(cmd, check=True, shell=sys.platform == "win32", capture_output=True)
    tmp.replace(dst)  # whole file or nothing: the API never sends a half-written copy
    return f"{src.stat().st_size / 1e6:6.1f} MB -> {dst.stat().st_size / 1e6:5.1f} MB  {src.relative_to(FILES)}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-mb", type=float, default=12, help="copy only models bigger than this")
    ap.add_argument("--ratio", type=float, default=0.2, help="share of triangles to keep")
    ap.add_argument("--texture", type=int, default=4096, help="largest texture side in px")
    ap.add_argument("--jobs", type=int, default=2, help="models to shrink at the same time")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    todo = [f for f in wanted(FILES, a.min_mb)
            if not web_copy(f).exists() or web_copy(f).stat().st_mtime < f.stat().st_mtime]
    if not todo:
        print("Every big model already has an up-to-date .web.glb copy.")
        return
    for f in todo:
        print(f"{'would copy' if a.dry_run else 'copying'}  {f.stat().st_size / 1e6:6.1f} MB  {f.relative_to(FILES)}")
    if a.dry_run:
        return
    with ThreadPoolExecutor(a.jobs) as pool:
        for line in pool.map(lambda f: shrink(f, a.ratio, a.texture), todo):
            print(line)


if __name__ == "__main__":
    main()
