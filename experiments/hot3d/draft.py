"""Generate local HOT3D spatial pilots. Run from the data directory."""

import json
import tarfile
from pathlib import Path

import cv2
import numpy as np
import trimesh
from scipy.spatial.transform import Rotation


def pose(record):
    return Rotation.from_quat(
        np.roll(record["quaternion_wxyz"], -1)
    ).as_matrix(), np.array(record["translation_xyz"])


def vertices(k):
    return trimesh.load_scene(f"models/{k}.glb").to_geometry().vertices


def frame(clip, index):
    with tarfile.open(f"{clip}.tar") as tar:

        def get(suffix):
            return tar.extractfile(f"{index:06}.{suffix}").read()

        cam = json.loads(get("cameras.json"))["1201-1"]
        objects = {int(k): v[0] for k, v in json.loads(get("objects.json")).items()}
        images = [
            cv2.imdecode(np.frombuffer(get(f"image_1201-{eye}.jpg"), np.uint8), 1)
            for eye in [1, 2]
        ]
    return cam, objects, images


def mask(o, field="masks_amodal"):
    m = o[field]["1201-1"]
    pixels = np.zeros(m["height"] * m["width"], bool)
    for start, count in np.array(m["rle"]).reshape(-1, 2):
        pixels[start : start + count] = True
    return pixels.reshape(m["height"], m["width"])


def world(o, k):
    r, t = pose(o[k]["T_world_from_object"])
    return vertices(k) @ r.T + t


def save(name, prompt, images, truth):
    path = Path("spatial") / name
    path.mkdir(parents=True, exist_ok=True)
    for i, im in enumerate(images, 1):
        if not cv2.imwrite(str(path / f"{i}.png"), im):
            raise OSError(path)
    (path / "prompt.txt").write_text(prompt)
    (path / "truth.json").write_text(json.dumps(truth, indent=2))
    print(name, truth)


def visibility():
    images = [frame(0, 0)[2][0]]
    truth = []
    for clip, i, target, blocker in [
        (1, 80, 13, 15),
        (2, 108, 33, 4),
        (1, 140, 13, 15),
        (2, 112, 15, 4),
    ]:
        cam, o, ims = frame(clip, i)
        R, T = pose(cam["T_world_from_camera"])

        near, far = [((world(o, k) - T) @ R)[:, 2] for k in (blocker, target)]
        if near.max() >= far.min():
            raise ValueError("Ambiguous depth order")
        a, b = mask(o[target]), mask(o[blocker])
        truth.append(round(float(100 * (a & b).sum() / a.sum()), 3))
        images.append(ims[0])
    save(
        "visibility",
        """First image: reference layout. The two standing bottles are mustard (closer to the wooden spoon) and ranch. Then four independent left-eye queries. Imagine only the named pair is opaque. Ignore hands and all other objects. Remove the nearer object without moving the camera. Estimate the newly revealed area as a percentage of the entire projected silhouette of the rear object in the image. Count pixels, including those originally hidden. Ordered queries (near -> rear): ranch bottle -> mustard bottle, wooden spoon -> remote, ranch bottle -> mustard bottle, wooden spoon -> ranch bottle. Return JSON [percent1,percent2,percent3,percent4]. Pass if each absolute error is at most 10 percentage points.""",
        images,
        truth,
    )


def project_world(cam, points):
    R, T = pose(cam["T_world_from_camera"])
    f, cx, cy, *p = cam["calibration"]["projection_params"]
    x, y, z = ((points - T) @ R).T
    r = np.hypot(x, y)
    theta = np.arctan2(r, z)
    scale = (
        theta
        / np.maximum(r, 1e-15)
        * (1 + sum(p[j] * theta ** (2 * j + 2) for j in range(6)))
    )
    v = np.column_stack([x, y]) * scale[:, None]
    t = np.array(p[6:8])
    v = v * (1 + 2 * (v @ t)[:, None]) + t * (v * v).sum(1)[:, None]
    return v * f + [cx, cy]


