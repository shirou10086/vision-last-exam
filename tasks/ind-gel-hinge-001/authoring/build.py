"""Rebuild from the unmodified TaF AV1 and Parquet files."""

import json
import sys
from pathlib import Path

import av
import cv2
import numpy as np
import pyarrow.parquet as pq

TASK = Path(__file__).resolve().parents[1]
ASSETS = TASK / "environment/assets"
N = 1600


def choose(table):
    rng = np.random.default_rng(53098)
    n = rng.normal(size=3)
    n /= np.linalg.norm(n)
    r = rng.uniform(-20, 20, 3)
    r -= r @ n * n
    episode = table["episode_index"].to_numpy()
    train = episode % 2 == 0
    ids = np.concatenate(
        [
            rng.choice(np.flatnonzero(mask), size=N, replace=False)
            for mask in (train, ~train)
        ]
    )
    return n, r, ids


def calibration_rows():
    # For each packet, CSV rows index the original image tiles in random order.
    return (
        np.random.default_rng(614127)
        .permuted(np.arange(N).reshape(-1, 16), axis=1)
        .ravel()
    )


def export(video, table):
    ASSETS.mkdir(parents=True, exist_ok=True)
    n, r, ids = choose(table)
    assert np.array_equal(table["index"].to_numpy(), np.arange(len(table)))
    by_tick = {i: j for j, i in enumerate(ids)}
    frames = np.empty((2 * N, 64, 64, 3), np.uint8)
    with av.open(video) as clip:
        for i, frame in enumerate(clip.decode(video=0)):
            assert abs(frame.time * 30 - i) < 0.01
            if i in by_tick:
                frames[by_tick[i]] = cv2.resize(
                    frame.to_ndarray(format="bgr24"),
                    (64, 64),
                    interpolation=cv2.INTER_AREA,
                )
    assert i + 1 == len(table)
    for group, block in zip(["cal", "load"], np.split(frames, 2)):
        for j, sheet in enumerate(np.split(block, 4)):
            mosaic = (
                sheet.reshape(20, 20, 64, 64, 3)
                .transpose(0, 2, 1, 3, 4)
                .reshape(1280, 1280, 3)
            )
            assert cv2.imwrite(str(ASSETS / f"{group}{j}.png"), mosaic)
    wrench = np.array(table["observation.force_torque"].to_pylist())[ids]
    wrench[:, 3:] *= 1000
    np.savetxt(
        ASSETS / "wrenches.csv",
        wrench[calibration_rows()],
        delimiter=",",
        header="Fx,Fy,Fz,Mx,My,Mz",
        comments="",
        fmt="%.7f",
    )
    delta = wrench[N::2] - wrench[N + 1 :: 2]
    # Compute about r directly. The solver instead fits Pluecker coordinates.
    moment = (delta[:, 3:] - np.cross(r, delta[:, :3])) @ n
    flags = (np.abs(moment) > 15).astype(int)
    (ASSETS / "switch.json").write_text(json.dumps(flags.tolist()) + "\n")
    truth = {"direction": n.tolist(), "point_mm": r.tolist()}
    (TASK / "tests/gt.json").write_text(json.dumps(truth, indent=2) + "\n")
    print(
        "Frames, switches, nearest threshold gap (N mm)",
        len(frames),
        int(flags.sum()),
        np.min(abs(abs(moment) - 15)),
    )


if __name__ == "__main__":
    export(sys.argv[1], pq.read_table(sys.argv[2]))
