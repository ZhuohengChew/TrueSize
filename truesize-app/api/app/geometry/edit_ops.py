"""Route A of the refine chat (docs/04, phase 3b): fixed, tested edits on a region of the raw mesh.

Every operation is a pure function: it takes a mesh and returns an `Edit` with a new mesh, never changing its
input. Amounts are in the raw mesh's own units; `Frame` converts millimetres on the buyer-facing model into them.
The same file is copied into the Colab worker so Codex edit jobs (route B) can call these operations too.

A region is found by flooding outwards over the mesh's edges from the tapped point, staying within the radius, so
it follows the surface and does not jump to a nearby part that is not connected (a key above the base, say).
"""
from dataclasses import dataclass, field

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFilter

OPS = ["scale_region", "move_region", "flatten", "smooth_region", "delete_region", "fill_holes",
       "remove_floaters", "add_primitive", "tint_region"]
TEXTURE_OPS = {"tint_region"}


@dataclass
class Frame:
    """Maps between the buyer-facing model (metres, y up, floor at 0) and the raw mesh."""
    to_final: np.ndarray  # 4x4, from true_size.raw_to_final

    @property
    def to_raw(self) -> np.ndarray:
        return np.linalg.inv(self.to_final)

    def point(self, p_final) -> np.ndarray:
        return trimesh.transform_points(np.asarray([p_final], float), self.to_raw)[0]

    def direction(self, d_final) -> np.ndarray:
        """A direction (a surface normal, an axis) in raw units, normalised."""
        d = self.to_raw[:3, :3] @ np.asarray(d_final, float)
        return d / (np.linalg.norm(d) or 1.0)

    def mm_per_raw(self) -> np.ndarray:
        """Millimetres per raw unit along each raw axis."""
        return np.linalg.norm(self.to_final[:3, :3], axis=0) * 1000

    def mm_to_raw(self, mm: float, direction=None) -> float:
        """A length in mm as raw units, along `direction` (raw frame) or on average."""
        per = self.mm_per_raw()
        if direction is None:
            return mm / float(per.mean())
        d = np.abs(np.asarray(direction, float))
        d = d / (np.linalg.norm(d) or 1.0)
        return mm / float(np.linalg.norm(per * d) or per.mean())


@dataclass
class Region:
    vertices: np.ndarray  # bool per vertex
    weight: np.ndarray  # 0..1 per vertex: 1 at the centre, smoothly to 0 at the edge (the falloff)
    centre: np.ndarray
    normal: np.ndarray  # mean surface normal of the region, outward

    def faces(self, m: trimesh.Trimesh, all_corners=False) -> np.ndarray:
        inside = self.vertices[m.faces]
        return inside.all(1) if all_corners else inside.any(1)


@dataclass
class Edit:
    mesh: trimesh.Trimesh
    op: str
    kept: np.ndarray | None = None  # for each new vertex, its index in the input mesh (-1 = new); None = same order
    region: np.ndarray | None = None  # bool per input vertex that the edit was meant to change
    texels: np.ndarray | None = None  # bool per texture pixel the edit was allowed to change
    note: str = ""
    params: dict = field(default_factory=dict)


# ------------------------------------------------------------------------------------------------ regions

def vertex_normals(m: trimesh.Trimesh) -> np.ndarray:
    """Area-weighted vertex normals (trimesh's own needs scipy, which the backend does not install)."""
    fn = np.cross(m.vertices[m.faces[:, 1]] - m.vertices[m.faces[:, 0]], m.vertices[m.faces[:, 2]] - m.vertices[m.faces[:, 0]])
    acc = np.zeros((len(m.vertices), 3))
    for k in range(3):
        np.add.at(acc, m.faces[:, k], fn)
    return acc / np.maximum(np.linalg.norm(acc, axis=1, keepdims=True), 1e-12)


def position_groups(m: trimesh.Trimesh) -> np.ndarray:
    """Vertices at the same place (split along UV seams) share a group id, so a region crosses seams."""
    key = np.round(m.vertices / (m.scale * 1e-6 or 1e-9)).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    return inv.ravel()


