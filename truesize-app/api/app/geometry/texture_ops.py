"""Texture fixes that run in the backend (docs/02, section 6): `project_photos` and the photo-box form of
`tint_region` the QA agent uses. Both change only texture pixels; the shape is kept.

The seller's cut-outs line up with the model the same way the scorer compares them: each side is cropped to its
outline and scaled to the same size (scoring.normalise). `PhotoMap` turns a point on the model, seen from a view's
best pose, into a pixel of that view's cut-out.
"""
from dataclasses import dataclass

import numpy as np
import trimesh
from PIL import Image, ImageFilter

from . import scoring
from .edit_ops import Edit, Region, texture_of, with_texture

HEAD_ON = 0.7  # cos of the angle between the surface normal and the camera: only faces seen nearly head-on
MIN_IOU = 0.80  # a view that matches the model worse than this is not used


@dataclass
class PhotoMap:
    """Model points (raw frame) -> pixels of one cut-out, through the view's pose and the outline crops."""
    az: float
    el: float
    centre: np.ndarray  # the raw model's bounding-box centre
    stated: tuple | None
    s: float  # model units -> render pixels (scoring.project)
    off: np.ndarray  # x, y offsets of scoring.project
    r_box: tuple  # render outline box (x0, y0, x1, y1)
    p_box: tuple  # photo outline box

    @classmethod
    def build(cls, m: trimesh.Trimesh, photo_rgba: np.ndarray, az: float, el: float, stated=None):
        lo, hi = m.vertices.min(0), m.vertices.max(0)
        centre = (lo + hi) / 2
        pts = scoring.sample(m, 120_000).xyz - centre
        if stated:
            pts = scoring.fit_to_size(pts, stated)
        d, right, up = scoring.camera(az, el)
        x, y = pts @ right, pts @ up
        off = np.array([(x.max() + x.min()) / 2, (y.max() + y.min()) / 2])
        x, y = x - off[0], y - off[1]
        s = 0.85 * scoring.SIZE / (2 * np.abs(np.c_[x, y]).max())
        mask = scoring.outline(pts, az, el)
        return cls(az, el, centre, tuple(stated) if stated else None, s, off,
                   scoring._crop_box(mask), scoring._crop_box(photo_rgba[..., 3] > 127))

    def view_dir(self) -> np.ndarray:
        return scoring.camera(self.az, self.el)[0]

    def pixels(self, raw_pts: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Photo pixel columns and rows (float) and depth for raw-frame points."""
        pts = raw_pts - self.centre
        if self.stated:
            # the same per-axis factor fit_to_size used for the whole model
            pts = pts * self._k
        d, right, up = scoring.camera(self.az, self.el)
        u = (pts @ right - self.off[0]) * self.s + scoring.SIZE / 2
        v = scoring.SIZE / 2 - (pts @ up - self.off[1]) * self.s
        rx0, ry0, rx1, ry1 = self.r_box
        px0, py0, px1, py1 = self.p_box
        k = max(px1 - px0, py1 - py0) / max(rx1 - rx0, ry1 - ry0)
        # centre on centre: both crops are centred in the normalised square
        cu = (u - (rx0 + rx1) / 2) * k + (px0 + px1) / 2
        cv = (v - (ry0 + ry1) / 2) * k + (py0 + py1) / 2
        return cu, cv, pts @ d

    _k: np.ndarray = None  # set by `fit` when a stated size is used

    def fit(self, m: trimesh.Trimesh):
        if self.stated:
            ext = m.vertices.max(0) - m.vertices.min(0)
            li, wi = (2, 0) if ext[2] >= ext[0] else (0, 2)
            L, W = max(self.stated[0], self.stated[1]), min(self.stated[0], self.stated[1])
            k = np.ones(3)
            k[li], k[wi], k[1] = L / ext[li], W / ext[wi], self.stated[2] / ext[1]
            self._k = k
        return self


def _uv_points(m: trimesh.Trimesh, faces: np.ndarray, n: int, seed=3):
    """Dense samples on the given faces: positions, normals, UVs."""
    sub = m.submesh([faces], append=True, repair=False)
    pts, fi = trimesh.sample.sample_surface(sub, n, seed=seed)
    bary = trimesh.triangles.points_to_barycentric(sub.vertices[sub.faces[fi]], pts)
    uv = (sub.visual.uv[sub.faces[fi]] * bary[:, :, None]).sum(1) % 1.0
    return pts, sub.face_normals[fi], uv


def oriented(m: trimesh.Trimesh, photo: np.ndarray, az: float, el: float, stated=None):
    """A top or bottom photo has no fixed "up": try the quarter turns and the mirror, keep the one whose outline
    matches the model's from that camera. Returns (photo turned to match, outline match)."""
    pts = scoring.sample(m, 60_000).xyz
    pts = pts - (pts.max(0) + pts.min(0)) / 2
    if stated:
        pts = scoring.fit_to_size(pts, stated)
    target = scoring.outline(pts, az, el)
    best = (-1.0, photo)
    for q in (photo, photo[:, ::-1]):
        for k in range(4):
            r = np.ascontiguousarray(np.rot90(q, k))
            score = scoring.iou(r[..., 3] > 127, target)
            if score > best[0]:
                best = (score, r)
    return best[1], best[0]


def _visible(cu, cv, depth, shape, eps):
    """Keep points that are nearest the camera at their photo pixel (a simple z-buffer)."""
    h, w = shape
    iu = np.clip(cu.astype(int), 0, w - 1)
    iv = np.clip(cv.astype(int), 0, h - 1)
    zbuf = np.full((h, w), -np.inf)
    np.maximum.at(zbuf, (iv, iu), depth)
    return depth >= zbuf[iv, iu] - eps, iu, iv


def _masked_blur(img: np.ndarray, mask: np.ndarray, radius: float) -> np.ndarray:
    """Gaussian blur that only averages pixels inside `mask` (normalised convolution), so texture outside the
    projected area does not bleed in."""
    w = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))
    w = np.asarray(w).astype(float) / 255
    out = np.zeros_like(img)
    for c in range(img.shape[2]):
        ch = Image.fromarray(np.clip(img[..., c] * mask, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))
        out[..., c] = np.asarray(ch).astype(float) / np.maximum(w, 1e-3)
    return out


