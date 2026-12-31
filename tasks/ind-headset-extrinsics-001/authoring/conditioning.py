"""Check local observability from image constraints without consulting ground truth."""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from calibrate import collect, features, lens, ray, recover_order, solve


def analyse(pairs, phase, z):
    rotations = np.stack([e[1][phase] for e in pairs])
    translations = np.stack([e[2][phase] for e in pairs])
    index = np.repeat(np.arange(len(pairs)), [len(e[3]) for e in pairs])
    left = np.concatenate([e[3] for e in pairs])
    right = np.concatenate([e[4] for e in pairs])

    def residual(v):
        q = Rotation.from_rotvec(v[:3]).as_matrix()
        c = v[3:6]
        t = (translations + rotations @ c - c) @ q
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        x = np.einsum("nij,nj->ni", (q.T @ rotations @ q)[index], ray(left, v[6:]))
        normal = np.cross(t[index], x)
        return np.einsum("ij,ij->i", normal, ray(right, v[6:])) / np.maximum(
            np.linalg.norm(normal, axis=1), 0.12
        )

    def outputs(v):
        relative = Rotation.from_rotvec(v[:3]) * Rotation.from_rotvec(z[:3]).inv()
        return np.r_[np.degrees(relative.as_rotvec()), 1000 * v[3:6], lens(v[6:])]

    # Centre differences in radians, metres, pixels and normalized lens units.
    step = np.r_[np.full(6, 1e-6), 1e-4, 1e-4, np.full(7, 1e-6)]

    def jacobian(fn):
        return np.stack(
            [(fn(z + d) - fn(z - d)) / (2 * h) for d, h in zip(np.diag(step), step)], 1
        )

    r = residual(z)
    w = 1 / np.sqrt(1 + (r / 0.001) ** 2)
    j = w[:, None] * jacobian(residual)
    scale = np.linalg.norm(j, axis=0)
    U, s, V = np.linalg.svd(j / scale, full_matrices=False)
    print("singular values of column-normalized weighted Jacobian", s)
    print("rank", np.linalg.matrix_rank(j / scale))
    # Sensitivity to independent random error in the normalized epipolar
    # residual. A shared view creates correlations not covered by this model.
    slope = (jacobian(outputs) / scale) @ V.T / s
    print(
        "propagated SD for one pixel of IID residual noise",
        np.linalg.norm(slope @ (U.T * w), axis=1) / 512,
    )


if __name__ == "__main__":
    cv2.setNumThreads(2)
    root = Path(sys.argv[1])
    meta = json.loads((root / "motion.json").read_text())
    frames = features(root)
    order = recover_order(frames, meta)
    pairs = list(collect(frames, meta, order))
    analyse(pairs, *solve(pairs))
