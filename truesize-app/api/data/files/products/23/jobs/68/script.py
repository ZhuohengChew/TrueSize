import cv2
import numpy as np
import trimesh
from PIL import Image


def top_map(mesh, x0, z0, step, width, height):
    """Rasterize the highest surface and its original atlas coordinates."""
    depth = np.full((height, width), -np.inf)
    uv = np.full((height, width, 2), np.nan)
    for face in mesh.faces:
        xyz = mesh.vertices[face]
        xy = (xyz[:, [0, 2]] - [x0, z0]) / step
        lo = np.maximum(np.ceil(xy.min(axis=0)).astype(int), 0)
        hi = np.minimum(np.floor(xy.max(axis=0)).astype(int), [width-1, height-1])
        if np.any(lo > hi):
            continue
        a, b = xy[1:] - xy[0]
        det = a[0]*b[1] - a[1]*b[0]
        if abs(det) < 1e-10:
            continue
        y, x = np.mgrid[lo[1]:hi[1]+1, lo[0]:hi[0]+1]
        dx, dy = x - xy[0, 0], y - xy[0, 1]
        u = (dx*b[1] - dy*b[0])/det
        v = (a[0]*dy - a[1]*dx)/det
        weights = np.stack([1-u-v, u, v], axis=-1)
        h = weights @ xyz[:, 1]
        visible = (weights.min(axis=-1) >= -1e-7) & (h > depth[y, x])
        yy, xx = y[visible], x[visible]
        depth[yy, xx] = h[visible]
        uv[yy, xx] = weights[visible] @ mesh.visual.uv[face]
    return depth, uv


def atlas_xy(uv, image):
    return (uv * [1, -1] + [0, 1]) * [image.shape[1]-1, image.shape[0]-1]


def feather(shape, points, radius):
    mask = np.zeros(shape, np.uint8)
    cv2.fillPoly(mask, [np.array(points, np.int32)], 1)
    distance = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    return np.clip(distance / radius, 0, 1)


def main():
    scene = trimesh.load('source.glb', process=False)
    mesh = next(iter(scene.geometry.values()))
    texture = np.asarray(mesh.visual.material.baseColorTexture.convert('RGB'))
    # Top projection with the mouse nose down. Coordinates below are in
    # this projection, with 0.002 model units per pixel.
    origin = np.array([-.66, -1.01])
    step = .002
    depth, uv = top_map(mesh, *origin, step, 420, 885)
    xy = atlas_xy(np.nan_to_num(uv), texture).astype('float32')
    rgb = cv2.remap(texture, xy, None, cv2.INTER_LINEAR)
    y, x = np.indices(depth.shape, dtype=np.float32)

    # Sample the intact tread strip to the right of the atlas seam that
    # crosses the original wheel. Fit it to the raised wheel's footprint.
    tread = cv2.remap(
        rgb, (346 + (x-255)*.24).astype('float32'),
        (681 + (y-590)*.95).astype('float32'), cv2.INTER_LINEAR,
    )
    wheel = feather(depth.shape, [
        (265, 588), (322, 588), (335, 607), (335, 768),
        (322, 784), (268, 784), (254, 770), (254, 609),
    ], 5)

    old = feather(depth.shape, [
        (338, 677), (369, 674), (386, 696), (392, 739),
        (392, 799), (379, 842), (359, 868), (327, 876),
        (282, 872), (273, 849), (274, 810), (285, 777),
        (320, 766), (340, 751),
    ], 5)
    # Match the dark slot on its own side of the seam. On the adjacent
    # button, use nearby unmarked plastic and retain the dark gap edge.
    shell_x = np.clip(409 + (388-x)*.27, 405, 418)
    shell = cv2.remap(rgb, shell_x.astype('float32'), y, cv2.INTER_LINEAR)
    slot = cv2.remap(rgb, np.clip(x, 260, 326).astype('float32'),
                     (881 + (y-840)*.08).astype('float32'), cv2.INTER_LINEAR)
    repair = np.where((x < 344)[..., None], slot, shell)
    gap_edge = (x >= 366) | (y < 697)
    old *= np.where(gap_edge, np.clip((rgb.mean(axis=2)-30)/38, 0, 1), 1)
    painted = rgb*(1-old[..., None]) + repair*old[..., None]
    painted = painted*(1-wheel[..., None]) + tread*wheel[..., None]

    # Bake in the original UVs. Rasterizing in atlas space writes each
    # texel once per triangle and avoids holes caused by forward splatting.
    result = texture.copy()
    atlas = atlas_xy(mesh.visual.uv, texture)
    surface = (mesh.vertices[:, [0, 2]] - origin)/step
    for face in mesh.faces:
        p = surface[face]
        if np.any(p.max(0) < [251, 585]) or np.any(p.min(0) > [395, 872]):
            continue
        tri = atlas[face]
        lo = np.maximum(np.floor(tri.min(0)).astype(int), 0)
        hi = np.minimum(np.ceil(tri.max(0)).astype(int), np.array(texture.shape[1::-1])-1)
        a, b = tri[1:] - tri[0]
        det = a[0]*b[1] - a[1]*b[0]
        if abs(det) < 1e-10:
            continue
        yy, xx = np.mgrid[lo[1]:hi[1]+1, lo[0]:hi[0]+1]
        dx, dy = xx-tri[0, 0], yy-tri[0, 1]
        u, v = (dx*b[1]-dy*b[0])/det, (a[0]*dy-a[1]*dx)/det
        weights = np.stack([1-u-v, u, v], axis=-1)
        inside = weights.min(axis=-1) >= -.025
        coords = weights[inside] @ p
        ix, iy = np.rint(coords).astype(int).T
        ix = ix.clip(0, depth.shape[1]-1)
        iy = iy.clip(0, depth.shape[0]-1)
        height = weights[inside] @ mesh.vertices[face, 1]
        changed = ((wheel[iy, ix] + old[iy, ix]) > 0) & (abs(height-depth[iy, ix]) < .012)
        result[yy[inside][changed], xx[inside][changed]] = painted[iy[changed], ix[changed]].round().astype(np.uint8)

    mesh.visual.material.baseColorTexture = Image.fromarray(result)
    scene.export('out.glb')


if __name__ == '__main__':
    main()
