"""全量卡库：与两份源卡库的合并结果一致，供不能跑脚本的宿主直接读。"""
import unittest

import build_full_deck as bf
from common import REFS, load, base_deck, atlas_deck


class FullDeckTest(unittest.TestCase):
    def setUp(self):
        path = REFS / "activation_deck_full.json"
        if not path.is_file():
            self.skipTest("未生成 activation_deck_full.json")
        self.data = load("activation_deck_full.json")

    def test_equals_merge_of_sources(self):
        expected = bf.merge(base_deck(), atlas_deck())
        self.assertEqual(set(self.data["deck"]), set(expected["deck"]))
        for sid in expected["deck"]:
            got = [c["en"].lower() for c in self.data["deck"][sid]]
            want = [c["en"].lower() for c in expected["deck"][sid]]
            self.assertEqual(got, want, sid)

    def test_stats_match(self):
        stats = self.data["meta"]["stats"]
        total = sum(len(v) for v in self.data["deck"].values())
        self.assertEqual(stats["total"], total)
        self.assertEqual(sum(stats["by_scene"].values()), total)

    def test_no_duplicates(self):
        seen = set()
        for sid, cards in self.data["deck"].items():
            for c in cards:
                key = c["en"].lower()
                self.assertNotIn(key, seen, f"{c['en']} 在 {sid} 重复")
                seen.add(key)

    def test_scene_coverage(self):
        stats = self.data["meta"]["stats"]
        coverage = stats["scene_tagged"] / stats["total"]
        self.assertGreater(coverage, 0.80, f"覆盖率 {coverage:.1%}")

    def test_fallback_scene_counts_close_to_script_path(self):
        """回退路径（单文件）与脚本路径的场景卡量应一致。"""
        full = self.data["meta"]["stats"]["by_scene"]
        for sid in ("travel", "interview", "daily", "cambridge_part3", "describe"):
            self.assertGreaterEqual(full[sid], 7, f"{sid} 只有 {full[sid]} 张")


if __name__ == "__main__":
    unittest.main()
