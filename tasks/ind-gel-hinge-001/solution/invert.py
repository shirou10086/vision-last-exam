"""Fit a single line from unsigned, thresholded changes in moment."""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares, linear_sum_assignment
from scipy.spatial.distance import cdist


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
    x /= np.sqrt(np.median((x[:n] ** 2).sum(axis=1)))
    mean = wrench.mean(0)
    scale = wrench.std(0)
    y = (wrench - mean) / scale

    # Means of complete packets are paired even without individual timestamps.
    def pool(v):
        return v[:n].reshape(-1, 16, v.shape[1]).mean(axis=1)

    u = pool(x)
    pred = x @ u.T @ np.linalg.solve(u @ u.T + np.eye(len(u)) * (0.1 / 16), pool(y))
    yield "packet means", pred[n:] * scale + mean, None

    # Alternate matching and fitting. Subtract the leverage of each image
    # before reassigning it, so it cannot confirm its own provisional target.
    gram = x @ x[:n].T
    smoother = np.linalg.solve(gram[:n] + np.eye(n) * 0.1, gram.T).T
    diag = np.diag(smoother[:n])[:, None]
    for step in range(3):
        rows = []
        for j in range(0, n, 16):
            d = cdist(pred[j : j + 16], y[j : j + 16], "sqeuclidean")
            rows.extend(j + linear_sum_assignment(d)[1])
        pred = smoother @ y[rows]
        pred[:n] = (pred[:n] - diag * y[rows]) / (1 - diag)
        yield f"assignment {step + 1}", pred[n:] * scale + mean, np.array(rows)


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
    for _, predicted, _ in predict(images, wrench):
        pass
    loss, u, p = fit(predicted[::2] - predicted[1::2], bits)[0]
    answer = {"direction": u.tolist(), "point_mm": p.tolist()}
    print(loss, answer)
    (root / "answer.json").write_text(json.dumps(answer) + "\n")
