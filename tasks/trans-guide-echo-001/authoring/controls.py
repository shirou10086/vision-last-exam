"""Compare registration based on drift alone, ablations and reference stability."""

import sys
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from recover import TIME, measure, register, solve


def run(root):
    raw, valid, R, coords = measure(root)

    def estimate(label, order, mask=slice(None), width=50):
        xy = np.einsum("tij,iaj->tia", raw, R[order])
        answer = solve(xy[:, mask], coords[order][mask], valid[:, mask], width)
        print(label, order.tolist(), answer)

    # The baseline uses only the drift of each 2D centre of light for
    # assignment. Give it the same physical decoder after registration.
    drift = np.array(
        [
            np.polyfit(TIME[m] / 90, xy[m], 1)[0]
            for m, xy in zip(valid.T, raw.transpose(1, 0, 2))
        ]
    )
    diff = np.einsum("ij,kaj->ika", drift, R) - 0.25 * coords
    greedy = linear_sum_assignment(np.linalg.norm(diff, axis=-1))[1]
    estimate("drift", greedy)
    estimate("file index", np.arange(len(R)))
    order = register(raw, valid, R, coords)
    for w, scale in [(5, 0.2), (20, 0.3)]:
        print(
            "changed registration",
            w,
            scale,
            register(raw, valid, R, coords, w, scale).tolist(),
        )
    for parity in [0, 1]:
        estimate("six fields", order, (order % 2) == parity)
    for width in [40, 60]:
        estimate(f"width {width}", order, width=width)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