def region_at(m: trimesh.Trimesh, point, radius: float, falloff=0.5) -> Region:
    """Vertices within `radius` (raw units) of `point`, reached over the surface from the nearest vertex.
    falloff: the outer share of the radius over which the weight drops to 0."""
    point = np.asarray(point, float)
    g = position_groups(m)
    n = g.max() + 1
    gpos = np.zeros((n, 3))
    gpos[g] = m.vertices
    edges = g[m.edges_unique]
    edges = edges[edges[:, 0] != edges[:, 1]]
    dist = np.linalg.norm(gpos - point, axis=1)
    near = dist <= radius
    start = int(np.argmin(dist))
    # flood over edges whose two ends are both inside the sphere
    keep = edges[near[edges[:, 0]] & near[edges[:, 1]]]
    reached = np.zeros(n, bool)
    reached[start] = True
    while len(keep):  # grow one ring of edges at a time; a region is only a few dozen rings wide
        a, b = reached[keep[:, 0]], reached[keep[:, 1]]
        grow = np.r_[keep[a & ~b, 1], keep[b & ~a, 0]]
        if not len(grow):
            break
        reached[grow] = True
    inside = reached[g]
    t = np.clip(dist[g] / max(radius, 1e-12), 0, 1)
    edge = max(1e-6, falloff)
    w = np.where(t <= 1 - edge, 1.0, 0.5 + 0.5 * np.cos(np.pi * (t - (1 - edge)) / edge))
    w = np.where(inside, w, 0.0)
    nrm = vertex_normals(m)[inside].mean(0) if inside.any() else np.array([0, 1.0, 0])
    nrm = nrm / (np.linalg.norm(nrm) or 1.0)
    return Region(inside, w, point, nrm)


def bottom_region(m: trimesh.Trimesh, band: float) -> Region:
    """The underside: vertices within `band` (raw units) of the lowest point, facing down."""
    y = m.vertices[:, 1]
    low = y.min()
    inside = (y <= low + band) & (vertex_normals(m)[:, 1] < 0.3)
    w = np.where(inside, 1.0, 0.0)
    c = m.vertices[inside].mean(0) if inside.any() else m.vertices[np.argmin(y)]
    return Region(inside, w, c, np.array([0, -1.0, 0]))


def _copy(m: trimesh.Trimesh, vertices=None) -> trimesh.Trimesh:
    out = m.copy()
    if vertices is not None:
        out.vertices = vertices
    return out


def _axis_vector(axis, region: Region) -> np.ndarray:
    if axis in (None, "normal"):
        return region.normal
    if isinstance(axis, str):
        return np.eye(3)["xyz".index(axis.lower())]
    a = np.asarray(axis, float)
    return a / (np.linalg.norm(a) or 1.0)


# ------------------------------------------------------------------------------------------------ shape

def move_region(m: trimesh.Trimesh, region: Region, offset) -> Edit:
    """Move the region by `offset` (raw units, xyz), fading out at its edge. "Make the knob stand out 1 mm"."""
    off = np.asarray(offset, float)
    v = m.vertices + region.weight[:, None] * off
    return Edit(_copy(m, v), "move_region", region=region.vertices, params={"offset": off.tolist()})


def scale_region(m: trimesh.Trimesh, region: Region, axis, amount: float) -> Edit:
    """Grow (or shrink, if negative) the region by `amount` raw units along `axis` ("x", "y", "z", "normal" or a
    vector), about its own centre. "Make the handle 2 mm thicker"."""
    a = _axis_vector(axis, region)
    vin = m.vertices[region.vertices]
    if not len(vin):
        return Edit(_copy(m), "scale_region", region=region.vertices, note="The region is empty.")
    along = vin @ a
    ext = float(along.max() - along.min())
    if ext <= 1e-12:
        return Edit(_copy(m), "scale_region", region=region.vertices, note="The region has no depth on that axis.")
    k = (ext + amount) / ext
    c = float((along.max() + along.min()) / 2)
    d = (m.vertices @ a - c) * (k - 1)
    v = m.vertices + (region.weight * d)[:, None] * a
    return Edit(_copy(m, v), "scale_region", region=region.vertices, params={"axis": a.tolist(), "factor": k})


