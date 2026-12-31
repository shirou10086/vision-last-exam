"""One contact sheet per five HOT3D decisions."""

from pathlib import Path

import cv2
import numpy as np

GROUPS = [
    f"{task}{clip}"
    for task in [
        "viewriskpause",
        "viewriskrelay",
        "probe",
        "viewrisktiming",
        "viewretime",
    ]
    for clip in (0, 6)
]


def sheet(group):
    src = Path("spatial") / group

    def read(i):
        return cv2.imread(str(src / f"{i}.png"))

    prompt = (src / "prompt.txt").read_text()
    if group.startswith("probe"):
        rows = []
        for i in range(1, 6):
            im = read(i)
            parts = np.split(im, 3, axis=0 if im.shape[0] > im.shape[1] else 1)
            h, w = parts[0].shape[:2]
            scale = min(480 / w, 350 / h)
            strip = np.hstack(
                [
                    cv2.resize(
                        part, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA
                    )
                    for part in parts
                ]
            )
            row = np.full((360, 1510, 3), 242, np.uint8)
            row[4 : 4 + strip.shape[0], 55 : 55 + strip.shape[1]] = strip
            cv2.putText(row, str(i), (10, 180), 0, 1, (20, 20, 20), 2)
            rows.append(row)
        return np.vstack(rows), prompt.replace(
            "Each sheet", "Each numbered row"
        ).replace("sheet order", "row order")
    imgs = [read(i) for i in [1, 2, 7, 8, 9, 10, 11]]
    coords = np.vstack([np.argwhere(np.ptp(im[:1024], axis=2) > 80) for im in imgs[2:]])
    y, x = np.maximum(0, coords.min(0) - 80)
    v, u = np.minimum([1024, 1280], coords.max(0) + 81)
    board = np.full((3 * 532, 3 * 554, 3), 245, np.uint8)
    for idx, im in enumerate(imgs):
        pos = idx if idx < 2 else idx + 1
        a, b = pos % 3 * 554, pos // 3 * 532
        crop = im[y:v, x:u]
        scale = min(548 / crop.shape[1], 453 / crop.shape[0])
        crop = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        board[b + 33 : b + 33 + crop.shape[0], a : a + crop.shape[1]] = crop
        label = ["Left", "Right"][idx] if idx < 2 else f"Q{idx - 1}"
        cv2.putText(board, label, (a + 5, b + 25), 0, 0.83, (15, 15, 15), 2)
        if idx >= 2:
            board[b + 490 : b + 524, a : a + 548] = cv2.resize(
                im[-55:], (548, 34), interpolation=cv2.INTER_AREA
            )
    prompt = (
        "One image. Top row: cropped stereo reference. Q1-Q5 in reading order show alternative commands projected onto the same tabletop. "
        + prompt[prompt.index("IDs 1..5") :]
    )
    return board, prompt


if __name__ == "__main__":
    for group in GROUPS:
        im, prompt = sheet(group)
        path = Path("compact") / group
        path.mkdir(exist_ok=True, parents=True)
        if not cv2.imwrite(str(path / "1.png"), im):
            raise OSError(path)
        (path / "prompt.txt").write_text(prompt)
