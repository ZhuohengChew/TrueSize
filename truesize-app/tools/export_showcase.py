"""Build the public catalogue from the checked-in demo database and its buyer assets."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "web" / "public"
OUT = PUBLIC / "showcase"
DATA_PATH = "truesize-app/api/data/"
# The lamp's re-saved GLB has no USDZ column. Its original Quick Look asset
# belongs to the same demo job and contains the interactive light control.
DEMO_USDZ = {
    "/files/products/36/model_94_1796545844417743.glb": "/files/products/36/model_94_1796458418006615.usdz",
}
PAGES_FILE_LIMIT = 25 * 1024 * 1024
ASSET = re.compile(r"/files/products/\d+/[\w./-]+\.(?:jpg|jpeg|png|webp|glb|usdz)", re.ASCII)


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT.parent), *args])


def tracked_files(path):
    return set(git("ls-files", "-z", "--", path).decode().rstrip("\0").split("\0"))


def export():
    # The committed copy keeps private listings in a developer's working database out of the export.
    with TemporaryDirectory() as tmp:
        db = Path(tmp) / "truesize.db"
        db.write_bytes(git("show", f"HEAD:{DATA_PATH}truesize.db"))
        sys.path.insert(0, str(ROOT / "api"))
        os.environ.update(DATA_DIR=str(ROOT / "api" / "data"), AGENT_MODE="mock")
        from sqlmodel import Session, create_engine
        from app import config
        from app.routes import buyer

        engine = create_engine(f"sqlite:///file:{db.as_posix()}?mode=ro&uri=true")
        with Session(engine) as session:
            cards = buyer.list_products(s=session)["items"]
            products = {p["id"]: buyer.get_product(p["id"], s=session) for p in cards}
            catalogue = {
                "cards": cards,
                "products": products,
                "categories": buyer.categories(s=session)["items"],
                "sellerOptions": {"categories": config.CATEGORIES, "finishes": config.FINISHES},
                "clearanceMm": config.FIT_CLEARANCE_MM,
            }
        engine.dispose()

    tracked = tracked_files(DATA_PATH)
    expected = set()

    def public_asset(url):
        if url is None:
            return None
        if not ASSET.fullmatch(url) or ".." in url.split("/"):
            raise ValueError(f"Unexpected catalogue asset: {url}")
        rel = url.removeprefix("/")
        if DATA_PATH + rel not in tracked:
            raise ValueError(f"Catalogue asset is not tracked: {rel}")
        source = ROOT / "api" / "data" / rel
        destination = OUT / rel
        if source.is_symlink() or source.stat().st_size > PAGES_FILE_LIMIT:
            raise ValueError(f"Catalogue asset cannot be published: {rel}")
        if rel not in expected:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            expected.add(rel)
        return f"/showcase/{rel}"

    for card in cards:
        card["cover_url"] = public_asset(card["cover_url"])
    for product in products.values():
        product["cover_url"] = public_asset(product["cover_url"])
        for option in [product, *product["variants"]]:
            for photo in option["photos"]:
                for key in ("url", "thumb_url"):
                    photo[key] = public_asset(photo[key])
            if model := option["model"]:
                if not model["usdz_url"]:
                    model["usdz_url"] = DEMO_USDZ.get(model["glb_url"])
                for key in ("glb_url", "usdz_url"):
                    model[key] = public_asset(model[key])

    (OUT / "catalogue.json").write_text(json.dumps(catalogue, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    expected.add("catalogue.json")
    demo = tracked_files("truesize-app/web/public/demo/pitcher")
    allowed = {p.removeprefix("truesize-app/web/public/") for p in demo}
    allowed.update(f"showcase/{p}" for p in expected)
    print(f"Exported {len(products)} demo products and {len(expected) - 1} catalogue assets.")
    return allowed


def check_files(folder, allowed, *, built=False):
    files = [p for p in folder.rglob("*") if p.is_file()]
    if built and len(files) > 20_000:
        raise ValueError("Export exceeds Cloudflare Pages' file count limit")
    if built:
        missing = allowed - {p.relative_to(folder).as_posix() for p in files}
        if missing:
            raise ValueError(f"Export is missing {min(missing)}")
    for file in files:
        rel = file.relative_to(folder).as_posix()
        if file.is_symlink() or file.stat().st_size > PAGES_FILE_LIMIT or rel.startswith("api/"):
            raise ValueError(f"Cannot publish {rel}")
        generated = built and file.suffix in {".html", ".txt", ".js", ".css", ".woff2"}
        if rel not in allowed and not generated:
            raise ValueError(f"Unexpected public file: {rel}")
        if file.suffix in {".html", ".js", ".txt", ".json"}:
            content = file.read_bytes()
            if re.search(rb"sk-(?:proj-|svcacct-)?[a-zA-Z0-9_-]{30,}|https?://[^/\s\x22]+\.(?:ngrok[-\w]*\.(?:app|dev|io)|trycloudflare\.com)", content):
                raise ValueError(f"Possible credential or tunnel URL in {rel}")
    if built:
        print(f"Verified {len(files)} output files ({sum(p.stat().st_size for p in files) / 2**20:.1f} MiB).")


if __name__ == "__main__":
    allowed = export()
    check_files(PUBLIC, allowed)
    if "--build" in sys.argv:
        subprocess.run(["npm", "run", "build", "--", "--webpack"], cwd=ROOT / "web", check=True,
                       env={**os.environ, "NEXT_PUBLIC_TRUESIZE_SHOWCASE": "1"}, shell=sys.platform == "win32")
        check_files(ROOT / "web" / "out", allowed, built=True)
