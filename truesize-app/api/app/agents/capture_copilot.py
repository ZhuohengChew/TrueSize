"""Capture copilot (S5): checks each photo as it arrives and gives one plain instruction when it must be retaken.

Code measures (camera tilt from the phone, sharpness, light, size). In live mode GPT also looks at the photo
for what code cannot see: framing, a cut-off part, clutter, the wrong side. GPT may add a problem but can
never accept a photo that code rejected (docs/02, section 5.3: returns {accept, issues[], instruction}).
"""
import json
from dataclasses import asdict, dataclass, field

from PIL import Image, ImageFilter, ImageStat

from .. import config, framing
from . import base

# The shape model assumes side photos taken level with the product (see the QA agent's high-angle rule).
# A phone held within this many degrees of level is fine; the QA agent's limit on the found pose is 25.
SIDE_TILT_MAX = 15
TOP_TILT_MIN = 60  # top and bottom photos: the phone points this far down (or up) or more
BLUR_MIN_RATIO = 1.4  # sharp photos lose this much edge energy when blurred again; tested 1.67+ sharp, 1.35- blurred
DARK_P95_MAX = 90  # brightest 5% of the photo below this: too dark (tested: real photos 186+, darkened 76-)
WASHED_OUT = 0.92  # this share of pixels near white: overexposed, the product is lost
# Distance, from where the cut-out model finds the product (app/framing.py)
EDGE_MARGIN = 0.012  # box this close to a photo edge: the product is cut off there
FILL_MAX = 0.90  # box wider or taller than this share of the photo: too close, close-ups bend the shape
SMALL_MAX = 0.20  # box smaller than this on its longer side: too far, the product gets too few pixels
# Top and bottom photos: a phone held off to one side sees the tall parts (a scroll wheel, a handle) shifted
# sideways against the base, so they land beside their place on the model. The worker lines the photo up by its
# detail too, which covers a small offset; past this share of the frame from the centre, ask for a retake.
OFF_CENTRE_MAX = 0.15
# The product's height is the same from every side, so at the same distance it looks the same size in
# every side photo (studio recliner: sides within 15% of the front). The worker rescales each cut-out on its
# own (stage_cutout.py), so a different distance does not change the model's scale; it only changes the
# perspective a little. So a big difference is a tip, never a retake (a sofa against a wall cannot always be
# shot from the same distance on every side).
DISTANCE_TIP_GAP = 0.50


@dataclass
class Shot:
    """What code measured. tilt_deg: how far the camera points below level (+) or above (-); None from a laptop."""
    view: str
    width: int
    height: int
    tilt_deg: float | None
    sharpness: float
    brightness: float
    p95: int
    white_share: float
    frame: dict | None = None  # framing.find: box, height, area; None when the product was not found

    def dict(self):
        return asdict(self)


@dataclass
class Check:
    accept: bool
    issues: list[str]
    instruction: str | None
    source: str  # gpt | mock | rules
    tokens: int = 0
    note: str | None = None
    measured: dict = field(default_factory=dict)
    tip: str | None = None  # advice that is not a reason to retake

    def dict(self):
        return asdict(self)


def measure(im: Image.Image, view: str, tilt_deg: float | None) -> Shot:
    g = im.convert("L")
    g.thumbnail((800, 800))
    def edges(x):
        return ImageStat.Stat(x.filter(ImageFilter.FIND_EDGES)).var[0]
    ratio = edges(g) / max(edges(g.filter(ImageFilter.GaussianBlur(1.5))), 1e-6)
    hist = g.histogram()
    n = sum(hist)
    run, p95 = 0, 255
    for i, x in enumerate(hist):
        run += x
        if run >= 0.95 * n:
            p95 = i
            break
    tilt = None if tilt_deg is None else round(max(-90.0, min(90.0, float(tilt_deg))), 1)
    return Shot(view, im.width, im.height, tilt, round(ratio, 2), round(ImageStat.Stat(g).mean[0], 1), p95,
                round(sum(hist[250:]) / n, 3), framing.find(im))


