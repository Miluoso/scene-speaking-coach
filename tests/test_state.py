"""激活状态：记录 hits 与场景，达到 3 次 + 2 场景才算激活；取卡时优先待复现。"""
import json
import tempfile
import unittest
from pathlib import Path

import record_activation as ra
import retrieve_cards as rc
from common import REFS

DECK = REFS / "activation_deck.json"


class StateRecordTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "activate_state.json"

    def test_record_increments_hits(self):
        data = ra.load(self.path)
        rec = ra.record(data, "to be fair", "daily", "2026-12-13")
        self.assertEqual(rec["hits"], 1)
        self.assertFalse(rec["activated"])
        rec = ra.record(data, "To Be Fair", "travel")
        self.assertEqual(rec["hits"], 2)
        self.assertEqual(sorted(rec["scenes"]), ["daily", "travel"])

    def test_activation_needs_hits_and_scenes(self):
        data = ra.load(self.path)
        for _ in range(3):
            rec = ra.record(data, "in advance", "daily")
        self.assertFalse(rec["activated"], "同一场景 3 次不应算激活")
        rec = ra.record(data, "in advance", "travel")
        self.assertTrue(rec["activated"])

    def test_report_counts(self):
        data = ra.load(self.path)
        ra.record(data, "a", "daily")
        ra.record(data, "b", "daily")
        for s in ("daily", "travel", "interview"):
            ra.record(data, "c", s)
        rep = ra.report(data)
        self.assertEqual(rep["cards"], 3)
        self.assertGreaterEqual(rep["retry"], 2)

    def test_persisted_file_shape(self):
        data = ra.load(self.path)
        ra.record(data, "by heart", "daily")
        self.path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        again = ra.load(self.path)
        self.assertIn("by heart", again["cards"])


class StatePrioritisationTest(unittest.TestCase):
    def test_retry_card_comes_first(self):
        state = {"to be fair": {"hits": 1, "scenes": ["daily"]}}
        cards = rc.retrieve(DECK, "cambridge_part3", 3, state=state)
        self.assertEqual(cards[0]["en"].lower(), "to be fair")
        self.assertEqual(cards[0]["state"]["hits"], 1)

    def test_activated_card_excluded(self):
        state = {"argue with sb": {"hits": 3, "scenes": ["daily", "travel", "interview"]}}
        cards = rc.retrieve(DECK, "cambridge_part3", 5, state=state)
        self.assertNotIn("argue with sb", [c["en"].lower() for c in cards])

    def test_activated_card_included_on_request(self):
        state = {"argue with sb": {"hits": 3, "scenes": ["daily", "travel", "interview"]}}
        cards = rc.retrieve(DECK, "cambridge_part3", rc.MAX_N, state=state, include_activated=True)
        self.assertIn("argue with sb", [c["en"].lower() for c in cards])

    def test_without_state_no_state_field(self):
        cards = rc.retrieve(DECK, "travel", 2)
        self.assertNotIn("state", cards[0])


if __name__ == "__main__":
    unittest.main()
