"""Score two-stage relative-pose fitting and leave-one-sequence-out estimates."""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from calibrate import (
    INITIAL,
    central,
    collect,
    features,
    initialize,
    lens,
    recover_order,
    solve,
)


def two_stage(pairs):
    phase, rv = initialize(pairs)
    Q = Rotation.from_rotvec(rv).as_matrix()
    rows = []
    for _, A, b, x, y in pairs:
        a, c = [z[:, :2] / z[:, 2:] for z in (x, y)]
        E, mask = cv2.findEssentialMat(a, c, np.eye(3), cv2.USAC_MAGSAC, 0.999, 0.003)
        if E is None or E.shape != (3, 3):
            continue
        n, _, direction, _ = cv2.recoverPose(E, a, c, np.eye(3), mask=mask)
        if n >= 10:
            h = Q @ direction
            rows.append(
                np.sqrt(n)
                * (np.eye(3) - h @ h.T)
                @ np.c_[A[phase] - np.eye(3), b[phase]]
            )
    M = np.vstack(rows)
    center = np.linalg.lstsq(M[:, :3], -M[:, 3], rcond=None)[0]
    return phase, np.r_[rv, center]


if __name__ == "__main__":
    root = Path(sys.argv[1])
    cv2.setNumThreads(2)
    meta = json.loads((root / "motion.json").read_text())
    frames = features(root)
    order = recover_order(frames, meta)
    pairs = list(collect(frames, meta, order))
    gt = json.loads((Path(__file__).resolve().parents[1] / "tests/gt.json").read_text())
    base = Rotation.from_quat(np.roll(gt["quaternion_wxyz"], -1))

    def show(name, estimate):
        phase, z = estimate
        err = (base.inv() * Rotation.from_rotvec(z[:3])).magnitude()
        print(
            "SUMMARY",
            name,
            phase,
            z[3:6] * 1000,
            np.linalg.norm(z[3:6] * 1000 - gt["center_mm"]),
            np.degrees(err),
            "lens",
            np.abs(lens(z[6:] if len(z) > 6 else INITIAL) - gt["lens_px"]),
        )

    show("two-stage", two_stage(list(central(pairs))))
    for k in range(4):
        show(f"omit-{k}", solve([p for p in pairs if p[0] != k]))
