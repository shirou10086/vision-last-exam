"""Without images, even an unordered bag of test pairs cannot fix the axis."""

import json
import sys

import numpy as np
import pyarrow.parquet as pq
from build import TASK, N, choose


def main(file):
    bits = np.array(json.loads((TASK / "environment/assets/switch.json").read_text()))
    table = pq.read_table(file)
    _, _, ids = choose(table)
    w = np.array(table["observation.force_torque"].to_pylist())[ids[N:]]
    w[:, 3:] *= 1000
    d = w[::2] - w[1::2]
    for u in np.eye(3):
        # Sweep possible closest points p along one perpendicular direction.
        # Between two consecutive crossings the active count cannot change.
        v = np.roll(u, 1)
        a = d[:, 3:] @ u
        b = d[:, :3] @ np.cross(v, u)
        active = b != 0
        t = (np.array([-15, 15])[:, None] - a[active]) / b[active]
        t = np.unique(t)
        mid = (t[:-1] + t[1:]) / 2
        predicted = abs(a + mid[:, None] * b) > 15
        candidates = np.where(predicted.sum(1) == bits.sum())[0]
        if len(candidates):
            k = candidates[np.argmin(abs(mid[candidates]))]
            order = np.argsort(predicted[k])[np.argsort(np.argsort(bits))]
            assert np.array_equal(predicted[k, order], bits)
            print("axis", u, "foot (mm)", v * mid[k], "matched", len(bits))


if __name__ == "__main__":
    main(sys.argv[1])
