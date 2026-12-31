"""Bound line ambiguity given the independent test wrenches. Audit only."""

import json
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from build import TASK, N, choose
from scipy.optimize import linprog


def bounds(A, g, c):
    values = []
    for sign in [1, -1]:
        result = linprog(sign * c, A, g, bounds=(None, None))
        if not result.success:
            raise ValueError(result.message)
        values.append(sign * result.fun)
    return values


def enclose(delta, positive):
    off = delta[~positive]
    on = delta[positive]
    # Fix the line sign with one active event. Every line has a representative
    # in this half-space. Relax strict threshold inequalities to closed ones.
    anchor = np.argmax(np.linalg.norm(on, axis=1))
    A = np.vstack([off, -off, -on[anchor]])
    g = np.r_[np.full(2 * len(off), 15.0), -15.0]
    on = np.delete(on, anchor, axis=0)
    while len(on):
        signs = []
        for row in on:
            low, high = bounds(A, g, row)
            # Require a margin larger than the LP feasibility tolerance.
            signs.append(1 if low > -15 + 1e-4 else -1 if high < 15 - 1e-4 else 0)
        signs = np.array(signs)
        forced = signs != 0
        if not forced.any():
            break
        print("additional forced signs", forced.sum())
        A = np.vstack([A, -signs[forced, None] * on[forced]])
        g = np.r_[g, np.full(forced.sum(), -15.0)]
        on = on[~forced]
    return np.array([bounds(A, g, c) for c in np.eye(6)]), anchor


def main(file):
    table = pq.read_table(file)
    _, _, indices = choose(table)
    loads = np.array(table["observation.force_torque"].to_pylist())[indices[N:]]
    loads[:, 3:] *= 1000
    delta = loads[::2] - loads[1::2]
    flags = np.array(
        json.loads((TASK / "environment/assets/switch.json").read_text()), bool
    )
    box, anchor = enclose(delta, flags)
    print("coordinate ranges", box)
    # Only compare with the generating geometry after constructing the box.
    truth = json.loads((TASK / "tests/gt.json").read_text())
    n = truth["direction"]
    p = truth["point_mm"]
    target = np.r_[np.cross(p, n), n]
    target *= np.sign(delta[flags][anchor] @ target)
    assert np.all((box[:, 0] <= target) & (target <= box[:, 1]))
    maximum = np.max(abs(box - target[:, None]), axis=1) + 1e-5
    du = np.linalg.norm(maximum[3:])
    # p = u x m with m = p x u, so dp <= dm + du * |m_ref|.
    print("angle upper bound (deg)", np.degrees(2 * np.arcsin(du / 2)))
    print(
        "closest-point upper bound (mm)",
        np.linalg.norm(maximum[:3]) + du * np.linalg.norm(target[:3]),
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
