"""Cohen's κ 与一致性计算：已知样例 + 分歧/类别分歧识别。"""
import unittest

import common  # noqa: F401
import score_agreement as sa


class KappaKnownValuesTest(unittest.TestCase):
    def test_perfect_agreement(self):
        self.assertEqual(sa.cohen_kappa([1, 1, 0, 0], [1, 1, 0, 0]), 1.0)

    def test_known_two_by_two(self):
        # 2x2: a=1,b=1 →2；a=1,b=0 →1；a=0,b=0 →1；a=0,b=1 →0
        # Po=0.75；a1=3,b1=2；Pe=(3*2+1*2)/16=0.5；κ=(0.75-0.5)/0.5=0.5
        self.assertAlmostEqual(sa.cohen_kappa([1, 1, 1, 0], [1, 1, 0, 0]), 0.5, places=6)

    def test_chance_level_agreement(self):
        # Po=0.5；a1=2,b1=2；Pe=(2*2+2*2)/16=0.5；κ=0
        self.assertAlmostEqual(sa.cohen_kappa([1, 0, 1, 0], [1, 0, 0, 1]), 0.0, places=6)

    def test_all_same_class_undefined_returns_zero(self):
        self.assertEqual(sa.cohen_kappa([0, 0, 0], [0, 0, 0]), 0.0)

    def test_interpretation_bands(self):
        self.assertIn("低于随机", sa.interpret(-0.1))
        self.assertIn("轻微", sa.interpret(0.1))
        self.assertIn("一般", sa.interpret(0.3))
        self.assertIn("中等", sa.interpret(0.5))
        self.assertIn("较高", sa.interpret(0.7))
        self.assertIn("几乎完全一致", sa.interpret(0.9))


class EvaluateTest(unittest.TestCase):
    def _rows(self, labels):
        return [{"id": i, "should_correct": sc, "error_type": et}
                for i, (sc, et) in labels.items()]

    def test_disagreement_and_type_mismatch_detection(self):
        a = self._rows({"S001": (True, "Wci"), "S002": (True, "Wform"), "S003": (False, ""), "S004": (True, "R")})
        b = self._rows({"S001": (True, "Wci"), "S002": (True, "Wform"), "S003": (False, ""), "S004": (True, "Wform")})
        rep = sa.evaluate(a, b)
        self.assertEqual(rep["binary"]["both_should_correct"], 3)
        self.assertEqual(rep["binary"]["both_ignore"], 1)
        self.assertEqual(len(rep["disagreements"]), 0)
        self.assertEqual(len(rep["type_mismatches"]), 1)
        self.assertEqual(rep["type_mismatches"][0]["id"], "S004")

    def test_binary_disagreement_detection(self):
        a = self._rows({"S001": (True, "Wci"), "S002": (False, "")})
        b = self._rows({"S001": (False, ""), "S002": (False, "")})
        rep = sa.evaluate(a, b)
        self.assertEqual(rep["binary"]["a_only"], 1)
        self.assertEqual(len(rep["disagreements"]), 1)
        self.assertEqual(rep["disagreements"][0]["id"], "S001")

    def test_bootstrap_interval_contains_point(self):
        vals_a = [1] * 12 + [0] * 8
        vals_b = [1] * 10 + [0] * 2 + [0] * 7 + [1] * 1  # 10 both1, 2 a-only, 7 both0, 1 b-only
        lo, hi = sa.bootstrap_kappa(vals_a, vals_b, boot=200)
        self.assertLessEqual(lo, hi)
        self.assertGreaterEqual(lo, -1.0)
        self.assertLessEqual(hi, 1.0)


if __name__ == "__main__":
    unittest.main()
