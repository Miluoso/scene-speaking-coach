"""纠错评测：冻结样本、双标注/仲裁、规则决策层行为与结果产物一致性。"""
import json
import unittest

import common  # noqa: F401
import build_sample as bs
import correction_gate as cg
import evaluate_corrector as ec
import make_report as mr
import score_agreement as sa

GOLD = common.ROOT / "gold"
RESULTS = common.ROOT / "results"
TYPES = set(cg.CATEGORIES)


def load_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class FrozenSampleTest(unittest.TestCase):
    def test_frozen_files_match_builder(self):
        out = bs.build()
        for p, text in out.items():
            self.assertEqual(p.read_text(encoding="utf-8"), text, f"{p.name} 与抽样脚本不一致（样本不得漂移）")

    def test_sample_size_and_ids(self):
        items = load_jsonl(GOLD / "items.jsonl")
        self.assertEqual(len(items), 100)
        ids = [x["id"] for x in items]
        self.assertEqual(ids, [f"S{i:03d}" for i in range(1, 101)])
        sample = json.loads((GOLD / "sample_ids.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["ids"], ids)
        self.assertEqual((sample["positive"], sample["negative"]), (60, 40))
        self.assertEqual(sample["strata"], {t: 10 for t in cg.CATEGORIES})

    def test_provenance_anchors_exist_in_card_deck(self):
        deck = json.loads((common.REFS / "activation_deck.json").read_text(encoding="utf-8"))
        cards = {c["en"] for arr in deck["deck"].values() for c in arr}
        prov = json.loads((GOLD / "provenance.json").read_text(encoding="utf-8"))
        self.assertEqual(len(prov), 100)
        for sid, p in prov.items():
            if p["card"]:
                self.assertIn(p["card"], cards, f"{sid} 的锚定卡不在卡库")

    def test_blind_file_has_no_labels(self):
        rows = load_jsonl(GOLD / "items_for_annotation.jsonl")
        self.assertEqual(len(rows), 100)
        for r in rows:
            self.assertEqual(set(r), {"id", "utterance"})


class AnnotationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = {r["id"]: r for r in load_jsonl(GOLD / "annotations_A.jsonl")}
        cls.b = {r["id"]: r for r in load_jsonl(GOLD / "annotations_B.jsonl")}
        cls.adj = {r["id"]: r for r in load_jsonl(GOLD / "adjudicated.jsonl")}

    def test_annotation_schema_and_counts(self):
        for name, rows in (("A", self.a), ("B", self.b)):
            self.assertEqual(len(rows), 100, name)
            pos = [r for r in rows.values() if r["should_correct"]]
            self.assertEqual(len(pos), 60, name)
            for r in rows.values():
                self.assertIsInstance(r["should_correct"], bool)
                if r["should_correct"]:
                    self.assertIn(r["error_type"], TYPES, f"{name} {r['id']}")
                else:
                    self.assertEqual(r["error_type"], "", f"{name} {r['id']}")

    def test_adjudicated_has_reason_for_every_mismatch(self):
        for sid, row in self.adj.items():
            self.assertIn(row["should_correct"], (True, False))
            if row["should_correct"]:
                self.assertIn(row["error_type"], TYPES, sid)
            mismatch = (row["a_should_correct"] != row["b_should_correct"] or
                        (row["a_should_correct"] and row["b_should_correct"]
                         and row["a_error_type"] != row["b_error_type"]))
            if mismatch:
                self.assertEqual(row["status"], "type_mismatch_adjudicated" if
                                 row["a_should_correct"] == row["b_should_correct"] else "decision_mismatch_adjudicated", sid)
                self.assertTrue(row["adjudication_reason"], f"{sid} 缺仲裁理由")
            else:
                self.assertEqual(row["status"], "consensus", sid)
                self.assertIsNone(row["adjudication_reason"], sid)

    def test_adjudicated_counts(self):
        pos = [r for r in self.adj.values() if r["should_correct"]]
        self.assertEqual(len(pos), 60)
        counts = {t: sum(1 for r in pos if r["error_type"] == t) for t in cg.CATEGORIES}
        self.assertEqual(counts, {t: 10 for t in cg.CATEGORIES})


class GateBehaviourTest(unittest.TestCase):
    def test_detects_six_types(self):
        for text, cat in [
            ("In long run, learning English is good for my career.", "ArtOrDet"),
            ("He make progress in English every day.", "Nn_SVA"),
            ("It depends of the weather.", "Prep"),
            ("I did a mistake in the exam.", "Wci"),
            ("I very like this song.", "Wform"),
            ("Can you borrow me your pen?", "R"),
        ]:
            r = cg.judge(text)
            self.assertTrue(r["should_correct"], text)
            self.assertEqual(r["category"], cat, text)

    def test_common_negatives_not_flagged(self):
        for text in ("The result of the exam depends on how hard you work.",
                     "She applied for a job in a bank.",
                     "Can you tell me where the station is at?",
                     "I'm gonna grab a coffee, wanna come?",
                     "There are less people here than yesterday.",
                     "I am very bored in this class.",
                     "He speaks English very well."):
            self.assertFalse(cg.judge(text)["should_correct"], text)

    def test_rule_categories_in_taxonomy(self):
        cats = {c for _, c in cg.rules()}
        self.assertTrue(cats <= TYPES)
        self.assertEqual(len(cg.rules()), len({r for r, _ in cg.rules()}))


class ResultsFreshnessTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = load_jsonl(GOLD / "items.jsonl")
        cls.gold = load_jsonl(GOLD / "adjudicated.jsonl")

    def test_metrics_match_current_gold_and_rules(self):
        rep = ec.evaluate(self.items, self.gold)
        text = json.dumps(rep, ensure_ascii=False, indent=1) + "\n"
        self.assertEqual((RESULTS / "metrics.json").read_text(encoding="utf-8"), text,
                         "results/metrics.json 过期，跑 scripts/evaluate_corrector.py")

    def test_agreement_matches_annotations(self):
        rep = sa.evaluate(load_jsonl(GOLD / "annotations_A.jsonl"), load_jsonl(GOLD / "annotations_B.jsonl"))
        text = json.dumps(rep, ensure_ascii=False, indent=1) + "\n"
        self.assertEqual((RESULTS / "agreement.json").read_text(encoding="utf-8"), text,
                         "results/agreement.json 过期，跑 scripts/score_agreement.py")

    def test_report_and_figures_match(self):
        m = json.loads((RESULTS / "metrics.json").read_text(encoding="utf-8"))
        ag = json.loads((RESULTS / "agreement.json").read_text(encoding="utf-8"))
        adj = {r["id"]: r for r in self.gold}
        self.assertEqual((RESULTS / "report.md").read_text(encoding="utf-8"), mr.render_report(m, ag, adj))
        self.assertEqual((RESULTS / "confusion_matrix.svg").read_text(encoding="utf-8"),
                         mr.svg_confusion(m["confusion"]))
        self.assertEqual((RESULTS / "agreement_by_type.svg").read_text(encoding="utf-8"),
                         mr.svg_agreement(ag))

    def test_quality_floor(self):
        m = ec.evaluate(self.items, self.gold)["metrics"]
        self.assertGreaterEqual(m["precision"], 0.9)
        self.assertGreaterEqual(m["recall"], 0.8)
        self.assertGreaterEqual(m["f0_5"], 0.9)


if __name__ == "__main__":
    unittest.main()