def reference(view: str, frames: dict[str, dict]) -> str | None:
    """The side photo to compare distance with: the front, else the first other side that has a box."""
    for v in config.SIDE_VIEWS:
        if v != view and frames.get(v):
            return v
    return None


def framing_problems(s: Shot, frames: dict[str, dict]) -> list[tuple[str, str]]:
    f = s.frame
    if not f:
        return []
    x0, y0, x1, y1 = f["box"]
    cut = [side for side, hit in (("top", y0 <= EDGE_MARGIN), ("bottom", y1 >= 1 - EDGE_MARGIN),
                                  ("left", x0 <= EDGE_MARGIN), ("right", x1 >= 1 - EDGE_MARGIN)) if hit]
    if cut:
        # either the product is too close, or something touching it (a cloth, a cable, a box) runs off the
        # edge; the generator's cut-out would take that thing as part of the product too
        return [(f"runs off the {' and '.join(cut)} edge",
                 "Move anything touching the product away, then step back so the whole product fits inside "
                 "the frame with some space around it.")]
    if x1 - x0 > FILL_MAX or y1 - y0 > FILL_MAX:
        return [("too close", "Step back so there is space around the product. Close-ups bend its shape.")]
    if max(x1 - x0, y1 - y0) < SMALL_MAX:
        return [("product too small in the photo",
                 "Move closer, or use 2× zoom, so the product fills about half the frame.")]
    if s.view in config.EXTRA_VIEWS and max(abs((x0 + x1) / 2 - 0.5), abs((y0 + y1) / 2 - 0.5)) > OFF_CENTRE_MAX:
        over = "above" if s.view == "top" else "below"
        return [("product off centre",
                 f"Hold the phone straight {over} the middle of the product, so it sits in the middle of the frame. "
                 f"From the side, raised parts land in the wrong place on the model.")]
    return []


def distance_tip(s: Shot, frames: dict[str, dict]) -> str | None:
    """A gentle note when a side photo was taken from a very different distance than the front."""
    ref = reference(s.view, frames) if s.view in config.SIDE_VIEWS and s.frame else None
    if not ref or not frames[ref].get("height"):
        return None
    r = s.frame["height"] / frames[ref]["height"]
    if r > 1 + DISTANCE_TIP_GAP:
        return (f"Tip: you stood closer than for the {ref} photo (the product looks {round((r - 1) * 100)}% bigger). "
                f"Fine if you cannot step back; otherwise a similar distance keeps the shape even.")
    if r < 1 / (1 + DISTANCE_TIP_GAP):
        return (f"Tip: you stood further away than for the {ref} photo (the product looks {round((1 - r) * 100)}% smaller). "
                f"Fine if needed; otherwise a similar distance keeps the shape even.")
    return None


def by_rule(s: Shot, frames: dict[str, dict] | None = None) -> Check:
    """Problems code can measure, most important first. The instruction covers the first one.
    frames: where the product was in the other photos of this listing, by view."""
    problems: list[tuple[str, str]] = []  # (issue, instruction)
    if s.tilt_deg is not None:
        if s.view in config.SIDE_VIEWS and abs(s.tilt_deg) > SIDE_TILT_MAX:
            way = "above" if s.tilt_deg > 0 else "below"
            act = "Lower the phone to the middle of the product" if s.tilt_deg > 0 else "Raise the phone to the middle of the product"
            problems.append((f"taken from about {round(abs(s.tilt_deg))}° {way}",
                             f"{act} and hold it level. Photos from {way} make the 3D model the wrong height."))
        elif s.view in config.EXTRA_VIEWS and abs(s.tilt_deg) < TOP_TILT_MIN:
            side = "down onto the top" if s.view == "top" else "at the underside"
            problems.append((f"phone at {round(abs(s.tilt_deg))}°, not pointing straight {side.split()[0]}",
                             f"Point the phone straight {side} of the product."))
    problems += framing_problems(s, frames or {})
    if min(s.width, s.height) < config.MIN_PHOTO_SIDE:
        problems.append(("too small", f"Use the phone camera at full size, at least {config.MIN_PHOTO_SIDE} px on the shorter side."))
    if s.sharpness < BLUR_MIN_RATIO:
        problems.append(("blurry", "Hold the phone still, tap the product to focus, then take the photo again."))
    if s.p95 < DARK_P95_MAX:
        problems.append(("too dark", "Move to brighter, even light, for example near a window, and take it again."))
    elif s.white_share > WASHED_OUT:
        problems.append(("too bright", "Move out of direct light; the product is washed out."))
    src = "mock" if not base.live() else "rules"
    if problems:
        return Check(False, [p[0] for p in problems], problems[0][1], src, measured=s.dict())
    return Check(True, [], None, src, measured=s.dict(), tip=distance_tip(s, frames or {}))


