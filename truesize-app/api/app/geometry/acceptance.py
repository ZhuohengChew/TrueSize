"""The acceptance check after every edit (docs/04, phase 3b). Enforced in code for every route: a failing edit is
discarded and the seller is told why in plain words. The original photos are the ground truth."""
from dataclasses import asdict, dataclass, field

import numpy as np
import trimesh

from . import scoring
from .edit_ops import TEXTURE_OPS, Edit, components, texture_of
from .true_size import raw_to_final

MAX_IOU_DROP = 0.01  # outline match may not drop by more than 1 point in any view
MAX_OUTSIDE_MM = 0.5  # change outside the selected region
MAX_FACES_REMOVED = 0.15
SIZE_TOLERANCE_MM = 0.5
PIECE_SHARE = 0.01  # a piece smaller than this share of the surface is a fragment, not a part


@dataclass
class Verdict:
    ok: bool
    reasons: list[str] = field(default_factory=list)  # why it failed, for the seller
    before: dict = field(default_factory=dict)  # scoring.Score.dict() of the version the edit started from
    after: dict = field(default_factory=dict)
    measured: dict = field(default_factory=dict)  # the numbers behind each rule

    def dict(self):
        return asdict(self)

    @property
    def reason(self) -> str:
        return " ".join(self.reasons) if self.reasons else "The edit passed every check."


def final_vertices(m: trimesh.Trimesh, stated_mm, rotate_steps) -> np.ndarray:
    return trimesh.transform_points(m.vertices, raw_to_final(m, stated_mm, rotate_steps))


def pieces(m: trimesh.Trimesh) -> int:
    total = m.area_faces.sum()
    return sum(1 for f in components(m) if m.area_faces[f].sum() >= PIECE_SHARE * total)


def check(before: trimesh.Trimesh, edit: Edit, cutouts: dict, stated_mm=None, rotate_steps=0,
          poses: dict | None = None, before_score: scoring.Score | None = None) -> Verdict:
    after = edit.mesh
    v = Verdict(ok=True)
    texture = edit.op in TEXTURE_OPS

    # mesh rules
    removed = 1 - len(after.faces) / max(1, len(before.faces))
    v.measured["faces_removed"] = round(max(0.0, removed), 4)
    if removed > MAX_FACES_REMOVED:
        v.reasons.append(f"It would remove {round(removed * 100)}% of the surface; at most "
                         f"{round(MAX_FACES_REMOVED * 100)}% may go.")
    if not len(after.faces):
        v.ok = False
        v.reasons.append("Nothing would be left of the model.")
        return v
    p_before, p_after = pieces(before), pieces(after)
    v.measured["pieces"] = [p_before, p_after]
    if p_after > p_before:
        v.reasons.append("It would break the model into separate pieces.")

    fb, fa = final_vertices(before, stated_mm, rotate_steps), final_vertices(after, stated_mm, rotate_steps)
    size = (fa.max(0) - fa.min(0)) * 1000
    L, W, H = sorted(size[[0, 2]].tolist(), reverse=True) + [size[1]]
    v.measured["final_mm"] = [round(L, 2), round(W, 2), round(H, 2)]
    v.measured["floor_mm"] = round(float(fa[:, 1].min() * 1000), 3)
    if stated_mm:
        a, b, h = stated_mm
        want = [max(a, b), min(a, b), h]
        if max(abs(x - y) for x, y in zip((L, W, H), want)) > SIZE_TOLERANCE_MM:
            v.reasons.append("It would change the product's size. The size can only be changed in the size field.")
    if abs(v.measured["floor_mm"]) > 0.01:
        v.reasons.append("The model would no longer stand on the floor.")

    # nothing outside the region may move. Measured with the starting version's transform, so the refit to the
    # stated size (which can shift or stretch the whole model when a protruding fragment goes) is not counted;
    # the outline check below catches a refit that distorts the shape.
    fa = trimesh.transform_points(after.vertices, raw_to_final(before, stated_mm, rotate_steps))
    if edit.region is not None:
        kept = np.arange(len(after.vertices)) if edit.kept is None else edit.kept
        ok = kept >= 0
        src = kept[ok]
        outside = ~edit.region[src]
        moved = np.linalg.norm(fa[ok][outside] - fb[src][outside], axis=1) * 1000 if outside.any() else np.zeros(1)
        v.measured["outside_change_mm"] = round(float(moved.max()), 3)
        if moved.max() > MAX_OUTSIDE_MM:
            v.reasons.append(f"It would also change the model {moved.max():.1f} mm outside the area you marked "
                             f"(at most {MAX_OUTSIDE_MM} mm).")
    if texture and edit.texels is not None:
        tb, ta = texture_of(before), texture_of(after)
        if tb is not None and ta is not None and tb.size == ta.size:
            diff = np.abs(np.asarray(tb).astype(int) - np.asarray(ta).astype(int)).max(2)
            v.measured["outside_texels_changed"] = int((diff[~edit.texels] > 0).sum())
            if v.measured["outside_texels_changed"]:
                v.reasons.append("It would change colours outside the area you marked.")

    # against the original photos, from the same viewpoints
    pb = scoring.sample(before)
    pa = scoring.sample(after)
    reg_b = reg_a = None
    if texture and edit.region is not None:
        faces_in = edit.region[before.faces].any(1)
        reg_b, reg_a = faces_in[pb.face], faces_in[pa.face]  # texture edits keep the faces
    sb = before_score if before_score is not None and reg_b is None else \
        scoring.score_points(pb, cutouts, stated_mm, poses, reg_b)
    sa = scoring.score_points(pa, cutouts, stated_mm, poses or sb.pose, reg_a)
    v.before, v.after = sb.dict(), sa.dict()
    drops = {k: round(sb.iou[k] - sa.iou.get(k, 0), 4) for k in sb.iou if k in scoring.SIDE_VIEWS}
    v.measured["iou_drop"] = drops
    worst = max(drops, key=drops.get) if drops else None
    if worst and drops[worst] > MAX_IOU_DROP:
        v.reasons.append(f"The {worst} view would match your photo {drops[worst] * 100:.1f} points worse "
                         f"(at most {MAX_IOU_DROP * 100:.0f} allowed).")
    if texture:
        cb, ca = sb.mean_colour(region=True), sa.mean_colour(region=True)
        v.measured["colour_region"] = [cb, ca]
        if cb is not None and ca is not None and ca >= cb:
            v.reasons.append("The new colours match your photos no better than before.")
    v.ok = not v.reasons
    return v
