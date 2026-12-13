"""dist 包一致性：zip 内容必须与仓库当前文件逐字节相同。"""
import unittest
import zipfile

import package_skill as ps


class DistTest(unittest.TestCase):
    def test_zip_exists(self):
        self.assertTrue(ps.DIST.is_file(), "dist 包缺失，先跑 scripts/package_skill.py")

    def test_zip_matches_repo(self):
        expected = {p.relative_to(ps.ROOT).as_posix(): p.read_bytes() for p in ps.collect()}
        with zipfile.ZipFile(ps.DIST) as z:
            got = {n: z.read(n) for n in z.namelist()}
        self.assertEqual(sorted(set(expected) - set(got)), [], "zip 缺少文件，dist 包过期")
        self.assertEqual(sorted(set(got) - set(expected)), [], "zip 有多余文件")
        stale = sorted(n for n in set(expected) & set(got) if expected[n] != got[n])
        self.assertEqual(stale, [], f"zip 内容与仓库不一致（dist 过期）：{stale}")

    def test_zip_has_entrypoint_and_notices(self):
        with zipfile.ZipFile(ps.DIST) as z:
            names = set(z.namelist())
        self.assertIn("SKILL.md", names)
        self.assertIn("THIRD_PARTY_NOTICES.md", names)
        self.assertIn("references/activation_deck.json", names)
        self.assertFalse(any(n.startswith(("tests/", ".github/", "dist/")) for n in names))

    def test_rebuild_is_content_stable(self):
        """同样内容重复打包，条目顺序与各条目内容不变（zip 字节流随 zlib 版本变化，只比内容）。"""
        import tempfile
        from pathlib import Path

        def snapshot(path):
            with zipfile.ZipFile(path) as z:
                return [(i.filename, z.read(i.filename)) for i in z.infolist()]

        before = snapshot(ps.DIST)
        with tempfile.TemporaryDirectory() as tmp:
            other = Path(tmp) / "rebuild.zip"
            ps.build(other)
            after = snapshot(other)
        self.assertEqual([n for n, _ in before], [n for n, _ in after])
        for (n1, b1), (n2, b2) in zip(before, after):
            self.assertEqual(b1, b2, n1)


if __name__ == "__main__":
    unittest.main()
