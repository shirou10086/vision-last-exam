"""Fit a single line from unsigned, thresholded changes in moment."""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares


def load(root):
    images = []
    for series in ("cal", "load"):
        for j in range(4):
            mosaic = cv2.imread(str(root / f"{series}{j}.png"))
            images.append(
                mosaic.reshape(20, 64, 20, 64, 3)
                .transpose(0, 2, 1, 3, 4)
                .reshape(400, 64, 64, 3)
            )
    wrench = np.loadtxt(root / "wrenches.csv", delimiter=",", skiprows=1)
    bits = np.array(json.loads((root / "switch.json").read_text()))
    return np.concatenate(images), wrench, bits


def predict(images, wrench):
    # Pool marker shifts and chromatic slopes on a fixed grid.
    x = np.stack(
        [
            cv2.resize(im, (16, 16), interpolation=cv2.INTER_AREA).ravel()
            for im in images
        ]
    ).astype(float)
    n = len(wrench)
    x -= x[:n].mean(0)
    gram = x[:n] @ x.T
    gram /= np.median(np.diag(gram[:, :n]))
    mean = wrench.mean(0)
    alpha = np.linalg.solve(gram[:, :n] + np.eye(n) * 0.1, wrench - mean)
    return gram[:, n:].T @ alpha + mean


def line(z):
    u = z[:3] / np.linalg.norm(z[:3])
    p = z[3:] - u * (z[3:] @ u)
    return u, p


def fit(delta, bits, starts=20):
    # u . (dM - p x dF) = dM . u + dF . (p x u).
    # With unknown polarity a feasible set consists of two opposite lobes.
    # A smooth threshold models the uncertainty of image-derived loads.
    def residual(z):
        u, p = line(z)
        moment = delta @ np.r_[np.cross(p, u), u]
        margin = (2 * bits - 1) * (np.abs(moment) - 15)
        return np.sqrt(np.logaddexp(0, -margin / 3))

    rng = np.random.default_rng(73)
    fits = []
    for _ in range(starts):
        z = np.r_[rng.normal(size=3), rng.uniform(-10, 10, 3)]
        result = least_squares(residual, z, x_scale="jac", max_nfev=100)
        fits.append((float(result.fun @ result.fun), *line(result.x)))
    return sorted(fits, key=lambda v: v[0])


if __name__ == "__main__":
    root = Path(sys.argv[1])
    images, wrench, bits = load(root)
    predicted = predict(images, wrench)
    loss, u, p = fit(predicted[::2] - predicted[1::2], bits)[0]
    answer = {"direction": u.tolist(), "point_mm": p.tolist()}
    print(loss, answer)
    (root / "answer.json").write_text(json.dumps(answer) + "\n")
