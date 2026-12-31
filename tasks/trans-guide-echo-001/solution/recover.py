"""Extract coherent pointing perturbations from rotating detector coordinates."""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import linear_sum_assignment
from scipy.signal import lombscargle

N = 4342
TIME = np.arange(N) * 0.0204336


def register(local, valid, rotations, coords, width=10, expansion=0.25):
    """Recover the one-to-one plate alignment using two time scales."""

    def smooth(a):
        return gaussian_filter1d(a, width, axis=0)

    slow = smooth(local * valid[:, :, None]) / np.maximum(
        smooth(valid.astype(float))[:, :, None], 1e-8
    )
    residual = np.where(valid[:, :, None], local - slow, 0)
    residual /= np.linalg.norm(residual, axis=(0, 2), keepdims=True)
    n = len(coords)
    # rows index stamps, columns index possible sky calibration records
    aligned = np.einsum("tij,kaj->ikta", residual, rotations).reshape(n * n, -1)
    agreement = (aligned @ aligned.T).reshape(n, n, n, n)
    drift = np.array(
        [
            np.polyfit(TIME[m] / 90, xy[m], 1)[0]
            for m, xy in zip(valid.T, local.transpose(1, 0, 2))
        ]
    )
    projected = np.einsum("ij,kaj->ika", drift, rotations)
    cost = np.linalg.norm(projected - expansion * coords, axis=-1)
    return match(cost, np.maximum(0, 1 - agreement) / n)


def match(unary, pair):
    # Find the two least-cost assignments. At each node, charge the exact
    # pair costs to assigned fields and omit nonnegative costs between unassigned fields.
    n = len(unary)
    best = []

    def search(path, available, cost, base):
        i = len(path)
        if i == n:
            best.append((base, path))
            best.sort()
            del best[2:]
            return
        sub = cost[i:, available]
        if len(best) == 2:
            a, b = linear_sum_assignment(sub)
            if base + sub[a, b].sum() >= best[1][0]:
                return
        for k in available[np.argsort(sub[0])]:
            following = available[available != k]
            updated = cost.copy()
            updated[i + 1 :] += pair[i, k, i + 1 :]
            search(path + [int(k)], following, updated, base + cost[i, k])

    search([], np.arange(n), unary, 0.0)
    print("Best and runner-up alignment costs and records:", best)
    return np.array(best[0][1])


def measure(root):
    fields = json.loads((root / "geometry.json").read_text())
    coords = np.array([g["position"] for g in fields["fields"]])
    rotations = np.array([g["axes"] for g in fields["fields"]])
    raw = []
    mask = []
    for name, g in fields["scales"].items():
        dn = (
            np.asarray(Image.open(root / name))
            .reshape(44, 12, 100, 12)
            .transpose(0, 2, 1, 3)
            .reshape(4400, 12, 12)[:N]
            .astype(float)
        )
        image = np.where(dn > 0, (dn - 1) * g["step"] + g["offset"], 0)
        flux = image.sum(axis=(1, 2))
        xy = np.einsum("kij,tij->tk", np.indices((12, 12))[::-1], image) / np.maximum(
            1, flux[:, None]
        )
        raw.append(xy)
        mask.append(flux > 0)
    return np.stack(raw, 1), np.array(mask).T, rotations, coords


def calibrate(raw, valid, rotations, coords, **params):
    order = register(raw, valid, rotations, coords, **params)
    return np.einsum("tij,iaj->tia", raw, rotations[order]), coords[order], valid, order


def field_model(xy, coords, valid, width=50):
    design = np.array([[[1, 0, -y, x], [0, 1, x, y]] for x, y in coords]).reshape(-1, 4)

    def blur(a):
        return gaussian_filter1d(a, width, axis=0)

    slow = blur(xy * valid[:, :, None]) / np.maximum(
        1e-7, blur(valid.astype(float))[:, :, None]
    )
    shifts = (xy - slow) * 1000
    estimates = np.full((len(xy), 4), np.nan)
    for i, row in enumerate(valid):
        if row.sum() >= 5:
            M = design[np.repeat(row, 2)]
            estimates[i] = np.linalg.lstsq(M, shifts[i, row].ravel(), rcond=None)[0]
    return estimates


def frequency(t, z):
    f = np.linspace(0.16, 0.625, 4651)
    power = lombscargle(t, z, 2 * np.pi * f, normalize=True, floating_mean=True)
    return f, power


def phase(t, z, p):
    result = []
    for center in [15, 45, 75]:
        idx = np.abs(t - center) < 15
        angle = 2 * np.pi * (t[idx] - center) / p
        B = np.column_stack([np.cos(angle), np.sin(angle), np.ones_like(angle)])
        c, s, _ = np.linalg.lstsq(B, z[idx], rcond=None)[0]
        result.append(float(np.arctan2(s, c) * p / (2 * np.pi)))
    return result


def solve(xy, coords, valid, width=50):
    s = field_model(xy, coords, valid, width)
    m = np.isfinite(s).all(1)
    t = TIME[m]
    east = -s[m, 0]
    roll = s[m, 2]
    f, a = frequency(t, east)
    _, b = frequency(t, roll)
    # Both channels must respond at a common frequency. Estimate the phases
    # from the higher-amplitude translation channel.
    score = np.sqrt(a * b)
    p = 1 / f[np.argmax(score)]
    runner = np.max(score[abs(f - 1 / p) > 1 / np.ptp(t)])
    print(
        "peak and strongest alternative more than a Rayleigh bin away:",
        score.max(),
        runner,
    )
    offsets = phase(t, east, p)
    group = (t // 30).astype(int)
    theta = 2 * np.pi * (t - (15 + 30 * group + np.array(offsets)[group])) / p
    design = np.c_[np.cos(theta), np.sin(theta), np.ones_like(t)]
    amp = np.linalg.lstsq(design, roll, rcond=None)[0][0] * 1000
    return {
        "period_days": float(p),
        "peak_offsets_days": offsets,
        "roll_micro_px": float(amp),
    }


if __name__ == "__main__":
    root = Path(sys.argv[1])
    xy, coords, valid, order = calibrate(*measure(root))
    answer = dict(field_map=order.tolist(), **solve(xy, coords, valid))
    print(answer)
    (root / "answer.json").write_text(json.dumps(answer) + "\n")
