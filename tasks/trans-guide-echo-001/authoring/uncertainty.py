"""Sensitivity of the reference roll to individual held-out channels."""

import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits
from ground import HOLDOUT, TASK, N, reference_roll
from images import TARGETS
from PIL import Image


def audit(public, held):
    def channel(folder, k):
        return fits.getval(folder / f"{k:09}.fits.gz", "CHANNEL")

    exposed = {channel(public, k) for k in TARGETS}
    hidden = [k for k in HOLDOUT if channel(held, k) not in exposed]
    assert len(hidden) == len({channel(held, k) for k in hidden}) == 11
    source = json.loads((TASK / "tests/gt.json").read_text())
    support = []
    for f in sorted((TASK / "environment/assets").glob("*.png")):
        stamps = np.asarray(Image.open(f)).reshape(44, 12, 100, 12)
        support.append(np.any(stamps != 0, axis=(1, 3)).ravel()[:N])
    ticks = np.flatnonzero(np.sum(support, 0) >= 5)
    estimates = []
    for omit in hidden:
        value = reference_roll(
            held,
            ticks,
            source["period_days"],
            source["peak_offsets_days"],
            [k for k in hidden if k != omit],
        )
        estimates.append(value)
        print("omit", omit, value)
    print(
        "range and jackknife SE",
        min(estimates),
        max(estimates),
        np.sqrt(len(hidden) - 1) * np.std(estimates),
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
