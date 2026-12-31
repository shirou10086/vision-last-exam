import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from compact import sheet


class SheetTests(unittest.TestCase):
    def test_motion_order(self):
        seen = []

        def image(path):
            idx = int(Path(path).stem)
            seen.append(idx)
            im = np.full((1079, 1280, 3), idx, dtype=np.uint8)
            im[500, 600] = [0, 0, 255]
            return im

        with (
            patch.object(
                Path,
                "read_text",
                return_value="First six images. IDs 1..5 are objects.",
            ),
            patch("compact.cv2.imread", side_effect=image),
        ):
            im, prompt = sheet("viewriskpause0")
        self.assertEqual(seen, [1, 2, 7, 8, 9, 10, 11])
        self.assertEqual(im.shape, (1596, 1662, 3))
        self.assertNotIn("First six", prompt)
        self.assertEqual(
            [
                int(im[r * 532 + 505, c * 554 + 20, 0])
                for r, c in [(1, 0), (1, 1), (1, 2), (2, 0), (2, 1)]
            ],
            seen[2:],
        )

    def test_probe_order(self):
        for axis in [0, 1]:
            data = np.concatenate(
                [np.full((20, 20, 3), i * 50, np.uint8) for i in [1, 2, 3]], axis=axis
            )
            with (
                patch.object(
                    Path, "read_text", return_value="Each sheet in sheet order"
                ),
                patch("compact.cv2.imread", return_value=data),
            ):
                im, prompt = sheet("probe0")
            self.assertEqual(
                [int(im[100, col, 0]) for col in (120, 470, 820)], [50, 100, 150]
            )
            self.assertIn("row order", prompt)
