"""Try to recover the guide period from missingness alone."""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from recover import TIME, frequency


def main(root):
    validity = []
    for p in sorted(root.glob("*.png")):
        stamps = np.asarray(Image.open(p)).reshape(44, 12, 100, 12)
        validity.append((stamps != 0).any(axis=(1, 3)).ravel()[: len(TIME)])
    counts = np.sum(validity, axis=0)
    for series in [counts, counts >= 5]:
        f, power = frequency(TIME, series.astype(float))
        print("period from missingness (days)", 1 / f[power.argmax()])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
