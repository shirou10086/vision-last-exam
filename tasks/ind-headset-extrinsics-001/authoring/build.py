"""Recreate the task from the four unmodified HOT3D train_quest3 clip tarballs."""

import io
import json
import sys
import tarfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "environment" / "assets"


def transform(p):
    t = np.eye(4)
    t[:3, :3] = Rotation.from_quat(np.roll(p["quaternion_wxyz"], -1)).as_matrix()
    t[:3, 3] = p["translation_xyz"]
    return t


def main(folder):
    OUT.mkdir(exist_ok=True, parents=True)
    sequences = {}
    photos = {}
    mount = None
    phase = int(np.random.default_rng(17).integers(10))
    order = np.random.default_rng(349091).permutation(32).tolist()
    for session, clip in enumerate([0, 1, 2, 6]):
        with tarfile.open(folder / f"clip-{clip:06d}.tar") as arc:
            poses = []
            for frame in range(150):
                cam = json.load(arc.extractfile(f"{frame:06d}.cameras.json"))["1201-1"]
                cal = cam["calibration"]
                if mount is None:
                    mount = transform(cal["T_device_from_camera"])
                    intrinsics = cal["projection_params"]
                assert np.allclose(
                    mount, transform(cal["T_device_from_camera"]), atol=1e-7
                )
                assert intrinsics == cal["projection_params"]
                body = transform(cam["T_world_from_camera"]) @ np.linalg.inv(mount)
                if frame == 0:
                    origin = np.linalg.inv(body)
                poses.append((origin @ body)[:3].round(7).tolist())
                if frame % 20 != phase:
                    continue
                j = frame // 20
                data = arc.extractfile(f"{frame:06d}.image_1201-1.jpg").read()
                image = Image.open(io.BytesIO(data))
                assert not image.getexif() and not image.info.get("comment")
                photos[order[session * 8 + j]] = data
            sequences[str(session)] = poses
    for i in range(32):
        (OUT / f"view{i:02}.jpg").write_bytes(photos[i])
    meta = {"poses": sequences}
    t = np.deg2rad([20, 40, 60, 70])
    radii = (
        intrinsics[0]
        * t
        * np.polynomial.polynomial.polyval(t * t, [1] + intrinsics[3:9])
    )
    truth = {
        "lens_px": intrinsics[1:3] + radii.tolist(),
        "phase": phase,
        "order": order,
        "center_mm": (mount[:3, 3] * 1000).tolist(),
        "quaternion_wxyz": np.roll(
            Rotation.from_matrix(mount[:3, :3]).as_quat(), 1
        ).tolist(),
    }
    (OUT / "motion.json").write_text(json.dumps(meta, indent=2) + "\n")
    (ROOT / "tests/gt.json").write_text(json.dumps(truth, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