DETAIL_UP, DETAIL_DOWN = 45.0, 60.0  # fine detail may lighten or darken the surface by at most this (0..255)
KEEP_MODEL_DETAIL = 0.25  # how much of the model's own fine detail stays under the photo's
COLOUR_PULL = 0.3  # how far the broad colour moves toward the photos (their lighting is in it, so not all the way)


def project_photos(m: trimesh.Trimesh, cutouts: dict, poses: dict, ious: dict, stated=None, views=None,
                   region_faces: np.ndarray | None = None, n=300_000) -> Edit:
    """Bring fine detail from the seller's photos (a logo, fine print, a grip pattern) onto the texture where a
    view sees the surface nearly head-on.

    Photos carry the room's lighting: shine, shadows, and a different exposure in each photo. Copied as they are,
    they made the surface patchy (Razer mouse). So only the fine detail is taken from the photos; the broad
    colour stays the model's own (moved a little toward the photos), each photo is matched in brightness to the
    model before it is used, and the cut-out's rim (where background creeps in) is left out."""
    tex = texture_of(m)
    if tex is None or getattr(m.visual, "uv", None) is None:
        return Edit(m.copy(), "project_photos", note="The model has no texture to change.")
    T = np.asarray(tex).astype(float)
    th, tw = T.shape[:2]
    # One photo per texel, the one that sees it most head-on. Blending several misaligned photos pasted a second,
    # ghost scroll wheel onto the Razer; with one winner a detail appears once.
    best_w = np.zeros((th, tw), np.float32)
    col = np.zeros((th, tw, 3), np.float32)
    used, skipped = [], []
    fn = m.face_normals
    wanted = list(views or scoring.SIDE_VIEWS)
    for extra in ("top", "bottom"):  # straight-down and straight-up photos are the best source for those faces
        if extra in cutouts and extra not in wanted:
            wanted.append(extra)
    has_top = "top" in wanted and "top" in cutouts
    has_bottom = "bottom" in wanted and "bottom" in cutouts
    for view in wanted:
        if view not in cutouts:
            continue
        side = view in scoring.SIDE_VIEWS
        if side and (view not in poses or (ious.get(view) or 0) < MIN_IOU):
            skipped.append(view)
            continue
        az0, el0 = scoring.VIEWS[view]
        if side:
            az, el = az0 + poses[view].get("azimuth_offset_deg", 0), poses[view].get("elevation_deg", 0)
            photo = cutouts[view]
        else:
            az, el = az0, el0
            photo, fit_iou = oriented(m, cutouts[view], az, el, stated)
            if fit_iou < MIN_IOU:
                skipped.append(view)
                continue
        rim = max(3, int(min(photo.shape[:2]) * 0.008)) | 1
        inner = np.asarray(Image.fromarray(photo[..., 3]).filter(ImageFilter.MinFilter(rim))) > 200
        pm = PhotoMap.build(m, photo, az, el, stated).fit(m)
        d = pm.view_dir()
        ok_face = fn @ d > HEAD_ON
        if side:  # a side photo taken from above sees the top at a slant: leave the top to the top photo
            if has_top:
                ok_face &= fn[:, 1] < HEAD_ON
            if has_bottom:
                ok_face &= fn[:, 1] > -HEAD_ON
        faces = np.flatnonzero(ok_face)
        if region_faces is not None:
            faces = faces[region_faces[faces]]
        if not len(faces):
            continue
        pts, nrm, uv = _uv_points(m, faces, n)
        cu, cv, depth = pm.pixels(pts)
        vis, iu, iv = _visible(cu, cv, depth, photo.shape[:2], eps=0.01 * float(np.ptp(depth) or 1))
        ok = vis & inner[iv, iu]
        if ok.sum() < 200:
            continue
        tu = np.clip((uv[:, 0] * (tw - 1)).astype(int), 0, tw - 1)
        tv = np.clip(((1 - uv[:, 1]) * (th - 1)).astype(int), 0, th - 1)
        a = photo[iv, iu, :3].astype(float)
        # this photo's exposure and white balance, matched to the model's colours where it lands
        gain = np.clip(np.median(T[tv[ok], tu[ok]], 0) / np.maximum(np.median(a[ok], 0), 1.0), 0.5, 2.0)
        w = np.clip((nrm @ d - HEAD_ON) / (1 - HEAD_ON), 0, 1) ** 2 + 1e-3
        acc = np.zeros((th, tw, 3), np.float32)
        ws = np.zeros((th, tw), np.float32)
        cnt = np.zeros((th, tw), np.float32)
        np.add.at(acc, (tv[ok], tu[ok]), (a[ok] * gain * w[ok, None]).astype(np.float32))
        np.add.at(ws, (tv[ok], tu[ok]), w[ok].astype(np.float32))
        np.add.at(cnt, (tv[ok], tu[ok]), 1)
        here = cnt > 0
        score = np.zeros_like(ws)
        score[here] = ws[here] / cnt[here]  # how head-on this photo sees each texel
        win = score > best_w
        col[win] = acc[win] / ws[win, None]
        best_w[win] = score[win]
        used.append(view)
    if not used:
        why = f" The {', '.join(skipped)} view{'s' if len(skipped) > 1 else ''} match the model too poorly." if skipped else ""
        return Edit(m.copy(), "project_photos", note="No photo could be used." + why, params={"skipped": skipped})
    hit = best_w > 0
    col = col.astype(float)
    wsum = best_w.astype(float)
    # fill one-texel gaps between samples
    for _ in range(2):
        grow = np.asarray(Image.fromarray(hit.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0
        new = grow & ~hit
        if not new.any():
            break
        blur = np.asarray(Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(1))).astype(float)
        cnt = np.asarray(Image.fromarray(hit.astype(np.uint8) * 255).filter(ImageFilter.BoxBlur(1))).astype(float) / 255
        col[new] = blur[new] / np.maximum(cnt[new, None], 1e-3)
        wsum[new] = wsum[hit].mean() * 0.5
        hit = grow
    # split into broad colour (lighting lives here) and fine detail (logos, print, texture)
    radius = max(3.0, tw / 200)
    low_photo = _masked_blur(col, hit, radius)
    low_model = _masked_blur(T, hit, radius)
    detail = np.clip(col - low_photo, -DETAIL_DOWN, DETAIL_UP)
    base = low_model + KEEP_MODEL_DETAIL * (T - low_model) + COLOUR_PULL * (low_photo - low_model)
    target = np.clip(base + detail, 0, 255)
    alpha = np.clip(wsum / (np.percentile(wsum[hit], 50) or 1), 0, 1)
    alpha = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))) / 255.0
    alpha[~hit] = 0
    out = np.clip(T * (1 - alpha[..., None]) + target * alpha[..., None], 0, 255).astype(np.uint8)
    region = np.zeros(len(m.vertices), bool)
    region[m.faces[region_faces if region_faces is not None else np.arange(len(m.faces))].ravel()] = True
    return Edit(with_texture(m, Image.fromarray(out)), "project_photos", region=region, texels=alpha > 0,
                note=f"Used the {', '.join(used)} photo{'s' if len(used) > 1 else ''}."
                     + (f" Skipped {', '.join(skipped)}." if skipped else ""),
                params={"views": used, "skipped": skipped})


