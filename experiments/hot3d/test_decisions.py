import unittest

import numpy as np
import trimesh
from hidden import spans
from intervention import rank, trajectories

from score import grade


class DecisionTests(unittest.TestCase):
    def test_strict(self):
        self.assertEqual(grade("ego0", [1, 2], "[true,2]"), [False, True])
        for name in ["order0", "sequence6", "probe6"]:
            self.assertEqual(grade(name, [[1, 2]], "[[2,1]]"), [False])
            self.assertEqual(grade(name, [[1, 2]], "[[1,2]]"), [True])

    def test_ray(self):
        camera = {
            "T_world_from_camera": {
                "quaternion_wxyz": [1, 0, 0, 0],
                "translation_xyz": [0, 0, 0],
            },
            "calibration": {"projection_params": [500, 0, 0] + [0] * 12},
        }
        box = trimesh.creation.box().apply_translation([0, 0, 3])
        near, length = spans(box, camera, np.array([[0.0, 0.0], [50.0, 0.0]]))
        np.testing.assert_allclose(near, [2.5, 2.5 / np.cos(0.1)])
        np.testing.assert_allclose(length, [1, 1 / np.cos(0.1)])

    def test_stop_order(self):
        centers = np.array([[0, 0], [2, 0], [0, 5], [4, 5], [0, 10]])
        hulls = [p + np.array([[0, 0], [1, 0], [1, 1], [0, 1]]) for p in centers]
        paths = trajectories(
            hulls,
            centers,
            np.array([[4, 0], [0, 0], [4, 0], [0, 0], [0, 0]]),
            np.zeros(5),
        )
        single, double = rank(paths)
        self.assertEqual(single[0], (25, 1))
        self.assertEqual(double[0], (0, 1, 3))
        self.assertGreater(double[1][0], 0)
        self.assertEqual(len(double), 20)