# ---------------------------------------------------------------------------------------- live mode

SYSTEM = """You check one product photo a seller just took for a 3D model of the product. The model is built \
from four photos around the product (front, left, back, right), each taken level with the product, plus optional \
top and bottom photos. Code has already measured tilt, sharpness, light and where the product sits in the frame; you judge what code cannot see: \
the whole product inside the frame with a little space around it, nothing cut off, the expected side facing the \
camera, a plain background without clutter, no person or hand covering it, not a screen or a printed picture. \
Call report_check once. Accept unless there is a clear problem. If you reject, give one short instruction the \
seller can follow right away. Never invent numbers."""

TOOL = {"name": "report_check", "description": "The result of checking the photo.", "parameters": {
    "type": "object", "required": ["accept", "issues"], "properties": {
        "accept": {"type": "boolean"},
        "issues": {"type": "array", "maxItems": 4, "items": {"type": "string"},
                   "description": "Short problems, for example 'top cut off'"},
        "instruction": {"type": "string", "description": "One sentence for the seller when rejecting"}}}}


def ask_gpt(s: Shot, im: Image.Image, earlier: dict[str, Image.Image]) -> Check:
    content = [{"type": "text", "text": f"Expected view: {s.view}. Code measurements: " + json.dumps(s.dict())},
               base.image_part(im)]
    for v, e in list(earlier.items())[:3]:  # earlier shots, so GPT can compare distance and background
        content += [{"type": "text", "text": f"Earlier accepted {v} photo of the same product:"}, base.image_part(e, 384)]
    call = base.call_tool(SYSTEM, content, [TOOL])
    a = call.args
    issues = [str(x).strip()[:80] for x in (a.get("issues") or []) if str(x).strip()][:4]
    ins = str(a.get("instruction") or "").strip()[:240] or None
    return Check(bool(a.get("accept")), issues, ins, "gpt", tokens=call.tokens, measured=s.dict())


def combine(code: Check, gpt: Check) -> Check:
    """Code's rejections stand. GPT may add problems it sees, but cannot accept what code rejected."""
    if not code.accept:
        extra = [i for i in gpt.issues if i not in code.issues]
        return Check(False, code.issues + extra, code.instruction, "gpt", gpt.tokens, measured=code.measured)
    gpt.tip = code.tip
    if not gpt.accept and not gpt.instruction:
        gpt.instruction = "Retake the photo with the whole product in the frame, on a plain background."
    if not gpt.accept and not gpt.issues:
        gpt.issues = ["needs a retake"]
    return gpt


def check(view: str, im: Image.Image, tilt_deg: float | None = None,
          earlier: dict[str, Image.Image] | None = None, frames: dict[str, dict] | None = None) -> Check:
    s = measure(im, view, tilt_deg)
    code = by_rule(s, frames)
    if not base.live():
        return code
    try:
        return combine(code, ask_gpt(s, im, earlier or {}))
    except base.AgentError as e:
        code.source, code.note = "rules", str(e)
        return code
