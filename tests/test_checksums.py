"""SHA256SUMS：发布文件哈希清单必须与当前文件同步。"""
import unittest

import common  # noqa: F401  # 把 scripts/ 加入 import 路径
import make_checksums as mc


class ChecksumsTest(unittest.TestCase):
    def test_file_exists(self):
        self.assertTrue(mc.OUT.is_file(), "SHA256SUMS 缺失，先跑 scripts/make_checksums.py")

    def test_matches_current_files(self):
        current = mc.OUT.read_text(encoding="utf-8")
        self.assertEqual(current, mc.render(), "SHA256SUMS 与仓库文件不一致（过期）")

    def test_covers_entrypoints_and_dist(self):
        text = mc.OUT.read_text(encoding="utf-8")
        for name in ("SKILL.md", "README.md", "LICENSE", "PRIVACY.md", "THIRD_PARTY_NOTICES.md",
                     "dist/scene-speaking-coach.zip"):
            self.assertIn(f"  {name}\n", text, f"SHA256SUMS 未包含 {name}")

    def test_excludes_tests_and_self(self):
        text = mc.OUT.read_text(encoding="utf-8")
        self.assertNotIn("  tests/", text)
        self.assertNotIn("  SHA256SUMS", text)
        self.assertNotIn(".github/", text)

    def test_hashes_are_64_hex(self):
        for line in mc.OUT.read_text(encoding="utf-8").strip().splitlines():
            h, _, path = line.partition("  ")
            self.assertEqual(len(h), 64, path)
            int(h, 16)


if __name__ == "__main__":
    unittest.main()
