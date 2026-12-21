"""纠错评测：100 条金标集的格式、分布、决策层行为，以及报告与规则一致。"""
import json
import unittest

import common  # noqa: F401  # 把 scripts/ 加入 import 路径
import correction_gate as cg
import eval_correction as ec


class GoldSetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = json.loads(ec.GOLD.read_text(encoding="utf-8"))

    def test_count_and_unique_ids(self):
        self.assertEqual(len(self.items), 100)
        ids = [x["id"] for x in self.items]
        self.assertEqual(len(set(ids)), 100)

    def test_schema(self):
        for x in self.items:
            self.assertIn(x["gold_decision"], ("correct", "ignore"), x["id"])
            self.assertIn(x["context"], ("casual", "formal"), x["id"])
            self.assertTrue(x["utterance"].strip(), x["id"])
            if x["gold_decision"] == "correct":
                self.assertIn(x["gold_category"], cg.CATEGORIES, x["id"])
                self.assertTrue(x["gold_corrected"].strip(), x["id"])
                self.assertNotEqual(x["gold_corrected"], x["utterance"], x["id"])
            else:
                self.assertEqual(x["gold_category"], "", x["id"])

    def test_distribution(self):
        correct = [x for x in self.items if x["gold_decision"] == "correct"]
        ignore = [x for x in self.items if x["gold_decision"] == "ignore"]
        self.assertEqual(len(correct), 60)
        self.assertEqual(len(ignore), 40)
        cats = {c: sum(1 for x in correct if x["gold_category"] == c) for c in cg.CATEGORIES}
        self.assertTrue(all(v >= 4 for v in cats.values()), cats)

    def test_formal_items_are_registered(self):
        formal = [x for x in self.items if x["context"] == "formal"]
        self.assertGreaterEqual(len(formal), 4)
        self.assertTrue(all(x["gold_category"] == "register" for x in formal))


class GateBehaviourTest(unittest.TestCase):
    def test_detects_clear_errors(self):
        for text, cat in [
            ("He go to school by bike every day.", "verb_agreement"),
            ("I very like this song.", "word_order"),
            ("I did a mistake in the exam.", "collocation"),
            ("It depends of the weather.", "preposition"),
            ("I saw three childs playing in the park.", "noun"),
            ("I eat a apple every morning.", "determiner"),
            ("Yesterday I go to the park with my friend.", "tense"),
            ("Please open the light.", "transfer"),
        ]:
            r = cg.judge(text)
            self.assertTrue(r["should_correct"], text)
            self.assertEqual(r["category"], cat, text)

    def test_register_only_in_formal(self):
        text = "I wanna apply for the position."
        self.assertTrue(cg.judge(text, "formal")["should_correct"])
        self.assertFalse(cg.judge(text, "casual")["should_correct"])

    def test_auxiliary_question_not_false_positive(self):
        for text in ("Does it have a garden?", "Did he go to the party?", "Does she like coffee?"):
            self.assertFalse(cg.judge(text)["should_correct"], text)

    def test_acceptable_speech_ignored(self):
        for text in ("Gonna grab a coffee, wanna come?", "He—he went there yesterday.",
                     "There are less people here than yesterday.", "Me too."):
            self.assertFalse(cg.judge(text, "casual")["should_correct"], text)

    def test_rule_categories_valid(self):
        cats = {c for _, c in cg.rules()}
        self.assertTrue(cats <= set(cg.CATEGORIES))
        self.assertEqual(len(cg.rules()), len(set(r for r, _ in cg.rules())))


class ReportFreshnessTest(unittest.TestCase):
    def test_report_matches_current_rules_and_gold(self):
        items = json.loads(ec.GOLD.read_text(encoding="utf-8"))
        rep = ec.evaluate(items)
        js, md = ec.render(rep)
        self.assertTrue(ec.REPORT_JSON.is_file(), "缺 eval/correction_report.json，跑 scripts/eval_correction.py")
        self.assertEqual(ec.REPORT_JSON.read_text(encoding="utf-8"), js, "报告与当前规则/金标不一致")
        self.assertEqual(ec.REPORT_MD.read_text(encoding="utf-8"), md, "报告与当前规则/金标不一致")

    def test_quality_floor(self):
        items = json.loads(ec.GOLD.read_text(encoding="utf-8"))
        m = ec.evaluate(items)["metrics"]
        self.assertGreaterEqual(m["precision"], 0.9)
        self.assertGreaterEqual(m["recall"], 0.85)
        self.assertGreaterEqual(m["f1"], 0.9)


if __name__ == "__main__":
    unittest.main()
