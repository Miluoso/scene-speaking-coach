"""卡库自洽性：字段完整、无重复、统计与内容一致。"""
import unittest

from common import base_deck, atlas_deck

REQUIRED = {"en", "cn", "book", "scene", "conf", "hint"}
SCENES = {"travel", "interview", "daily", "cambridge_part3", "describe", "general"}


class BaseDeckTest(unittest.TestCase):
    def setUp(self):
        self.data = base_deck()
        self.deck = self.data["deck"]

    def test_buckets(self):
        self.assertEqual(set(self.deck), SCENES)

    def test_card_fields(self):
        for sid, cards in self.deck.items():
            for c in cards:
                missing = REQUIRED - set(c)
                self.assertFalse(missing, f"{sid} 的卡缺字段 {missing}: {c}")
                self.assertTrue(c["en"].strip(), f"{sid} 有空 en")
                self.assertTrue(c["cn"].strip(), f"{sid} 空 cn: {c['en']}")
                self.assertEqual(c["scene"], sid, f"{c['en']} 的 scene 与桶 {sid} 不一致")

    def test_no_duplicate_en(self):
        seen = {}
        for sid, cards in self.deck.items():
            for c in cards:
                key = c["en"].lower()
                self.assertNotIn(key, seen, f"{c['en']} 重复出现：{seen.get(key)} 与 {sid}")
                seen[key] = sid

    def test_stats_match_content(self):
        stats = self.data["meta"]["stats"]
        total = sum(len(v) for v in self.deck.values())
        self.assertEqual(sum(stats["by_scene"].values()), total)
        self.assertEqual(stats["scene_tagged"] + stats["general"], total)
        self.assertEqual(stats["general"], len(self.deck["general"]))
        self.assertEqual(stats["total"] - stats["dupe"], total)
        for sid, per_book in stats["by_book_scene"].items():
            self.assertEqual(sum(per_book.values()), len(self.deck[sid]), sid)

    def test_round_robin_mixes_books(self):
        """卡量足够的场景桶，取前 3 张应覆盖至少 2 本笔记（三本轮转的直接效果）。"""
        for sid in ("travel", "interview", "daily", "cambridge_part3", "describe"):
            cards = self.deck[sid]
            if len(cards) < 6:
                continue
            books = {c["book"] for c in cards[:3]}
            self.assertGreaterEqual(len(books), 2, f"{sid} 前 3 张只来自 {books}")

    def test_describe_bucket_is_not_abstract_influence(self):
        """describe 桶曾被"影响/惊讶/特征"类抽象表达占满，那些属于 Part 3 思辨。"""
        banned = ("影响", "惊讶", "amazement", "influence", "susceptible")
        for c in self.deck["describe"]:
            text = (c["en"] + " " + c["cn"]).lower()
            hit = [b for b in banned if b.lower() in text]
            self.assertFalse(hit, f"{c['en']} / {c['cn']} 属抽象影响类，不该在 describe：{hit}")

    def test_meta_has_scene_labels(self):
        self.assertEqual(set(self.data["meta"]["scenes"]), SCENES - {"general"})


class AtlasDeckTest(unittest.TestCase):
    def setUp(self):
        self.data = atlas_deck()
        if self.data is None:
            self.skipTest("未生成 activation_deck_atlas.json")

    def test_every_card_is_scene_tagged(self):
        for sid, cards in self.data["deck"].items():
            if sid == "general":
                self.assertEqual(len(cards), 0, "Word Atlas 卡都应带话题标签，不该进 general")
            for c in cards:
                self.assertEqual(c["book"], "Word Atlas 搭配")
                self.assertEqual(c["scene"], sid)
                self.assertTrue(c["topic"], f"{c['en']} 缺 topic")

    def test_no_collision_with_base_deck(self):
        base = base_deck()["deck"]
        base_en = {c["en"].lower() for cards in base.values() for c in cards}
        for cards in self.data["deck"].values():
            for c in cards:
                self.assertNotIn(c["en"].lower(), base_en, f"{c['en']} 与作品一卡库重复")

    def test_stats_match(self):
        stats = self.data["meta"]["stats"]
        total = sum(len(v) for v in self.data["deck"].values())
        self.assertEqual(sum(stats["by_scene"].values()), total)
        self.assertEqual(stats["cards"], total)

    def test_license_attribution_present(self):
        src = self.data["meta"]["source"]
        self.assertIn("Word Atlas contributors", src)
        self.assertIn("CC BY 4.0", src)

    def test_scene_coverage_above_target(self):
        """合并后场景标签覆盖率应达到 80% 以上（扩容前为 7.5%）。"""
        base = base_deck()
        base_tagged = base["meta"]["stats"]["scene_tagged"]
        atlas_cards = sum(len(c) for sid, c in self.data["deck"].items() if sid != "general")
        total = sum(len(v) for v in base["deck"].values()) + atlas_cards
        coverage = (base_tagged + atlas_cards) / total
        self.assertGreater(coverage, 0.80, f"覆盖率仅 {coverage:.1%}")


if __name__ == "__main__":
    unittest.main()
