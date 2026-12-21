"""指标计算：构造 TP/FP/FN 验证 precision / recall / F0.5 与 bootstrap CI。"""
import unittest
from unittest import mock

import common  # noqa: F401
import evaluate_corrector as ec


class PrfTest(unittest.TestCase):
    def test_basic_values(self):
        p, r, f = ec.prf(2, 1, 1)
        self.assertAlmostEqual(p, 2 / 3)
        self.assertAlmostEqual(r, 2 / 3)
        self.assertAlmostEqual(f, 2 / 3)

    def test_f05_weights_precision_more(self):
        # TP=4, FP=6, FN=1 → P=0.4, R=0.8；F0.5 = 1.25*0.4*0.8/(0.25*0.4+0.8) = 0.4/0.9
        p, r, f = ec.prf(4, 6, 1)
        self.assertAlmostEqual(p, 0.4)
        self.assertAlmostEqual(r, 0.8)
        self.assertAlmostEqual(f, 0.4 / 0.9)
        self.assertLess(f, p * r * 2 / (p + r) if p + r else 0.0)  # 比 F1 更看重 precision

    def test_undefined_precision(self):
        p, r, f = ec.prf(0, 0, 2)
        self.assertIsNone(p)
        self.assertEqual(r, 0.0)
        self.assertEqual(f, 0.0)


class EvaluateWithStubTest(unittest.TestCase):
    def test_confusion_and_metrics_with_known_predictions(self):
        items = [{"id": f"S{i:03d}", "utterance": f"u{i}"} for i in range(1, 7)]
        gold = [
            {"id": "S001", "should_correct": True, "error_type": "Wci"},
            {"id": "S002", "should_correct": True, "error_type": "ArtOrDet"},
            {"id": "S003", "should_correct": True, "error_type": "R"},
            {"id": "S004", "should_correct": False, "error_type": ""},
            {"id": "S005", "should_correct": False, "error_type": ""},
            {"id": "S006", "should_correct": False, "error_type": ""},
        ]
        # 预测：S001 TP（类别对）；S002 TP（类别错）；S003 FN；S004 FP；S005/S006 TN
        preds = {
            "S001": {"should_correct": True, "category": "Wci", "rule": "r", "match": "m"},
            "S002": {"should_correct": True, "category": "Prep", "rule": "r", "match": "m"},
            "S003": {"should_correct": False, "category": "", "rule": "", "match": ""},
            "S004": {"should_correct": True, "category": "Wform", "rule": "r", "match": "m"},
            "S005": {"should_correct": False, "category": "", "rule": "", "match": ""},
            "S006": {"should_correct": False, "category": "", "rule": "", "match": ""},
        }
        with mock.patch.object(ec.gate, "judge", side_effect=lambda u: preds["S00" + u[1:]]):
            rep = ec.evaluate(items, gold)
        cm = rep["confusion"]
        self.assertEqual((cm["tp"], cm["fp"], cm["fn"], cm["tn"]), (2, 1, 1, 2))
        m = rep["metrics"]
        self.assertAlmostEqual(m["precision"], 2 / 3, places=3)
        self.assertAlmostEqual(m["recall"], 2 / 3, places=3)
        self.assertAlmostEqual(m["f0_5"], 2 / 3, places=3)
        self.assertEqual(len(rep["false_positives"]), 1)
        self.assertEqual(rep["false_negatives"][0]["id"], "S003")
        self.assertEqual(rep["category_mismatches"][0]["id"], "S002")
        self.assertEqual(rep["by_type"]["R"]["detected"], 0)
        self.assertEqual(rep["by_type"]["Wci"]["type_correct"], 1)

    def test_bootstrap_ci_brackets_point_estimate(self):
        pairs = [(True, True)] * 20 + [(True, False)] * 10 + [(False, False)] * 20
        ci = ec.bootstrap_ci(pairs, boot=200)
        p, r, f = ec.prf(20, 0, 10)
        self.assertLessEqual(ci["precision"][0], p)
        self.assertGreaterEqual(ci["precision"][1], p)
        self.assertLessEqual(ci["recall"][0], r)
        self.assertGreaterEqual(ci["recall"][1], r)
        self.assertLessEqual(ci["f0_5"][0], f)
        self.assertGreaterEqual(ci["f0_5"][1], f)
        for k in ("precision", "recall", "f0_5"):
            self.assertGreaterEqual(ci[k][0], 0.0)
            self.assertLessEqual(ci[k][1], 1.0)


if __name__ == "__main__":
    unittest.main()
