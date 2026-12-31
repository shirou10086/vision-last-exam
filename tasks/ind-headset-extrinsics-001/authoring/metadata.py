"""Check whether motion blur could reveal the order from JPEG sizes alone."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation


def attack(root):
    ids = np.argsort([(root / f"view{i:02}.jpg").stat().st_size for i in range(32)])
    data = json.loads((root / "motion.json").read_text())
    target = json.loads(
        (Path(__file__).resolve().parents[1] / "tests/gt.json").read_text()
    )
    speed = []
    for pose in data["poses"].values():
        a = np.array(pose)
        r = Rotation.from_matrix(a[:, :, :3])
        speed.append(
            np.c_[
                (r[1:] * r[:-1].inv()).magnitude(),
                np.linalg.norm(np.diff(a[:, :, 3], axis=0), axis=1),
            ]
        )
    speed = np.stack(speed)
    # Test all phases, including the true one, to favour this shortcut.
    for j, mode in enumerate(["angular", "translation"]):
        counts = []
        for phase in range(10):
            tick = phase + 20 * np.arange(8)
            avg = (
                speed[:, np.minimum(tick, 148), j]
                + speed[:, np.maximum(tick - 1, 0), j]
            )
            order = np.empty(32, dtype=int)
            order[np.argsort(-avg.ravel())] = ids
            counts.append(int(np.sum(order == target["order"])))
        print(mode, counts, "correct slots of 32 by phase")


if __name__ == "__main__":
    attack(Path(sys.argv[1]))