def faces_in_photo_box(m: trimesh.Trimesh, cutouts: dict, poses: dict, view: str, box, stated=None) -> np.ndarray:
    """Faces that a view sees inside a box on its photo. box = (x0, y0, x1, y1) as fractions of the photo."""
    photo = cutouts[view]
    az0, el0 = scoring.VIEWS[view]
    pose = poses.get(view) or {}
    pm = PhotoMap.build(m, photo, az0 + pose.get("azimuth_offset_deg", 0), pose.get("elevation_deg", el0), stated).fit(m)
    h, w = photo.shape[:2]
    c = m.triangles_center
    cu, cv, depth = pm.pixels(c)
    x0, y0, x1, y1 = box
    inside = (cu >= x0 * w) & (cu <= x1 * w) & (cv >= y0 * h) & (cv <= y1 * h)
    facing = m.face_normals @ pm.view_dir() > 0.2
    vis, _, _ = _visible(cu, cv, depth, (h, w), eps=0.03 * float(np.ptp(depth) or 1))
    return inside & facing & vis


def photo_colour_in_box(cutouts: dict, view: str, box) -> list[float] | None:
    photo = cutouts[view]
    h, w = photo.shape[:2]
    x0, y0, x1, y1 = (int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h))
    a = photo[y0:y1, x0:x1].reshape(-1, 4)
    a = a[a[:, 3] > 200]
    return [float(x) for x in np.median(a[:, :3], 0)] if len(a) >= 20 else None


