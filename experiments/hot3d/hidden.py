"""Rear-contact probes on calibrated stereo crops."""

import cv2
import numpy as np
import trimesh
from draft import frame, mask, pose, project_world, save


def rays(cam, xy):
    # Iteratively invert the calibrated projection, parameterizing rays by z=1.
    r, t = pose(cam["T_world_from_camera"])
    f, cx, cy, *_ = cam["calibration"]["projection_params"]
    d = np.column_stack([(xy - [cx, cy]) / f, np.ones(len(xy))])
    for _ in range(60):
        err = xy - project_world(cam, d @ r.T + t)
        if np.max(abs(err)) < 1e-5:
            return d @ r.T
        d[:, :2] += err / f
    raise ValueError("ray reprojection error")


def spans(mesh, cam, xy):
    dirs = rays(cam, xy)
    dirs /= np.linalg.norm(dirs, axis=1)[:, None]
    origin = pose(cam["T_world_from_camera"])[1]
    points, ids, _ = mesh.ray.intersects_location(
        np.broadcast_to(origin, dirs.shape), dirs
    )
    distances = np.linalg.norm(points - origin, axis=1)
    near = np.full(len(xy), np.inf)
    far = np.zeros(len(xy))
    np.minimum.at(near, ids, distances)
    np.maximum.at(far, ids, distances)
    return near, far - near


def generate(clip, keys):
    rng = np.random.default_rng(72 + clip)
    cam, o, images = frame(clip, 0)
    sheets = []
    truth = []
    for key in keys:
        mesh = trimesh.load_scene(f"models/{key}.glb").to_geometry()
        rotation, translation = pose(o[key]["T_world_from_object"])
        mesh.vertices = mesh.vertices @ rotation.T + translation
        visible = mask(o[key], "masks_modal")
        pixels = np.argwhere(
            cv2.erode(visible.astype("uint8"), np.ones((3, 3), np.uint8))
        )[:, ::-1]
        # The object mask misses the forearm above the keyboard.
        if key == 28:
            pixels = pixels[(pixels[:, 0] < 409) & (pixels[:, 1] > 460)]
        pixels = rng.permutation(pixels)[:180]
        offsets = np.array([[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]])
        near, length = spans(mesh, cam, (pixels[:, None] + offsets).reshape(-1, 2))
        length = length.reshape(-1, 5)
        near = near.reshape(-1, 5)[:, 0]
        valid = np.flatnonzero(length.min(1) > 0.002)
        x, y, u, v = map(int, o[key]["boxes_amodal"]["1201-1"])
        left, top = max(0, x - 20), max(0, y - 20)
        crops = [im[top : v + 65, left : u + 20] for im in images]
        scale = 750 / max(crops[0].shape[:2])
        for _ in range(40000):
            idx = rng.choice(valid, 5, replace=False)
            xy = pixels[idx]
            if (
                min(
                    np.linalg.norm(x - y) for i, x in enumerate(xy) for y in xy[i + 1 :]
                )
                * scale
                < 39
            ):
                continue
            values = length[idx]
            winner = values[:, 0].argmax()
            gap = values[winner].min() - np.delete(values, winner, axis=0).max()
            shortest = values[:, 0].argmin()
            lower = np.delete(values, shortest, axis=0).min() - values[shortest].max()
            if min(lower, gap) > max(0.0015, 0.045 * values.max()):
                break
        else:
            raise ValueError(key)
        print(
            key,
            "minimum gap (mm)",
            round(min(gap, lower) * 1000, 2),
            "nearest surface wins",
            winner == near[idx].argmin(),
        )
        truth.append([int(winner) + 1, int(shortest) + 1])
        panels = [
            cv2.resize(c, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
            for c in crops
        ]
        marked = panels[0].copy()
        for n, p in enumerate(xy, 1):
            a = np.rint((p - [left, top] + 0.5) * scale - 0.5).astype("int32")
            cv2.circle(marked, a, 5, (0, 255, 255), -1)
            cv2.circle(marked, a, 6, (0, 0, 0), 1)
            for color, w in [((0, 0, 0), 4), ((0, 255, 255), 2)]:
                cv2.putText(marked, str(n), a + [-7, -10], 0, 0.65, color, w)
        parts = [marked, *panels]
        sheets.append(
            np.hstack(parts) if marked.shape[0] > marked.shape[1] else np.vstack(parts)
        )
    save(
        f"probe{clip}",
        """Each sheet has three equally scaled crops in reading order: marked left, clean left, clean right. For each yellow dot use the viewing ray from the left camera through the dot center. Two point probes approach the target object on that same line, one from the camera and one from beyond the object. Each stops on first mesh contact. Which dots give the LONGEST and SHORTEST straight-line distances between contacts? Include air gaps inside the span. Ignore other objects. Return just a JSON array of five [longestID,shortestID] pairs in sheet order.""",
        sheets,
        truth,
    )


if __name__ == "__main__":
    generate(0, [4, 13, 15, 23, 33])
    generate(6, [28, 30, 31, 7, 9])
