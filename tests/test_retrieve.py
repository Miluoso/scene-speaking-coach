"""抽卡行为：去重、来源过滤、边界校验、general 兜底。"""
import unittest
from pathlib import Path

import retrieve_cards as rc
from common import base_deck, REFS

DECK = REFS / "activation_deck.json"


class RetrieveTest(unittest.TestCase):
    def test_returns_n_cards(self):
        cards = rc.retrieve(DECK, "travel", 3)
        self.assertEqual(len(cards), 3)
        self.assertEqual(len({c["en"].lower() for c in cards}), 3)

    def test_unknown_scene_rejected(self):
        with self.assertRaises(ValueError):
            rc.retrieve(DECK, "no-such-scene", 3)

    def test_n_bounds(self):
        with self.assertRaises(ValueError):
            rc.retrieve(DECK, "travel", 0)
        with self.assertRaises(ValueError):
            rc.retrieve(DECK, "travel", rc.MAX_N + 1)

    def test_book_filter(self):
        book = "雅思真题拓展词组"
        cards = rc.retrieve(DECK, "cambridge_part3", 3, book=book)
        self.assertTrue(cards)
        self.assertTrue(all(c["book"] == book for c in cards), [c["book"] for c in cards])

    def test_scene_cards_preferred(self):
        """场景桶有卡时，抽出的卡应首选该场景，不混入 general。"""
        cards = rc.retrieve(DECK, "travel", 3, include_atlas=False)
        self.assertTrue(all(c["scene"] == "travel" for c in cards), [c["scene"] for c in cards])

    def test_atlas_merge_only_when_present(self):
        with_atlas = rc.retrieve(DECK, "cambridge_part3", 8, include_atlas=True)
        without = rc.retrieve(DECK, "cambridge_part3", 8, include_atlas=False)
        if (REFS / "activation_deck_atlas.json").is_file():
            books = {c["book"] for c in with_atlas}
            self.assertGreaterEqual(len(books), 2)
            self.assertEqual({c["book"] for c in without} - {"Word Atlas 搭配"}, {c["book"] for c in without})
        self.assertEqual(len(without), 8)

    def test_topic_keyword_boost(self):
        cards = rc.retrieve(DECK, "cambridge_part3", 5, topic="technology")
        self.assertEqual(len(cards), 5)

    def test_general_fallback(self):
        """基础卡库 describe 只有 7 张，取 20 张不应报错，超出部分用 general 兜底。"""
        cards = rc.retrieve(DECK, "describe", 20, include_atlas=False)
        self.assertEqual(len(cards), 20)
        self.assertTrue(any(c["scene"] == "general" for c in cards))

    def test_default_load_uses_full_deck_when_present(self):
        deck = rc.load_deck(DECK, True)
        full = REFS / "activation_deck_full.json"
        if full.is_file():
            import json
            expected = json.loads(full.read_text(encoding="utf-8"))["deck"]
            self.assertEqual({k: len(v) for k, v in deck.items()}, {k: len(v) for k, v in expected.items()})

    def test_atlas_topic_filter(self):
        cards = rc.retrieve(DECK, "cambridge_part3", 3, atlas_topic="technology")
        self.assertTrue(cards)
        self.assertTrue(all(c.get("topic") == "technology" for c in cards), [c.get("topic") for c in cards])

    def test_unknown_atlas_topic_rejected(self):
        with self.assertRaises(ValueError):
            rc.retrieve(DECK, "cambridge_part3", 3, atlas_topic="no-such-topic")

    def test_strict_topic_warns_when_unmatched(self):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            cards = rc.retrieve(DECK, "cambridge_part3", 2, topic="money-&-expensive-things", strict_topic=True)
        self.assertIn("未命中", buf.getvalue())
        self.assertTrue(all(c.get("topic_matched") is False for c in cards))

    def test_books_in_order_includes_atlas(self):
        cards = base_deck()["deck"]["travel"]
        books = rc._books_in(cards)
        self.assertEqual(books[0], "英语重点短语")
        self.assertIn("Word Atlas 搭配", rc.BOOK_ORDER)


if __name__ == "__main__":
    unittest.main()
