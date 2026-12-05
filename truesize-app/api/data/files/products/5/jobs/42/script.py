"""Retexture the four legs of source.glb and export out.glb."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
import trimesh

ROOT = Path(__file__).resolve().parent


def wood_patch(texture, uv, faces):
    """Place the wood in an unused area of the existing texture atlas."""
    height, width = texture.shape[:2]
    pixels = np.rint(uv * [width - 1, 1 - height] + [0, height - 1]).astype(np.int32)
    occupied = np.zeros((height, width), np.uint8)
    for triangle in pixels[faces]:
        cv2.fillConvexPoly(occupied, triangle, 1)
    distance = cv2.distanceTransform(1 - occupied, cv2.DIST_C, 3)
    distance[:48] = distance[-48:] = 0
    distance[:, :48] = distance[:, -48:] = 0
    row, col = np.unravel_index(distance.argmax(), distance.shape)

    patch_width, patch_height = 48, 64
    if distance[row, col] < 48:
        raise ValueError("No room for a padded wood patch in the source atlas")
    left, top = col - patch_width // 2, row - patch_height // 2
    if left < 0 or top < 0 or left + patch_width > width or top + patch_height > height:
        raise ValueError("The wood patch would extend past the texture atlas")

    y, x = np.mgrid[:patch_height, :patch_width]
    grain = (2 * np.sin(x * 0.9 + 0.5 * np.sin(y * 0.11))
             + 1.5 * np.sin(x * 2.1 + y * 0.04))
    texture[top:top + patch_height, left:left + patch_width, :3] = np.rint(
        [46, 20, 11] + grain[..., None] * [1, 0.65, 0.4]
    ).astype(np.uint8)
    return np.array([left + 8, top + 8]), np.array([patch_width - 16, patch_height - 16])


def main():
    scene = trimesh.load(ROOT / "source.glb", force="scene", process=False)
    (mesh,) = scene.geometry.values()
    vertices, faces = np.asarray(mesh.vertices), np.asarray(mesh.faces)
    x, y, z = mesh.triangles_center.T

    # The upholstery flares out where the four tapered legs meet the chair.
    front = (y < -0.799) & (np.abs(x) > 0.50) & (z > 0.67)
    rear = (y < -0.817) & (np.abs(x) > 0.57) & (z < -0.44)
    legs = front | rear

    uv = mesh.visual.uv.copy()
    material = mesh.visual.material.copy()
    source_texture = material.baseColorTexture
    texture = np.array(source_texture)
    origin, span = wood_patch(texture, uv, faces)
    material.baseColorTexture = Image.fromarray(texture)

    # Duplicate only the UV seam vertices shared by wood and upholstery.
    leg_vertices = np.unique(faces[legs])
    shared = np.intersect1d(leg_vertices, faces[~legs])
    remap = np.arange(len(vertices))
    remap[shared] = np.arange(len(vertices), len(vertices) + len(shared))
    vertex_source = np.r_[np.arange(len(vertices)), shared]
    new_faces = faces.copy()
    new_faces[legs] = remap[faces[legs]]
    uv = uv[vertex_source]
    for end in (front, rear):
        for side in (-1, 1):
            ids = np.unique(faces[end & (x * side > 0)])
            points = vertices[ids]
            coordinates = np.column_stack((points[:, 0] + points[:, 2], -points[:, 1]))
            normalized = (coordinates - coordinates.min(axis=0)) / np.ptp(coordinates, axis=0)
            pixels = origin + normalized * span
            uv[remap[ids]] = (pixels / (np.array(source_texture.size) - 1)) * [1, -1] + [0, 1]

    normals = mesh._cache.cache.get("vertex_normals")
    edited = trimesh.Trimesh(
        vertices=vertices[vertex_source],
        faces=new_faces,
        vertex_normals=None if normals is None else normals[vertex_source],
        visual=trimesh.visual.TextureVisuals(uv=uv, material=material),
        process=False,
    )
    scene.geometry.update({next(iter(scene.geometry)): edited})
    scene.export(ROOT / "out.glb")


if __name__ == "__main__":
    main()
