"""Settings. Everything comes from api/.env or the environment; defaults run with no key and no GPU."""
import os
from pathlib import Path

from dotenv import load_dotenv

API_DIR = Path(__file__).resolve().parent.parent
load_dotenv(API_DIR / ".env")

DATA_DIR = Path(os.getenv("DATA_DIR", API_DIR / "data")).resolve()
FILES_DIR = DATA_DIR / "files"
DB_PATH = DATA_DIR / "truesize.db"
SEED_DIR = API_DIR / "seed"
PUBLIC_URL_FILE = DATA_DIR / "public_url.txt"  # written by tools/tunnel.py
MODELS_DIR = Path(os.getenv("MODELS_DIR", DATA_DIR / "models")).resolve()  # small CPU models, fetched once

AGENT_MODE = os.getenv("AGENT_MODE", "mock")  # mock | live
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "") or "gpt-4o-mini"  # cheapest vision model; change in .env
OPENAI_PLAN_MODEL = os.getenv("OPENAI_PLAN_MODEL", "")  # the buyer's floor-plan reader; empty = OPENAI_MODEL
PLAN_READS_PER_HOUR = int(os.getenv("PLAN_READS_PER_HOUR", "") or 60)  # live floor-plan reads, all buyers together
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
OPENAI_TIMEOUT_SECONDS = 60
WORKER_TOKEN = os.getenv("WORKER_TOKEN", "")
WORKER_ONLINE_SECONDS = 90  # worker counts as online if it called in within this time

# Guard rails (docs/02, section 5.2). Starting values; tuned on the test set in phase 7.
RATIO_TOLERANCE = 0.10
VERIFIED_MIN_IOU = 0.80
# size check: a width measured against a card or A4 sheet agrees with the typed size within this share
SIZE_CHECK_TOLERANCE = 0.05

# QA agent (docs/02, section 5.2). GPT proposes; these limits are enforced in code.
# No fixed number of attempts (DECISIONS.md): regenerations and texture fixes go on while the best score
# improves and stop after NO_GAIN_STOP attempts in a row without a gain. MAX_AUTO_ATTEMPTS only stops a free Colab
# GPU from looping all day; the seller can stop it at any time.
NO_GAIN_STOP = 2
MIN_SCORE_GAIN = 0.005  # a score must beat the best so far by this much to count as a gain
MAX_AUTO_ATTEMPTS = 6  # the seller's run plus at most 5 automatic attempts
# Texture fixes (docs/02, section 5.2): used when the shape is right but the colours are not.
TEXTURE_FIXES = os.getenv("TEXTURE_FIXES", "on")  # on | off: score colours in the backend after each result
COLOUR_FIX_LIMIT = 0.06  # mean colour difference to the photos above which the QA agent tries a texture fix
PROJECT_MIN_IOU = 0.80  # project_photos uses only views whose outline matches at least this well
CODEX_TIMEOUT_SECONDS = 30 * 60  # a Codex edit job (route B) is stopped after this, only so a stuck job ends
FLAG_RATIO_ERROR = 0.30  # a proportion this far off the stated size points at the size, not the generator
SIZE_FIT_DROP = 0.10  # fitting to the stated size lowers the mean outline match this much: the size is wrong
RETAKE_MAX_IOU = 0.65  # one view below this ...
RETAKE_GAP = 0.15  # ... and this far under the other views points at that photo
MIRROR_GAP = 0.08  # a view that matches this much better mirrored was taken from the other side
FIT_CLEARANCE_MM = 10.0  # fit check: kept free on both sides of the width, at the back and above
# The shape model assumes side photos taken level with the product. From this far above, the top surface
# shows and the model comes out too tall (seen on real Colab runs: 25-40 degrees gave models 25-37% too tall).
HIGH_ANGLE_DEG = 25
# Generator settings the agent may change: name -> (default, lowest, highest). Defaults are the tested values.
SHAPE_SETTINGS = {
    "steps": (50, 30, 80),
    "octree_resolution": (380, 256, 420),  # above 420 risks running out of memory on a free Colab GPU
    "guidance_scale": (5.0, 3.0, 9.0),
}

HEARTBEAT_TIMEOUT_SECONDS = 180  # a claimed job with no heartbeat for this long goes back to the queue
MAX_TEXTURE = 2048  # accuracy first: keep the generator's full texture resolution
MIN_PHOTO_SIDE = 600  # px; smaller photos give poor shapes
FRAMING = os.getenv("FRAMING", "on")  # on | off: find the product in each photo to check distance (app/framing.py)
SIDE_VIEWS = ["front", "left", "back", "right"]
EXTRA_VIEWS = ["top", "bottom"]
# The worker pastes a top photo over Hunyuan's own top view at full weight, lined up by the outline only. A top photo
# taken a little off vertical then paints the details a few mm off: a second scroll wheel and slot beside the real ones
# on every Mouse B try. Until the paste lines details up reliably, generation and repaint jobs do not get the
# top photo; Hunyuan paints the top from the side photos, as it did before the paste (Mouse B : wheel in place).
SEND_TOP_PHOTO = os.getenv("SEND_TOP_PHOTO", "off") == "on"
FINISHES = ["matte", "glossy", "metal", "fabric", "wood", "glass"]

CATEGORIES = ["Furniture", "Home Decor", "Lighting", "Storage", "Computer Accessories"]


def public_url() -> str | None:
    """Tunnel address, if one is running. Used for the laptop QR code."""
    env = os.getenv("PUBLIC_URL")
    if env:
        return env.rstrip("/")
    if PUBLIC_URL_FILE.exists():
        return PUBLIC_URL_FILE.read_text().strip().rstrip("/") or None
    return None