def best_view_of(m: trimesh.Trimesh, faces_mask: np.ndarray, poses: dict, cutouts: dict) -> str | None:
    """The side photo that sees these faces most head-on."""
    if not faces_mask.any():
        return None
    n = (m.face_normals[faces_mask] * m.area_faces[faces_mask, None]).sum(0)
    best, view = -2.0, None
    for v in scoring.SIDE_VIEWS:
        if v not in cutouts:
            continue
        az0, el0 = scoring.VIEWS[v]
        pose = poses.get(v) or {}
        d = scoring.camera(az0 + pose.get("azimuth_offset_deg", 0), pose.get("elevation_deg", el0))[0]
        score = float(n @ d / (np.linalg.norm(n) or 1))
        if score > best:
            best, view = score, v
    return view


def photo_box_of(m: trimesh.Trimesh, faces_mask: np.ndarray, cutouts: dict, poses: dict, view: str,
                 stated=None, pad=0.25) -> list[float] | None:
    """The box (fractions of the cut-out) that these faces cover in one view's photo, padded on each side."""
    photo = cutouts[view]
    az0, el0 = scoring.VIEWS[view]
    pose = poses.get(view) or {}
    pm = PhotoMap.build(m, photo, az0 + pose.get("azimuth_offset_deg", 0), pose.get("elevation_deg", el0), stated).fit(m)
    pts = m.vertices[np.unique(m.faces[faces_mask])]
    cu, cv, _ = pm.pixels(pts)
    h, w = photo.shape[:2]
    x0, x1, y0, y1 = cu.min() / w, cu.max() / w, cv.min() / h, cv.max() / h
    px, py = (x1 - x0) * pad + 0.01, (y1 - y0) * pad + 0.01
    box = [max(0.0, x0 - px), max(0.0, y0 - py), min(1.0, x1 + px), min(1.0, y1 + py)]
    return [round(x, 4) for x in box] if box[2] > box[0] and box[3] > box[1] else None


def photo_colour_of_faces(m: trimesh.Trimesh, faces_mask: np.ndarray, cutouts: dict, poses: dict,
                          stated=None) -> list[float] | None:
    """The photos' colour where these faces are: the median of the cut-out pixels they cover in the best view."""
    view = best_view_of(m, faces_mask, poses, cutouts)
    if not view:
        return None
    box = photo_box_of(m, faces_mask, cutouts, poses, view, stated, pad=0.0)
    return photo_colour_in_box(cutouts, view, box) if box else None


def region_from_faces(m: trimesh.Trimesh, faces_mask: np.ndarray) -> Region:
    verts = np.zeros(len(m.vertices), bool)
    verts[m.faces[faces_mask].ravel()] = True
    c = m.vertices[verts].mean(0) if verts.any() else m.centroid
    return Region(verts, verts.astype(float), c, np.array([0, 1.0, 0]))
