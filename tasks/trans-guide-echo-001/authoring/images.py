"""Export only mission science pixels, common sampling geometry and timing."""

import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits
from PIL import Image

TASK = Path(__file__).resolve().parents[1]
TARGETS = [
    3951538,
    4732337,
    4844801,
    6423869,
    6461675,
    8411859,
    8450600,
    10124307,
    10156332,
    11341314,
    11355681,
    11710462,
]
N = 4342


def clean_window():
    # Keep away from the observing boundaries, safe modes, downlinks and attitude tweaks.
    return (
        np.min(
            np.abs(np.arange(N)[:, None] - [0, 575, 683, 1495, 2962, 3016, 3740, 4342]),
            axis=1,
        )
        >= 100
    )


def main(root):
    scales = {}
    fields = []
    order = np.random.default_rng(90847).permutation(len(TARGETS))
    out = TASK / "environment/assets"
    for j, k in enumerate(order):
        kid = TARGETS[k]
        file = root / f"{kid:09}.fits.gz"
        with fits.open(file) as hdul:
            header = hdul[0].header
            assert header["KEPLERID"] == kid and header["QUARTER"] == 2
            h = hdul[2].header
            d = hdul[1].data[12:]
            assert np.array_equal(d["CADENCENO"], 2977 + np.arange(N))
            pixels = d["FLUX"].astype(float)
            valid = (
                (d["QUALITY"] == 0)
                & clean_window()
                & (np.nansum(pixels, axis=(1, 2)) > 0)
            )
            offset = int(np.floor(np.nanmin(pixels[valid])))
            step = (np.nanmax(pixels[valid]) - offset) / 65534
            # DN 0 is reserved for missing samples. Use a single affine scale for each field.
            p = np.where(
                np.isfinite(pixels) & valid[:, None, None],
                np.rint((pixels - offset) / step) + 1,
                0,
            )
            stamp = np.zeros((4400, 12, 12), dtype=np.uint16)
            stamp[:N, : p.shape[1], : p.shape[2]] = p
            sheet = (
                stamp.reshape(44, 100, 12, 12).transpose(0, 2, 1, 3).reshape(528, 1200)
            )
            name = f"field{j:02}.png"
            Image.fromarray(sheet).save(out / name)
            R = [[-h["PC1_1"], -h["PC1_2"]], [h["PC2_1"], h["PC2_2"]]]
            position = [
                (header["RA_OBJ"] - 290.6667) * 0.71 / 5,
                (header["DEC_OBJ"] - 44.5) / 5,
            ]
            scales[name] = {"offset": offset, "step": step}
            fields.append(
                {
                    "position": np.round(position, 6).tolist(),
                    "axes": np.round(R, 7).tolist(),
                }
            )
            print(
                kid,
                p.shape,
                valid.sum(),
                np.nanmin(pixels[valid]),
                np.nanmax(pixels[valid]),
            )
    # Preserve the original FITS associations outside the task inputs.
    records = sorted(fields, key=lambda x: x["position"][1])
    original = [records.index(field) for field in fields]
    (out / "geometry.json").write_text(
        json.dumps({"scales": scales, "fields": records}, indent=2) + "\n"
    )
    return original


if __name__ == "__main__":
    main(Path(sys.argv[1]))