def flatten(m: trimesh.Trimesh, region: Region, plane="fit") -> Edit:
    """Press the region onto a plane. plane="fit": the plane through the region (least squares);
    "bottom": the horizontal plane at the region's lowest few percent, for "the base should be flat"."""
    vin = m.vertices[region.vertices]
    if len(vin) < 3:
        return Edit(_copy(m), "flatten", region=region.vertices, note="The region is too small to flatten.")
    if plane == "bottom":
        n = np.array([0, 1.0, 0])
        c = np.array([0, np.percentile(vin[:, 1], 5), 0])
    else:
        c = vin.mean(0)
        n = np.linalg.svd(vin - c)[2][-1]
    dist = (m.vertices - c) @ n
    v = m.vertices - (region.weight * dist)[:, None] * n
    return Edit(_copy(m, v), "flatten", region=region.vertices, params={"plane": plane, "normal": n.tolist()})


def smooth_region(m: trimesh.Trimesh, region: Region, iterations=10, strength=0.5) -> Edit:
    """Average each region vertex with its neighbours, a few times. Removes bumps and noise."""
    g = position_groups(m)
    n = g.max() + 1
    edges = g[m.edges_unique]
    edges = edges[edges[:, 0] != edges[:, 1]]
    gpos = np.zeros((n, 3)); gpos[g] = m.vertices
    gw = np.zeros(n); np.maximum.at(gw, g, region.weight)
    deg = np.bincount(edges.ravel(), minlength=n).astype(float)
    for _ in range(iterations):
        acc = np.zeros((n, 3))
        np.add.at(acc, edges[:, 0], gpos[edges[:, 1]])
        np.add.at(acc, edges[:, 1], gpos[edges[:, 0]])
        avg = np.where(deg[:, None] > 0, acc / np.maximum(deg, 1)[:, None], gpos)
        gpos = gpos + (strength * gw)[:, None] * (avg - gpos)
    return Edit(_copy(m, gpos[g]), "smooth_region", region=region.vertices, params={"iterations": iterations})


def _keep_faces(m: trimesh.Trimesh, keep_faces: np.ndarray, op: str, region=None, note="") -> Edit:
    out = m.copy()
    out.update_faces(keep_faces)
    used = np.zeros(len(m.vertices), bool)
    used[m.faces[keep_faces].ravel()] = True
    kept = np.flatnonzero(used)
    out.remove_unreferenced_vertices()
    return Edit(out, op, kept=kept, region=region, note=note)


def labels(n: int, pairs: np.ndarray) -> np.ndarray:
    """Connected-component label per node, from node pairs (union-find in numpy; the backend has no scipy).
    `lab` is kept fully compressed: every node points straight at its root."""
    lab = np.arange(n)
    if not len(pairs):
        return lab
    while True:
        ra, rb = lab[pairs[:, 0]], lab[pairs[:, 1]]
        lo = np.minimum(ra, rb)
        new = lab.copy()
        np.minimum.at(new, ra, lo)  # hook each root under the smaller root it touches
        np.minimum.at(new, rb, lo)
        while True:
            nn = new[new]
            if np.array_equal(nn, new):
                break
            new = nn
        if np.array_equal(new, lab):
            return lab
        lab = new


def components(m: trimesh.Trimesh) -> list[np.ndarray]:
    """Face indices of each connected piece, largest area first. Pieces split only along UV seams count as one."""
    g = position_groups(m)
    gf = g[m.faces]
    # two faces touch if they share a vertex position
    fid = np.repeat(np.arange(len(gf)), 3)
    lab = labels(len(gf) + g.max() + 1, np.c_[fid, len(gf) + gf.ravel()])[:len(gf)]
    parts = [np.flatnonzero(lab == x) for x in np.unique(lab)]
    return sorted(parts, key=lambda f: -m.area_faces[f].sum())


def delete_region(m: trimesh.Trimesh, region: Region) -> Edit:
    """Delete the tapped piece. If the tapped point is on a small separate fragment, the whole fragment goes;
    otherwise the faces inside the region go (the hole is left for fill_holes)."""
    parts = components(m)
    hit = region.faces(m, all_corners=False)
    for f in parts[1:]:
        if hit[f].any():
            keep = np.ones(len(m.faces), bool)
            keep[f] = False
            reg = np.zeros(len(m.vertices), bool); reg[m.faces[f].ravel()] = True
            return _keep_faces(m, keep, "delete_region", reg, "Deleted the separate piece that was tapped.")
    keep = ~region.faces(m, all_corners=True)
    return _keep_faces(m, keep, "delete_region", region.vertices)


