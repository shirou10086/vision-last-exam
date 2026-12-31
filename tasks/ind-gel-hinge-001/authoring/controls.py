"""Optical and mechanical ablations. Use the reference line only for scoring."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "solution"))
from invert import fit, load, predict


def compare(name, delta, bits, truth):
    fits = fit(delta, bits)
    loss, u, p = fits[0]
    q = truth["direction"]
    angle = np.degrees(np.arccos(np.clip(abs(u @ q), 0, 1)))
    distance = np.linalg.norm(p - truth["point_mm"])
    scores = delta @ np.r_[np.cross(p, u), u]
    hits = np.sum((np.abs(scores) > 15) == bits)
    print(
        name,
        "switches",
        hits,
        len(bits),
        "deg",
        round(angle, 3),
        "mm",
        round(distance, 3),
        "loss",
        round(loss, 3),
    )
    if name == "all":
        print("fit count within 0.01 of minimum", sum(v[0] < loss + 0.01 for v in fits))
        print(
            "design singular values",
            np.linalg.svd(delta / delta.std(0), compute_uv=False),
        )
    return u, p


def main(root):
    truth = json.loads((TASK / "tests/gt.json").read_text())
    images, wrench, bits = load(root)
    n = len(wrench)
    # Fixed-grid nearest-neighbour imputation followed by the same mechanics.
    flat = images[:, ::3, ::3].reshape(2 * n, -1).astype(float)
    order = np.argsort(cdist(flat[n:], flat[:n], metric="sqeuclidean"), axis=1)
    for k in [1, 5, 20]:
        knn = wrench[order[:, :k]].mean(axis=1)
        compare(f"knn-{k}", knn[::2] - knn[1::2], bits, truth)
    from build import calibration_rows

    true = np.argsort(calibration_rows())
    for name, predicted, assignment in predict(images, wrench):
        if assignment is not None:
            print(name, "matches", np.sum(true == assignment), n)
        compare(name, predicted[::2] - predicted[1::2], bits, truth)

    delta = predicted[::2] - predicted[1::2]
    u, p = compare("all", delta, bits, truth)
    for k in range(4):
        keep = np.arange(len(bits)) // 200 != k
        compare(f"omit-sheet-{k}", delta[keep], bits[keep], truth)
    # A shuffle preserves the marginal distribution of the deformations.
    permuted = np.random.default_rng(11).permutation(predicted)
    compare("unpaired", permuted[::2] - permuted[1::2], bits, truth)
    # Nonvisual control using all six measured calibration columns in file order.
    compare("csv", wrench[::2] - wrench[1::2], bits, truth)
    # The differential flags don't indicate the polarity of the moment.
    signed = np.linalg.lstsq(delta, (2 * bits - 1) * 15, rcond=None)[0]
    axis = signed[3:] / np.linalg.norm(signed[3:])
    print(
        "signed linear",
        np.degrees(np.arccos(abs(axis @ truth["direction"]))),
        np.linalg.norm(np.cross(axis, signed[:3]) - truth["point_mm"]),
    )
    # Local information in the four line parameters. Estimate smooth-model
    # uncertainty conditional on the image-based wrench estimates.
    basis = np.linalg.svd(u[None, :])[2][1:].T

    def response(z):
        d = u + basis @ z[:2]
        d /= np.linalg.norm(d)
        r = p + basis @ z[2:]
        return np.abs(delta @ np.r_[np.cross(r, d), d])

    step = np.eye(4) * 1e-5
    jac = np.stack([(response(v) - response(-v)) / 2e-5 for v in step], axis=1)
    a = (response(np.zeros(4)) - 15) / 3
    w = 1 / (2 + np.exp(a) + np.exp(-a))
    info = jac.T @ (w[:, None] * jac) / 9
    print("information eigenvalues", np.linalg.eigvalsh(info))
    std = np.sqrt(np.diag(np.linalg.inv(info)))
    print("local component s.d. in degrees and mm", np.r_[np.degrees(std[:2]), std[2:]])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
