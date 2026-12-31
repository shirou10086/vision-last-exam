import unittest

from score import grade


class ScoreTests(unittest.TestCase):
    def test_visibility(self):
        self.assertEqual(grade("visibility", [20, 50], "[10,60.01]"), [True, False])
        for raw in ["[true]", "[NaN]", "[1,2]", "oops", "[-1]"]:
            self.assertEqual(grade("visibility", [1], raw), [False])

    def test_constraints(self):
        self.assertEqual(
            grade("constraints", [[1], [], [1, 2]], "[[true],[],[2,1]]"),
            [False, True, False],
        )

    def test_shape(self):
        self.assertEqual(grade("shape", [1], "[1]"), [True])
        self.assertEqual(grade("shape", [1], "[1.0]"), [False])