def remove_floaters(m: trimesh.Trimesh, min_share=0.01) -> Edit:
    """Delete loose pieces smaller than `min_share` of the main piece's surface area."""
    parts = components(m)
    if len(parts) < 2:
        return Edit(_copy(m), "remove_floaters", note="There are no loose pieces.")
    main = m.area_faces[parts[0]].sum()
    keep = np.ones(len(m.faces), bool)
    reg = np.zeros(len(m.vertices), bool)
    gone = 0
    for f in parts[1:]:
        if m.area_faces[f].sum() < min_share * main:
            keep[f] = False
            reg[m.faces[f].ravel()] = True
            gone += 1
    return _keep_faces(m, keep, "remove_floaters", reg, f"Removed {gone} loose piece{'s' if gone != 1 else ''}.")


def boundary_loops(m: trimesh.Trimesh) -> list[list[int]]:
    """Holes as loops of vertex-position groups, in the order that winds new faces outwards. Each open edge
    (used by one face only) is walked against its face's direction, so two holes that touch at one corner
    still come out as two loops."""
    g = position_groups(m)
    gf = g[m.faces]
    directed = np.r_[gf[:, [0, 1]], gf[:, [1, 2]], gf[:, [2, 0]]]
    directed = directed[directed[:, 0] != directed[:, 1]]
    key = np.sort(directed, axis=1)
    _, inv, count = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    open_e = directed[count[inv.ravel()] == 1]
    nxt: dict[int, list[int]] = {}
    for a, b in open_e:  # the hole runs b -> a
        nxt.setdefault(int(b), []).append(int(a))
    loops = []
    for start in list(nxt):
        while nxt.get(start):
            loop, cur = [start], nxt[start].pop()
            while cur != start and nxt.get(cur) and len(loop) <= 10_000:
                loop.append(cur)
                cur = nxt[cur].pop()
            if cur == start:
                loops += [x for x in simple_loops(loop) if len(x) >= 3]
    return loops


def simple_loops(loop: list[int]) -> list[list[int]]:
    """Split a loop that passes a vertex twice (two holes touching at a corner) into simple loops."""
    out, stack, at = [], [], {}
    for v in loop:
        if v in at:
            i = at[v]
            out.append(stack[i:])
            for x in stack[i + 1:]:
                at.pop(x, None)
            stack = stack[:i + 1]
        else:
            at[v] = len(stack)
            stack.append(v)
    out.append(stack)
    return out


def fill_holes(m: trimesh.Trimesh, max_edges=200) -> Edit:
    """Close holes up to `max_edges` around with a fan of faces from their centre. The new faces take the
    texture colour of the hole's edge, so no grey patch appears."""
    g = position_groups(m)
    first = np.zeros(g.max() + 1, int)
    first[g[::-1]] = np.arange(len(g))[::-1]  # one vertex per position group
    loops = [lp for lp in boundary_loops(m) if len(lp) <= max_edges]
    if not loops:
        return Edit(_copy(m), "fill_holes", note="There are no holes to close.")
    verts, faces = [m.vertices], [m.faces]
    uv = getattr(m.visual, "uv", None)
    uvs = [uv] if uv is not None else None
    n = len(m.vertices)
    for lp in loops:
        idx = first[lp]
        c = m.vertices[idx].mean(0)
        verts.append(c[None])
        new_faces = np.c_[np.full(len(idx), n), idx, np.roll(idx, -1)]
        faces.append(new_faces)
        if uvs is not None:
            uvs.append(uv[idx[:1]])
        n += 1
    out_v, out_f = np.vstack(verts), np.vstack(faces)
    vis = trimesh.visual.TextureVisuals(uv=np.vstack(uvs), material=m.visual.material) if uvs is not None else None
    out = trimesh.Trimesh(out_v, out_f, visual=vis, process=False)
    kept = np.r_[np.arange(len(m.vertices)), np.full(len(out_v) - len(m.vertices), -1)]
    return Edit(out, "fill_holes", kept=kept, note=f"Closed {len(loops)} hole{'s' if len(loops) != 1 else ''}.")


