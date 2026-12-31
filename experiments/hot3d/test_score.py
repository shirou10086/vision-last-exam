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

    def test_motion(self):
        for raw in [
            "[[1,2,true]]",
            "[[1,2,61]]",
            "[[true,2,50]]",
            "[[2,1,50]]",
            "[[1]]",
        ]:
            self.assertEqual(grade("spin0", [[1, 2, 50]], raw), [False])
        self.assertEqual(grade("freeze6", [[2, 100]], "[[2,90]]"), [True])
        self.assertEqual(grade("peak0", [0], "[11]"), [False])

    def test_brake(self):
        self.assertEqual(grade("brake6", [[3, 5, 31]], "[[3,25,31]]"), [False])
        self.assertEqual(grade("brake6", [[3, 5, 31]], "[[3,5,21]]"), [True])
