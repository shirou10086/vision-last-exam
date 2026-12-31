import unittest

import numpy as np
from challenge import contact, spin_events


class MotionTests(unittest.TestCase):
    def test_motion(self):
        a = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
        b = a + [2, 0]
        self.assertEqual(contact(a, b, np.array([2, 0])), 0.5)
        self.assertIsNone(contact(a, b, np.array([0, 1])))
        self.assertIsNone(contact(a, b, np.array([-2, 0])))
        self.assertEqual(
            spin_events(
                [a, b],
                [a.mean(0), b.mean(0)],
                np.array([[2, 0], [0, 0]]),
                [0, 0],
                [(0, 1)],
            ),
            [(0.51, 1, 2)],
        )

    def test_clockwise(self):
        a = np.array([[0.0, -0.1], [2.0, -0.1], [2.0, 0.1], [0.0, 0.1]])
        b = np.array([[-0.1, 1.5], [0.1, 1.5], [0.1, 1.7], [-0.1, 1.7]])

        def hits(angle):
            return spin_events(
                [a, b], np.zeros((2, 2)), np.zeros((2, 2)), [angle, 0], [(0, 1)]
            )

        self.assertTrue(hits(90))
        self.assertFalse(hits(-90))

    def test_small_overlap(self):
        t = np.linspace(0, 2 * np.pi, 50, endpoint=False)
        a = 0.03 * np.stack([np.cos(t), np.sin(t)], axis=1)
        b = a + [0.055, 0]
        self.assertEqual(
            spin_events(
                [a, b], [a.mean(0), b.mean(0)], np.zeros((2, 2)), [0, 0], [(0, 1)]
            ),
            [(0.01, 1, 2)],
        )

    def test_union_of_ticks(self):
        a = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
        self.assertEqual(
            spin_events(
                [a, a, a],
                np.zeros((3, 2)),
                np.zeros((3, 2)),
                [0] * 3,
                [(0, 1), (1, 2), (0, 2)],
                exposure=True,
            ),
            100,
        )

    def test_braking(self):
        a = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
        b = a + [2, 0]
        args = (
            [a, b],
            [a.mean(0), b.mean(0)],
            np.array([[2, 0], [0, 0]]),
            [0, 0],
            [(0, 1)],
        )
        self.assertEqual(spin_events(*args, exposure=True, stop=(0, 45)), 0)
        self.assertEqual(spin_events(*args, exposure=True, stop=(0, 65)), 50)
