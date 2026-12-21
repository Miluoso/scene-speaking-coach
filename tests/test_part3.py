"""Part 3 题库：结构、tier 分布、索引一致、抽题行为、与卡库零重合。"""
import unittest

import draw_part3 as dp
import prepare_part3 as pp
from common import questions, topic_index, base_deck, atlas_deck

SCENES = {"travel", "interview", "daily", "cambridge_part3", "describe"}


class QuestionBankTest(unittest.TestCase):
    def setUp(self):
        self.data = questions()

    def test_topics_and_counts(self):
        topics = self.data["topics"]
        self.assertGreater(len(topics), 200)
        total = sum(len(v["questions"]) for v in topics.values())
        self.assertEqual(total, self.data["meta"]["stats"]["questions"])

    def test_index_matches_bank(self):
        idx = topic_index()
        topics = self.data["topics"]
        self.assertEqual(set(idx), set(topics))
        self.assertEqual(sum(v["n"] for v in idx.values()),
                         sum(len(v["questions"]) for v in topics.values()))
        for t, v in idx.items():
            self.assertEqual(v["n"], len(topics[t]["questions"]), t)
            self.assertEqual(v["scene"], topics[t]["scene"], t)

    def test_tiers_valid_and_part3_present(self):
        tiers = set()
        for body in self.data["topics"].values():
            for q in body["questions"]:
                tiers.add(q["tier"])
        self.assertTrue(tiers <= {"part1", "part3", "unsure"}, tiers)
        part3 = sum(1 for b in self.data["topics"].values() for q in b["questions"] if q["tier"] == "part3")
        self.assertGreater(part3, 200, f"Part 3 式提问只有 {part3} 道")

    def test_question_text_shape(self):
        for body in self.data["topics"].values():
            for q in body["questions"]:
                text = q["q"]
                self.assertIn("?", text, text)
                self.assertTrue(text.rstrip().endswith(("?", ")")), text)
                self.assertLess(len(text), 300, text)
                self.assertEqual("  " in text, False, f"多余空格: {text}")

    def test_no_answer_payload(self):
        """只能有题面与标签，不能带第三方回答正文。"""
        allowed = {"q", "tier", "direction", "frames"}
        for body in self.data["topics"].values():
            for q in body["questions"]:
                self.assertTrue(set(q) <= allowed, set(q) - allowed)

    def test_scene_values(self):
        for body in self.data["topics"].values():
            self.assertIn(body["scene"], SCENES)

    def test_typo_rule_effective(self):
        texts = [q["q"] for b in self.data["topics"].values() for q in b["questions"]]
        self.assertFalse(any("lof of" in t for t in texts))
        self.assertTrue(any("a lot of" in t for t in texts))

    def test_trailing_comment_stripped_but_bracket_kept(self):
        texts = [q["q"] for b in self.data["topics"].values() for q in b["questions"]]
        self.assertFalse(any("I don't think so" in t for t in texts))
        self.assertIn("Do you make a list for your work? (Does it help?)", texts)

    def test_classifier_thresholds(self):
        self.assertEqual(pp.tier_of("Do you think technology makes life easier?"), "part3")
        self.assertEqual(pp.tier_of("What are the advantages of online learning?"), "part3")
        self.assertEqual(pp.tier_of("Do you have a lot of furniture in your home?"), "part1")
        self.assertEqual(pp.tier_of("What kind of music do you like?"), "part1")

    def test_zero_overlap_with_card_decks(self):
        """题库题面不应与任何激活卡的 en 相同，避免抽题抽到短语卡。"""
        deck_en = {c["en"].lower() for cards in base_deck()["deck"].values() for c in cards}
        atlas = atlas_deck()
        if atlas:
            deck_en |= {c["en"].lower() for cards in atlas["deck"].values() for c in cards}
        for body in self.data["topics"].values():
            for q in body["questions"]:
                self.assertNotIn(q["q"].lower().strip("?"), deck_en, q["q"])