def add_primitive(m: trimesh.Trimesh, region: Region, kind: str, size, depth: float | None = None) -> Edit:
    """Add a box or cylinder on the surface at the region's centre, pointing out along its normal, coloured like
    the surface there. size: (width, height) for a box or diameter for a cylinder, raw units; depth: how far it
    stands out. For a part that is clearly in the photos but missing from the model (a button, a foot)."""
    n = region.normal
    if kind == "cylinder":
        d = float(np.atleast_1d(size)[0])
        h = depth or d / 2
        prim = trimesh.creation.cylinder(radius=d / 2, height=h, sections=32)
    else:
        w, hh = (list(np.atleast_1d(size)) * 2)[:2]
        h = depth or min(w, hh) / 2
        prim = trimesh.creation.box(extents=(float(w), float(hh), float(h)))
    prim.apply_translation([0, 0, h / 2 - h * 0.15])  # sink 15% into the surface so there is no gap
    T = trimesh.geometry.align_vectors([0, 0, 1], n)
    T[:3, 3] = region.centre
    prim.apply_transform(T)
    nearest = int(np.argmin(np.linalg.norm(m.vertices - region.centre, axis=1)))
    uv = getattr(m.visual, "uv", None)
    verts = np.vstack([m.vertices, prim.vertices])
    faces = np.vstack([m.faces, prim.faces + len(m.vertices)])
    if uv is not None:
        uv2 = np.vstack([uv, np.repeat(uv[nearest][None], len(prim.vertices), 0)])
        vis = trimesh.visual.TextureVisuals(uv=uv2, material=m.visual.material)
    else:
        vis = None
    out = trimesh.Trimesh(verts, faces, visual=vis, process=False)
    kept = np.r_[np.arange(len(m.vertices)), np.full(len(prim.vertices), -1)]
    return Edit(out, "add_primitive", kept=kept, region=region.vertices, params={"kind": kind})


# ------------------------------------------------------------------------------------------------ texture

def texture_of(m: trimesh.Trimesh) -> Image.Image | None:
    mat = getattr(m.visual, "material", None)
    tex = getattr(mat, "baseColorTexture", None) or getattr(mat, "image", None)
    return tex.convert("RGB") if tex is not None else None


def texel_mask(m: trimesh.Trimesh, faces: np.ndarray, size) -> np.ndarray:
    """Texture pixels covered by the given faces' UV triangles."""
    w, h = size
    uv = m.visual.uv[m.faces[faces]] % 1.0
    im = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(im)
    for tri in uv:
        dr.polygon([(x * (w - 1), (1 - y) * (h - 1)) for x, y in tri], fill=255, outline=255)
    return np.asarray(im) > 0


def with_texture(m: trimesh.Trimesh, tex: Image.Image) -> trimesh.Trimesh:
    out = m.copy()
    mat = out.visual.material
    if hasattr(mat, "baseColorTexture"):
        mat.baseColorTexture = tex
    else:
        mat.image = tex
    return out


def tint_region(m: trimesh.Trimesh, region: Region, colour=None, factor: float | None = None) -> Edit:
    """Shift the colour of the region toward `colour` (RGB 0..255), or make it lighter (factor > 1) or darker
    (factor < 1), keeping the shading and detail. The edge is blended over a few pixels."""
    tex = texture_of(m)
    if tex is None or getattr(m.visual, "uv", None) is None:
        return Edit(_copy(m), "tint_region", region=region.vertices, note="The model has no texture to change.")
    mask = texel_mask(m, np.flatnonzero(region.faces(m)), tex.size)
    if not mask.any():
        return Edit(_copy(m), "tint_region", region=region.vertices, note="The region covers no texture.")
    soft = np.asarray(Image.fromarray(mask.astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(2))) / 255.0
    soft = np.maximum(soft, mask * 1.0)
    a = np.asarray(tex).astype(float)
    if colour is not None:
        med = np.median(a[mask], 0)
        gain = np.asarray(colour, float) / np.maximum(med, 1.0)
        target = a * gain
    else:
        target = a * float(factor or 1.0)
    out = np.clip(a + soft[..., None] * (target - a), 0, 255).astype(np.uint8)
    edit = Edit(with_texture(m, Image.fromarray(out)), "tint_region", region=region.vertices, texels=soft > 0,
                params={"colour": None if colour is None else [float(c) for c in colour], "factor": factor})
    return edit
