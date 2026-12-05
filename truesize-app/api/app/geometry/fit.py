"""Fit check maths (docs/01 B9, docs/04 phase 6): does the product fit the buyer's space, and does turning it help?

Pure code, no GPT. The fit assistant (agents/fit_assistant.py) only turns the buyer's sentence into a Space. This
module decides and writes every word of the answer from a FitResult, so the answer never holds a number that
fit_calc did not produce.

Conventions as in true_size.py: the product's length is its longer side on the floor, width the shorter one, height up.
The space's width runs along the gap or wall, its depth from the wall out, its height up.
"""
import math
from dataclasses import dataclass

MAX_MM = 20000.0  # 20 m: anything larger is a typo, not a room
NEED_WIDTH = ("The width of your space was not found. Write it with a unit, like the example, "
              "or type the numbers in the boxes.")


@dataclass
class Space:
    """The buyer's space in mm. None = not given, so not checked."""
    width: float
    depth: float | None = None
    height: float | None = None


@dataclass
class FitResult:
    fits: bool
    turned: bool  # the product's width, not its length, runs along the gap
    turning_helps: bool  # it fits only when turned
    space: Space
    product: tuple[float, float, float]  # length, width, height in mm, measured on the model
    clearance_mm: float
    along_mm: float  # the product side that runs along the gap
    spare_each_side: float  # free on each side of the gap; negative = short
    spare_depth: float | None
    spare_height: float | None
    short_width: float  # extra width the space needs, clearance included; 0 = enough
    short_depth: float | None
    short_height: float | None


def checked(value, name: str) -> float | None:
    if value is None:
        return None
    v = float(value)
    if not (1 <= v <= MAX_MM):
        raise ValueError(f"The {name} of the space must be between 1 mm and 20 m")
    return v


def _try(space: Space, along: float, across: float, height: float, c: float):
    """One floor orientation: spare per dimension (rounded to 0.1 mm) and what each one is short of."""
    each = round((space.width - along) / 2, 1)
    depth = None if space.depth is None else round(space.depth - across, 1)
    up = None if space.height is None else round(space.height - height, 1)
    short_w = round(max(0.0, 2 * (c - each)), 1)
    short_d = None if depth is None else round(max(0.0, c - depth), 1)
    short_h = None if up is None else round(max(0.0, c - up), 1)
    total = short_w + (short_d or 0) + (short_h or 0)
    return {"along": along, "each": each, "depth": depth, "up": up,
            "short_w": short_w, "short_d": short_d, "short_h": short_h, "total": total}


def fit_calc(space: Space, product_mm, clearance_mm: float) -> FitResult:
    """Try the product straight (length along the gap) and turned (width along the gap), keeping `clearance_mm`
    free on both sides of the width, at the back and above. Dimensions the buyer did not give are not checked."""
    a, b, height = (float(x) for x in product_mm)
    if min(a, b, height) <= 0:
        raise ValueError("The product size must be positive")
    length, width = max(a, b), min(a, b)
    space = Space(checked(space.width, "width"), checked(space.depth, "depth"), checked(space.height, "height"))
    if space.width is None:
        raise ValueError("The width of the space is needed")
    c = float(clearance_mm)
    straight = _try(space, length, width, height, c)
    turned = _try(space, width, length, height, c)
    if straight["total"] == 0:
        pick, is_turned, helps = straight, False, False
    elif turned["total"] == 0:
        pick, is_turned, helps = turned, True, True
    else:  # neither fits: report the orientation that misses by less
        is_turned, helps = turned["total"] < straight["total"], False
        pick = turned if is_turned else straight
    return FitResult(
        fits=pick["total"] == 0, turned=is_turned, turning_helps=helps, space=space,
        product=(round(length, 1), round(width, 1), round(height, 1)), clearance_mm=c, along_mm=round(pick["along"], 1),
        spare_each_side=pick["each"], spare_depth=pick["depth"], spare_height=pick["up"],
        short_width=pick["short_w"], short_depth=pick["short_d"], short_height=pick["short_h"])


def cm(mm: float) -> str:
    """mm to the answer's words, half up to 0.1 cm: 85 -> '8.5 cm', 1000 -> '100 cm'. Signs are worded, not shown."""
    return f"{math.floor(abs(mm) + 0.5) / 10:g} cm"


def _join(parts: list[str]) -> str:
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def answer(r: FitResult) -> str:
    """The worded answer. Every number in it is a field of `r`."""
    if r.fits:
        head = f"Fits if you turn it, with its {cm(r.along_mm)} side along the gap." if r.turned else "Fits."
        parts = [f"{cm(r.spare_each_side)} spare on each side"]
        if r.spare_depth is not None:
            parts.append(f"{cm(r.spare_depth)} in depth")
        if r.spare_height is not None:
            parts.append(f"{cm(r.spare_height)} above")
        return f"{head} {_join(parts)}."
    short = []
    if r.short_width:
        short.append(f"{cm(r.short_width)} too wide")
    if r.short_depth:
        short.append(f"{cm(r.short_depth)} too deep")
    if r.short_height:
        short.append(f"{cm(r.short_height)} too tall")
    if r.turned:
        return f"Does not fit. Turned, with its {cm(r.along_mm)} side along the gap, it is still {_join(short)}."
    return f"Does not fit. It is {_join(short)}. Turning it does not help."


def as_json(r: FitResult) -> dict:
    length, width, height = r.product
    return {
        "fits": r.fits,
        "space_mm": {"width": r.space.width, "depth": r.space.depth, "height": r.space.height},
        "product_mm": {"length": length, "width": width, "height": height},
        "clearance_mm": r.clearance_mm, "turned": r.turned, "turning_helps": r.turning_helps,
        "spare_mm": {"each_side": r.spare_each_side, "depth": r.spare_depth, "height": r.spare_height},
    }