class DrawTest(unittest.TestCase):
    def setUp(self):
        self.data = questions()

    def test_default_draws_part3(self):
        got = dp.draw(self.data, 5, seed=1)
        self.assertEqual(len(got), 5)
        self.assertTrue(all(g["tier"] == "part3" for g in got), [g["tier"] for g in got])

    def test_deterministic_with_seed(self):
        a = dp.draw(self.data, 3, seed=42)
        b = dp.draw(self.data, 3, seed=42)
        self.assertEqual([g["question"] for g in a], [g["question"] for g in b])

    def test_topic_scoped(self):
        got = dp.draw(self.data, 2, topic="technology", tier="any", seed=3)
        self.assertTrue(all(g["topic"] == "technology" for g in got))

    def test_unknown_topic_rejected(self):
        with self.assertRaises(ValueError):
            dp.draw(self.data, 1, topic="no-such-topic")

    def test_angle_section_mapped(self):
        for g in dp.draw(self.data, 10, seed=5):
            if g["direction"] in dp.ANGLE_SECTION:
                self.assertTrue(g["angle_section"])

    def test_every_topic_has_atlas_topic(self):
        atlas = atlas_deck()
        valid = {c["topic"] for cards in atlas["deck"].values() for c in cards if c.get("topic")} if atlas else set()
        idx = topic_index()
        for t, v in idx.items():
            self.assertIn("atlas_topic", v, t)
            self.assertTrue(v["atlas_topic"], t)
            if valid:
                self.assertIn(v["atlas_topic"], valid, f"{t} 映射到不存在的 atlas topic {v['atlas_topic']}")

    def test_mapping_has_no_unmapped_topics(self):
        """slug + 题面关键词都无信号的话题不应太多（默认值兜底即可覆盖）。"""
        idx = topic_index()
        counts = {}
        for v in idx.values():
            counts[v["atlas_topic"]] = counts.get(v["atlas_topic"], 0) + 1
        self.assertLessEqual(counts.get(pp.DEFAULT_ATLAS_TOPIC, 0) / len(idx), 0.40,
                             f"落到默认话题的比例过高：{counts.get(pp.DEFAULT_ATLAS_TOPIC)}/{len(idx)}")

    def test_atlas_hint_uses_structured_topic(self):
        idx = topic_index()
        for g in dp.draw(self.data, 10, seed=9, topics_index=idx):
            self.assertIn("--atlas-topic", g["atlas_hint"])
            self.assertIn(g["atlas_topic"], g["atlas_hint"])

    def test_atlas_topic_hint_resolves_in_deck(self):
        """hint 给出的（场景, atlas topic）组合必须真的能取到卡——这是 B1 的回归测试。"""
        import retrieve_cards as rc
        idx = topic_index()
        deck = rc.load_deck(rc.DEFAULT_DECK, True)
        pairs = set()
        for sid, cards in deck.items():
            for c in cards:
                if c.get("topic"):
                    pairs.add((sid, c["topic"]))
        missing = [(t, v["atlas_scene"], v["atlas_topic"]) for t, v in idx.items()
                   if (v["atlas_scene"], v["atlas_topic"]) not in pairs]
        self.assertEqual(missing, [], f"{len(missing)} 个话题的 atlas 指引在卡库里取不到卡")

    def test_sample_topics_really_return_matching_cards(self):
        import retrieve_cards as rc
        idx = topic_index()
        for t in list(idx)[:5]:
            v = idx[t]
            cards = rc.retrieve(rc.DEFAULT_DECK, v["atlas_scene"], 3, atlas_topic=v["atlas_topic"])
            self.assertTrue(cards, t)
            self.assertTrue(all(c.get("topic") == v["atlas_topic"] for c in cards), t)

    def test_atlas_topic_mapping_ambiguity_counts(self):
        """话题→19 大类为关键词打分、同分按规则表顺序取第一个；README 引用的歧义数由此锁定。"""
        data = questions()
        idx = topic_index()
        atlas = atlas_deck()
        cards = {}
        for cs in atlas["deck"].values():
            for c in cs:
                cards[c["topic"]] = cards.get(c["topic"], 0) + 1
        ambiguous, smaller = 0, 0
        for slug, body in data["topics"].items():
            text = slug.replace("-", " ").replace("&", " ").lower()
            qtext = " ".join(q["q"] for q in body["questions"]).lower()
            scores = {topic: 2 * sum(1 for k in kws if k in text) + sum(1 for k in kws if k in qtext)
                      for topic, kws in pp.ATLAS_TOPIC_RULES.items()}
            top = max(scores.values())
            winners = [k for k, v in scores.items() if v == top]
            if top and len(winners) > 1:
                ambiguous += 1
                chosen = idx[slug]["atlas_topic"]
                if cards.get(chosen, 0) < max(cards.get(w, 0) for w in winners):
                    smaller += 1
        self.assertEqual(ambiguous, 69, f"同分多解话题数变了：{ambiguous}")
        self.assertEqual(smaller, 31, f"取到并列候选中较小桶的话题数变了：{smaller}")
        society = sum(1 for v in idx.values() if v["atlas_topic"] == "society")
        self.assertEqual(society, 71, f"落 society 的话题数变了：{society}")


if __name__ == "__main__":
    unittest.main()
