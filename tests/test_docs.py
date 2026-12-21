"""文档口径：README 与参考文档里写的数字必须与卡库/题库的实际统计一致。"""
import re
import unittest

from common import ROOT, REFS, load


def _counts():
    base = load("activation_deck.json")
    atlas = load("activation_deck_atlas.json")
    full = load("activation_deck_full.json")
    pq = load("part3-questions.json")
    return base, atlas, full, pq


class ReadmeStatsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")
        cls.base, cls.atlas, cls.full, cls.pq = _counts()

    def test_summary_card_count_and_scene_coverage(self):
        total = sum(len(v) for v in self.full["deck"].values())
        tagged = sum(len(v) for k, v in self.full["deck"].items() if k != "general")
        pct = round(100 * tagged / total, 1)
        self.assertEqual(total, self.full["meta"]["stats"]["total"])
        self.assertIn(f"卡库 {total} 张，其中 {tagged} 张带场景标签（{pct}%）", self.readme)

    def test_source_table_rows(self):
        base_n = sum(len(v) for v in self.base["deck"].values())
        base_tag = sum(len(v) for k, v in self.base["deck"].items() if k != "general")
        atlas_n = sum(len(v) for v in self.atlas["deck"].values())
        full_n = sum(len(v) for v in self.full["deck"].values())
        self.assertIn(f"| {base_n} | {base_tag}（{round(100 * base_tag / base_n, 1)}%） |", self.readme)
        self.assertIn(f"| {atlas_n} | {atlas_n}（100%） |", self.readme)
        tagged = base_tag + atlas_n
        self.assertIn(
            f"| 合计（`activation_deck_full.json`） | {full_n} | {tagged}（{round(100 * tagged / full_n, 1)}%） |",
            self.readme)

    def test_scene_table_rows(self):
        base_scene = {k: len(v) for k, v in self.base["deck"].items()}
        atlas_scene = {k: len(v) for k, v in self.atlas["deck"].items()}
        full_scene = {k: len(v) for k, v in self.full["deck"].items()}
        for sid in ("cambridge_part3", "daily", "interview", "travel", "describe"):
            self.assertIn(
                f"| {sid} | {full_scene[sid]} | Word Atlas {atlas_scene[sid]} + 笔记 {base_scene[sid]} |",
                self.readme, sid)
        self.assertIn(f"| general | {full_scene['general']} | 全部来自笔记 |", self.readme)

    def test_question_bank_numbers(self):
        topics = self.pq["topics"]
        q_total = sum(len(v["questions"]) for v in topics.values())
        tiers = {}
        for body in topics.values():
            for q in body["questions"]:
                tiers[q["tier"]] = tiers.get(q["tier"], 0) + 1
        self.assertIn(f"题库 {q_total} 题 / {len(topics)} 话题", self.readme)
        self.assertIn(
            f"part3 {tiers['part3']} 题（抽象讨论）、part1 {tiers['part1']} 题（个人化事实提问）、unsure {tiers['unsure']} 题",
            self.readme)

    def test_reference_docs_carry_scene_counts(self):
        act = (REFS / "activation.md").read_text(encoding="utf-8")
        full_scene = {k: len(v) for k, v in self.full["deck"].items()}
        line = (f"cambridge_part3 {full_scene['cambridge_part3']} / daily {full_scene['daily']} / "
                f"interview {full_scene['interview']} / travel {full_scene['travel']} / "
                f"describe {full_scene['describe']} / general {full_scene['general']}")
        self.assertIn(line, act)

    def test_no_stale_numbers_or_flags_in_docs(self):
        """清理过的旧口径不应再出现。"""
        stale = ["5566", "1128/1220", "98（8.0%）", "--topic <topic>", "取卡不足 14 张"]
        for name in ("README.md", "SKILL.md", "PRIVACY.md", "THIRD_PARTY_NOTICES.md",
                     "references/activation.md", "references/scenes.md",
                     "references/note-activation.md", "references/part3-angle-framework.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            for s in stale:
                self.assertNotIn(s, text, f"{name} 仍含旧口径：{s}")

    def test_skill_version_matches_history_latest(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        m = re.search(r"^version:\s*(\S+)", skill, re.M)
        self.assertTrue(m, "SKILL.md 缺少 version")
        history = (ROOT / "docs" / "HISTORY.md").read_text(encoding="utf-8")
        versions = re.findall(r"^- \*\*v([\d.]+)\*\*", history, re.M)
        self.assertTrue(versions, "docs/HISTORY.md 没有版本记录")
        self.assertEqual(m.group(1), versions[0], "SKILL.md version 与 docs/HISTORY.md 最新版本记录不一致")

    def test_readme_has_no_version_log(self):
        """版本记录只在 docs/HISTORY.md，README 只留链接。"""
        self.assertNotRegex(self.readme, r"(?m)^- \*\*v[\d.]+\*\*")
        self.assertIn("docs/HISTORY.md", self.readme)
        self.assertIn("docs/INDEX.md", self.readme)


class DocsNavigationTest(unittest.TestCase):
    STATUS = ("**【当前有效】**", "**【历史快照·结论已撤回】**", "**【方法记录】**")

    def test_every_doc_has_status_line(self):
        targets = sorted(REFS.glob("*.md")) + [
            ROOT / "gold" / "README.md", ROOT / "results" / "report.md",
            ROOT / "docs" / "HISTORY.md",
        ]
        for p in targets:
            head = "\n".join(p.read_text(encoding="utf-8").splitlines()[:6])
            self.assertTrue(any(s in head for s in self.STATUS), f"{p.name} 开头缺少三态状态标注")

    def test_index_covers_all_docs(self):
        index = (ROOT / "docs" / "INDEX.md").read_text(encoding="utf-8")
        for p in sorted(REFS.glob("*.md")):
            self.assertIn(f"references/{p.name}", index, f"docs/INDEX.md 未列出 {p.name}")
        for rel in ("README.md", "results/report.md", "gold/README.md", "PRIVACY.md",
                    "THIRD_PARTY_NOTICES.md", "HISTORY.md"):
            self.assertIn(rel, index, f"docs/INDEX.md 未列出 {rel}")
        self.assertIn("**【当前有效】**", index)
        self.assertIn("**【历史快照·结论已撤回】**", index)
        self.assertIn("**【方法记录】**", index)

    def test_withdrawn_numbers_marked_in_history(self):
        history = (ROOT / "docs" / "HISTORY.md").read_text(encoding="utf-8")
        self.assertIn("撤回", history)
        self.assertIn("93.3%", history, "撤回的旧数字应保留在 HISTORY 而不是静默删除")
        self.assertIn("**【历史快照·结论已撤回】**", history)


if __name__ == "__main__":
    unittest.main()