def constraints():
    cam, o, ims = frame(0, 0)
    keys = [4, 13, 15, 33, 23]
    hull = [cv2.convexHull(world(o, k)[:, [0, 2]].astype("float32")) for k in keys]
    # Translation distances in the table's XZ plane. No rotation or lifting.
    steps = np.array(
        [[-0.48, 0], [0, 0.42], [0, 0.42], [0, -0.42], [0.48, 0]], np.float32
    )

    def hits(a, b):
        return cv2.intersectConvexConvex(1000 * a, 1000 * b)[0] > 1e-3

    edges = []
    for i, (h, d) in enumerate(zip(hull, steps)):
        swept = cv2.convexHull(np.concatenate([h, h + d]))
        blockers = []
        for j, fixed in enumerate(hull):
            if i == j:
                continue
            assert not hits(h, fixed)
            if hits(swept, fixed):
                blockers.append(j + 1)
        edges.append(blockers)

    # Reproject direction arrows at the table plane with the calibrated fisheye.
    def project(pt):
        return tuple(
            np.rint(project_world(cam, np.array([[pt[0], 0.72, pt[1]]]))[0]).astype(int)
        )

    arrows = []
    for j, (h, d) in enumerate(zip(hull, steps), 1):
        image = ims[0].copy()
        pt = h.mean(axis=0)[0]
        a = project(pt)
        b = project(pt + d)
        cv2.arrowedLine(image, a, b, (0, 165, 255), 2, tipLength=0.05)
        cv2.putText(image, str(j), a, 0, 0.85, (0, 0, 255), 3)
        arrows.append(image[120:870, 160:960])
    save(
        "constraints",
        """You have the left and right views, then five left crops in ID order showing one translation per crop (arrow tail to tip projected onto the tabletop). Model each object by the convex hull of its top-down footprint. Objects 1..5 are wooden spoon, mustard bottle, ranch bottle, remote, glasses. Consider each arrow independently from the original layout. Translate that object by the full arrow, no rotation. Which other footprints would overlap it anywhere along the continuous path? Ignore all other items. A positive overlap blocks. Return a JSON array of five sorted lists of blocker IDs, empty list if clear. Exact match required.""",
        ims + arrows,
        edges,
    )


def shape():
    images = []
    views = []
    for i in [0, 66, 90, 123]:
        cam, o, ims = frame(0, i)
        views.append((cam, pose(o[4]["T_world_from_object"]), mask(o[4])))
        x, y, u, v = map(int, o[4]["boxes_amodal"]["1201-1"])
        images.append(ims[0][max(y - 32, 0) : v + 32, max(x - 32, 0) : u + 32])
    mesh = trimesh.load_scene("models/4.glb").to_geometry()
    sheet = np.full((5 * 222, 5 * 386, 3), 245, np.uint8)
    V = mesh.vertices.copy()
    V -= mesh.bounds.mean(0)
    # Longitudinally localized changes to bowl width and curvature.
    z = V[:, 2]
    side = np.sign(z[np.argmax(abs(V[:, 0]))])
    options = [
        (width, bend)
        for width in [0.72, 0.81, 0.91, 1, 1.15]
        for bend in [-0.012, 0, 0.009, 0.019, 0.028]
    ]
    np.random.default_rng(428).shuffle(options)
    scores = []
    for i, (width, bend) in enumerate(options):
        col, row = i % 5, i // 5
        left, top = col * 386, row * 222
        cv2.rectangle(sheet, (left, top), (left + 385, top + 221), (165, 165, 165), 1)
        v = V.copy()
        w = np.clip((side * z - 0.015) / 0.075, 0, 1)
        v[:, 0] *= 1 + (width - 1) * w
        v[:, 1] += bend * w * w
        # Privileged calibration check, never sent to the model.
        ious = []
        for cam, (R, T), actual in views:
            pixels = np.rint(
                project_world(cam, (v + mesh.bounds.mean(0)) @ R.T + T)
            ).astype("int32")
            pred = np.zeros(actual.shape, np.uint8)
            for tri in pixels[mesh.faces]:
                cv2.fillConvexPoly(pred, tri, 1)
            ious.append(float((pred & actual).sum() / (pred | actual).sum()))
        scores.append(float(np.mean(ious)))
        cv2.putText(sheet, str(i + 1), (left + 9, top + 32), 0, 1, (5, 5, 5), 2)
        for axis in [0, 1]:
            points = np.rint(
                v[:, [2, axis]] * 1100 + [left + 193, top + 88 + axis * 90]
            ).astype("int32")
            for tri in points[mesh.faces]:
                cv2.fillConvexPoly(sheet, tri, (25, 40, 55))
    save(
        "shape",
        """The same wooden spoon appears from several viewpoints. The last sheet shows 25 candidate shapes, each with a face-on and edge-on orthographic silhouette at the same scale. Distortions are localized to the bowl. Find the unmodified shape. Return JSON [id] with the one-based number printed in the cell. Exact match required.""",
        images + [sheet],
        [options.index((1, 0)) + 1],
    )

    Path("spatial/shape/ious.json").write_text(json.dumps(scores))


if __name__ == "__main__":
    visibility()
    constraints()
    shape()
