"""Independent references from guide module 05 and withheld motion polynomials."""

import datetime as dt
import json
import sys
import tarfile
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.timeseries import LombScargle
from images import TASK, N
from images import main as export
from PIL import Image
from scipy.ndimage import gaussian_filter1d

HOLDOUT = [
    9481531,
    10807995,
    11612112,
    11553574,
    10848246,
    9326053,
    7587147,
    5515794,
    4252245,
    4265612,
    5547747,
    7551993,
]


def reference_roll(folder, ticks, p, offsets, targets=HOLDOUT):
    # Do not use a polynomial fitted on any channel exposed in the task.
    public_channels = {1, 13, 5, 33, 9, 53, 30, 73, 49, 77, 69, 81}
    shifts = []
    design = []
    for kid in targets:
        with fits.open(folder / f"{kid:09}.fits.gz") as hdul:
            header = hdul[0].header
            assert header["KEPLERID"] == kid and header["QUARTER"] == 2
            if header["CHANNEL"] in public_channels:
                continue
            d = hdul[1].data[12:]
            assert np.array_equal(d["CADENCENO"], 2977 + np.arange(N))
            h = hdul[2].header
            rot = np.array([[-h["PC1_1"], -h["PC1_2"]], [h["PC2_1"], h["PC2_2"]]])
            a = np.c_[d["POS_CORR1"], d["POS_CORR2"]] @ rot.T
            valid = (
                np.isin(np.arange(N), ticks)
                & (d["QUALITY"] == 0)
                & np.isfinite(a).all(1)
            )
            g = lambda z: gaussian_filter1d(z, 50, axis=0)
            delta = a - g(np.where(valid[:, None], a, 0)) / np.maximum(
                1e-8, g(valid.astype(float))[:, None]
            )
            delta[~valid] = np.nan
            shifts.append(delta)
            x = (header["RA_OBJ"] - 290.6667) * 0.71 / 5
            y = (header["DEC_OBJ"] - 44.5) / 5
            design.extend([[1, 0, -y, x], [0, 1, x, y]])
            print("reference", kid, header["CHANNEL"])
    M = np.asarray(design)
    omega = []
    times = []
    for i, row in enumerate(np.stack(shifts, axis=1).reshape(N, -1)):
        m = np.isfinite(row)
        if m.sum() >= 10:
            omega.append(np.linalg.lstsq(M[m], row[m], rcond=None)[0][2])
            times.append(i * 0.0204336)
    times = np.array(times)
    window = (times // 30).astype(int)
    angle = 2 * np.pi * (times - 15 - 30 * window - np.array(offsets)[window]) / p
    basis = np.column_stack([np.cos(angle), np.sin(angle), np.ones(len(times))])
    return float(np.linalg.lstsq(basis, omega, rcond=None)[0][0] * 1e6)


def compute(archive, folder, field_map):
    # UTC midpoint of science cadence 2977 from TIME - TIMECORR, corrected
    # for TDB minus UTC (66.184 seconds). Reference epoch is JD 2454833.
    zero = dt.datetime(2009, 1, 1, 12) + dt.timedelta(days=169.76191250147878)
    bins = []
    with tarfile.open(archive) as arc:
        for line in arc.extractfile("kplr-flc-q02-05.txt"):
            if line.startswith(b"#"):
                continue
            row = line.split(b",")
            if not row[1].strip():
                continue
            t = dt.datetime.strptime(row[0].decode(), "%m/%d/%y %H:%M:%S.%f")
            bins.append(
                [(t - zero).total_seconds() / 86400]
                + [float(s.strip() or "nan") for s in row[1::3]]
            )
    data = np.asarray(bins)
    # Bin the 16-60 s telemetry, removing camera-wide photometric changes.
    i = np.floor((data[:, 0] + 2) * 48).astype(int)
    avg = []
    for z in data[:, 1:].T:
        sel = np.isfinite(z)
        count = np.bincount(i[sel], minlength=i.max() + 1)
        avg.append(
            np.bincount(i[sel], weights=z[sel], minlength=len(count))
            / np.where(count > 0, count, np.nan)
        )
    averages = np.stack(avg, 1)
    t = (np.arange(len(averages)) + 0.5) / 48 - 2
    arr = averages / np.nanmedian(averages, axis=0)
    # Exclude missing science cadences. No spatial intensities enter the reference.
    support = []
    for file in sorted((TASK / "environment/assets").glob("*.png")):
        stamps = np.asarray(Image.open(file)).reshape(44, 12, 100, 12)
        support.append(np.any(stamps != 0, axis=(1, 3)).ravel()[:N])
    ticks = np.flatnonzero(np.sum(support, 0) >= 5)
    m = np.isin(np.rint(t / 0.0204336), ticks) & np.isfinite(arr).all(1)
    t = t[m]
    z = arr[m, 5] - np.median(arr[m], axis=1)
    # Use a direct least-squares periodogram on telemetry with a separate
    # implementation from the image-only solver.
    grid = np.linspace(0.16, 0.625, 4651)
    power = LombScargle(t, z).power(grid)
    p = 1 / grid[power.argmax()]
    offsets = []
    for origin in [15, 45, 75]:
        j = np.abs(t - origin) < 15
        l = LombScargle(t[j] - origin, z[j])
        _, s, c = l.model_parameters(1 / p)
        offsets.append(float(np.angle(c + 1j * s) * p / (2 * np.pi)))
    return {
        "field_map": field_map,
        "period_days": float(p),
        "peak_offsets_days": offsets,
        "roll_micro_px": reference_roll(folder, ticks, p, offsets),
    }


if __name__ == "__main__":
    gt = compute(sys.argv[1], Path(sys.argv[2]), export(Path(sys.argv[3])))
    print(gt)
    (TASK / "tests/gt.json").write_text(json.dumps(gt, indent=2) + "\n")
