"""Align the four wooden legs of source.glb and write out.glb."""
from pathlib import Path

import numpy as np
import trimesh


def reshape_legs(mesh):
    """Adjust horizontal sections while keeping the floor and joints fixed."""
    original = mesh.vertices.copy()
    x, y, z = original.T

    # Section midpoints measured in model space, from the sole to the joint.
    heights = [-1.0, -.98, -.96, -.94, -.92, -.90, -.88, -.86, -.84, -.82, -.81]
    rear_depth = [-.585, -.578, -.570, -.561, -.548, -.539, -.529, -.521,
                  -.516, -.507, -.503]
    for side, rear_x, front_x, front_sole in [
        (-1, -.640, -.587, -.587),
        (1, .630, .579, .579),
    ]:
        corner = side * x > .49

        # Positive Z faces forward. Preserve the existing taper along Z,
        # and remove the small variation in the front legs' lateral axes.
        front = corner & (z > .64) & (y < -.815)
        front_height = np.clip((y[front] - heights[0]) / .185, 0, 1)
        old_x = front_sole + side * .001 * np.sin(np.pi * front_height)
        joint_weight = np.clip((-.815 - y[front]) / .018, 0, 1)
        mesh.vertices[front, 0] += (front_x - old_x) * joint_weight
        mesh.vertices[front, 2] += (.741 - np.interp(
            y[front], heights, [.741, .741, .741, .739, .741, .741,
                                .7415, .741, .7415, .741, .741]
        )) * joint_weight

        # Keep X centered under each rear corner and taper toward the floor.
        # The rear axis runs straight back by 0.082 model units at the sole.
        rear = corner & (z < -.44) & (y < -.815)
        distance = np.clip((-.815 - y[rear]) / .185, 0, 1)
        joint_weight = np.clip((-.815 - y[rear]) / .014, 0, 1)
        target_depth = -.505 - .082 * distance
        old_depth = np.interp(y[rear], heights, rear_depth)
        mesh.vertices[rear, 2] += (target_depth - old_depth) * joint_weight
        mesh.vertices[rear, 0] = rear_x + (x[rear] - rear_x) * (1 - .18 * distance)

    assert np.array_equal(mesh.bounds, np.array([original.min(0), original.max(0)]))


def main():
    folder = Path(__file__).resolve().parent
    scene = trimesh.load(folder / "source.glb", force="scene", process=False)
    mesh, = scene.geometry.values()
    reshape_legs(mesh)
    scene.export(folder / "out.glb")


if __name__ == "__main__":
    main()
