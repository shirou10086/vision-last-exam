import unittest
from unittest.mock import patch

import numpy as np
import shapely as sh
from pause import bent, paused, scenarios

from score import grade


class PauseTests(unittest.TestCase):
    def test_resume(self):
        np.testing.assert_array_equal(
            paused(np.array([9, 10, 11, 40, 41, 100]), 10), [9, 10, 10, 10, 11, 70]
        )

    def test_waypoint(self):
        h = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
        path = bent(
            [h], np.array([[0, 0]]), np.array([[1, 0]]), np.array([[1, 1]]), [180]
        )[0]
        np.testing.assert_allclose(
            sh.get_coordinates(sh.centroid(path[[0, 25, 50, 75, 100]])),
            [[0, 0], [0.5, 0], [1, 0], [1, 0.5], [1, 1]],
            atol=1e-12,
        )

    def test_minimax_by_action(self):
        # The best nominal action has a lower mean but a worse maximum.
        with (
            patch("pause.bent"),
            patch(
                "pause.options",
                side_effect=[
                    [[(0, 1), (6, 2)]],
                    [[(6, 2), (9, 1)]],
                    [[(0, 1), (6, 2)]],
                ],
            ),
        ):
            result, _ = scenarios(None, None, None, None, np.array([90]), True)
            self.assertEqual(result, [[(6, 2), (9, 1)]])

    def test_decision(self):
        self.assertEqual(grade("viewriskpause0", [1, 4], "[true,4]"), [False, True])
        self.assertEqual(grade("risktiming6", [[2, 30]], "[[2,10]]"), [False])
        self.assertEqual(grade("viewriskrelay6", [[1, 2]], "[[2,1]]"), [False])
