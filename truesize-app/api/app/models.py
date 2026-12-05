"""Database tables (docs/02, section 7). Paths are relative to data/files and served at /files/."""
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def now() -> datetime:
    return datetime.now(timezone.utc)


class Product(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    category: str = "Home Decor"
    price: float = 0
    description: str = ""
    stock: int = 1
    # size as stated by the seller (mm). None = not given yet.
    length_mm: Optional[float] = None
    width_mm: Optional[float] = None
    height_mm: Optional[float] = None
    size_source: str = "typed"  # typed | label | scan (the size a 3D scan measured) | none
    finish: str = "matte"  # matte | glossy | metal | fabric | wood | glass
    status: str = "draft"  # draft | generating | needs_action | review | live | archived (kept, shown nowhere)
    badge: Optional[str] = None  # verified | corrected | stated
    cover_path: Optional[str] = None
    rotate_steps: int = 0  # quarter turns applied so the front faces the viewer
    sold: int = 0
    # the colour of the product's own photos and model; other colours are variants
    colour_name: Optional[str] = None
    colour_hex: Optional[str] = None
    credit: Optional[str] = None  # where the photos come from, when not the seller's own (shown to buyers)
    created_at: datetime = Field(default_factory=now)


class Variant(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="product.id", index=True)
    kind: str  # size | colour
    name: str
    colour_hex: Optional[str] = None
    length_mm: Optional[float] = None
    width_mm: Optional[float] = None
    height_mm: Optional[float] = None
    # a colour variant has its own photos, jobs and model; these follow its latest job
    # review: passed its quality check and waits for the seller's publish click; ready: shown to buyers
    status: str = "draft"  # draft | generating | needs_action | review | ready
    badge: Optional[str] = None  # verified | corrected | stated


class Photo(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="product.id", index=True)
    view: str  # front | left | back | right | top | bottom | label
    variant_id: Optional[int] = Field(default=None, foreign_key="variant.id", index=True)  # None = the product's own
    path: str
    thumb_path: Optional[str] = None
    check_result: Optional[str] = None  # JSON from the capture copilot


class Job(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="product.id", index=True)
    variant_id: Optional[int] = Field(default=None, foreign_key="variant.id", index=True)  # None = the product's own
    state: str = "queued"
    attempt: int = 1
    seed: int = 12345
    progress: int = 0
    heartbeat_at: Optional[datetime] = None
    error: Optional[str] = None
    raw_path: Optional[str] = None  # the generator's output, kept so the model can be rebuilt without a GPU
    metrics_json: Optional[str] = None  # what the worker measured (overlap per view, timings)
    settings_json: Optional[str] = None  # generator settings chosen by the QA agent; None = defaults
    auto_attempt: int = 0  # 0 = started by the seller; n = the QA agent's nth automatic regeneration
    # Every version of a model is a job with its own raw.glb, so rebuilds (turn, size, keep best) need no special case.
    # generate: from photos (worker) | retexture: paint the kept shape again (worker) | edit: changed in the backend
    # (route A or a texture tool) | codex_edit: script written by Codex (worker) | rerun_prepared: one photo prepared, then generate
    # | scan: a LiDAR scan from the TrueSize Scan app, kept at its own size (app/scan.py)
    kind: str = "generate"
    parent_job_id: Optional[int] = Field(default=None, foreign_key="job.id")  # the version this one was made from
    edit_json: Optional[str] = None  # what was done: operation, parameters, the seller's words, script path
    created_at: datetime = Field(default_factory=now)


class ModelAsset(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="product.id", index=True)
    job_id: Optional[int] = Field(default=None, foreign_key="job.id")
    variant_id: Optional[int] = Field(default=None, foreign_key="variant.id")
    glb_path: str
    usdz_path: Optional[str] = None
    # measured from the final file, never copied from the seller's numbers
    length_mm: float
    width_mm: float
    height_mm: float
    created_at: datetime = Field(default_factory=now)


class QAReport(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    job_id: Optional[int] = Field(default=None, foreign_key="job.id")
    product_id: int = Field(foreign_key="product.id", index=True)
    variant_id: Optional[int] = Field(default=None, foreign_key="variant.id")  # None = the product's own
    wl_error: Optional[float] = None  # width/length ratio error, fraction
    hl_error: Optional[float] = None
    mean_iou: Optional[float] = None
    decision: str = "publish"  # publish | regenerate | retake | flag | review (rebuilt by the seller)
    summary: str = ""
    reason: str = ""  # the agent's own words for its decision
    action_json: Optional[str] = None  # what the seller must do: {"view", "instruction"} or {"reason"}
    source: str = "rules"  # gpt | mock | rules (rules = GPT was unavailable or its answer was rejected)
    score: Optional[float] = None  # used to keep the best attempt
    created_at: datetime = Field(default_factory=now)


class AgentEvent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: Optional[int] = Field(default=None, foreign_key="product.id", index=True)
    job_id: Optional[int] = Field(default=None, foreign_key="job.id")
    agent: str
    decision: str = ""
    detail_json: str = "{}"
    tokens: int = 0
    at: datetime = Field(default_factory=now)


class RefineTurn(SQLModel, table=True):
    """One message in the refine chat (docs/04, phase 3b): the seller's words or the agent's reply."""
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="product.id", index=True)
    variant_id: Optional[int] = Field(default=None, foreign_key="variant.id")  # None = the product's own model
    role: str  # seller | agent
    text: str
    point_json: Optional[str] = None  # {"point": [x, y, z], "normal": [...], "radius_mm": r} in the buyer-facing frame
    images_json: Optional[str] = None  # close-up photos sent with this message: storage paths
    job_id: Optional[int] = Field(default=None, foreign_key="job.id")  # the version this turn made, if any
    at: datetime = Field(default_factory=now)


class WorkerSeen(SQLModel, table=True):
    """One row: when the Colab worker last called in."""
    id: int = Field(default=1, primary_key=True)
    at: datetime = Field(default_factory=now)
