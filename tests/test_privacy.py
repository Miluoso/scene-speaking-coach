"""隐私：导出只留元数据，口语原文不落库。把这条约定用测试锁住。"""
import csv
import tempfile
import unittest
from pathlib import Path

import common  # noqa: F401  # 把 scripts/ 加入 import 路径
import export_reviewlog as er

RAW_FIELDS = ("origin", "correct", "text", "sentence", "answer", "raw")
RAW_SAMPLES = ("I very like it", "open the light", "a apple", "this song grew on me")


class ExportMinimalismTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def export(self, rows):
        out = self.dir / "reviewlog.csv"
        er.write_csv(er.normalize(rows, 0), out)
        return out

    def test_header_is_exactly_fields(self):
        out = self.export(er.DEMO)
        with open(out, encoding="utf-8", newline="") as f:
            header = next(csv.reader(f))
        self.assertEqual(header, er.FIELDS)
        for bad in RAW_FIELDS:
            self.assertNotIn(bad, header)

    def test_raw_text_not_written(self):
        """输入带 origin/correct，导出文件里不能出现任何原文字符串。"""
        out = self.export(er.DEMO)
        content = out.read_text(encoding="utf-8")
        for sample in RAW_SAMPLES:
            self.assertNotIn(sample, content, f"原文 {sample!r} 泄漏进 CSV")
        self.assertNotIn("origin", content)
        self.assertNotIn("correct", content)

    def test_extra_input_fields_are_dropped(self):
        rows = [{"item_id": 0, "outcome": 1, "category": "tense",
                 "origin": "he go to school", "correct": "he goes to school",
                 "text": "raw text", "sentence": "raw sentence"}]
        out = self.export(rows)
        content = out.read_text(encoding="utf-8")
        for bad in ("he go to school", "he goes to school", "raw text", "raw sentence"):
            self.assertNotIn(bad, content)
        self.assertEqual(list(self.read_rows(out)[0].keys()), er.FIELDS)

    def read_rows(self, path):
        with open(path, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    def test_fields_constant_is_minimal(self):
        """FIELDS 只能含这五个元数据字段；新增字段须同时改本测试与 PRIVACY.md。"""
        self.assertEqual(er.FIELDS, ["user_id", "item_id", "gap_days", "outcome", "category"])

    def test_no_identity_fields(self):
        for bad in ("name", "email", "phone", "ip", "device", "user_name", "nickname"):
            self.assertNotIn(bad, er.FIELDS)

    def test_default_user_id_is_numeric_zero(self):
        out = self.export(er.DEMO)
        rows = self.read_rows(out)
        self.assertTrue(all(r["user_id"] == "0" for r in rows))


class NoNetworkTest(unittest.TestCase):
    # 唯一允许带网络的脚本：push_reviewlog.py（可选一键导入桥，只 POST 到本机回环地址）
    NETWORK_ALLOWED = {"push_reviewlog.py"}

    def test_scripts_do_not_import_network_modules(self):
        import ast
        from pathlib import Path as P
        banned = {"socket", "urllib", "requests", "http", "httpx", "ssl", "ftplib", "telnetlib"}
        root = P(__file__).resolve().parent.parent / "scripts"
        for p in root.glob("*.py"):
            if p.name in self.NETWORK_ALLOWED:
                continue
            tree = ast.parse(p.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names = [node.module.split(".")[0]]
                hit = banned.intersection(names)
                self.assertFalse(hit, f"{p.name} 引入了网络模块 {hit}")

    def test_network_bridge_is_loopback_only(self):
        """允许联网的只有导入桥，且它默认只接受回环地址。"""
        import push_reviewlog as pr
        self.assertEqual(pr.LOOPBACK_HOSTS, {"127.0.0.1", "localhost", "::1"})
        self.assertEqual(pr.DEFAULT_API, "http://127.0.0.1:8765")
        with self.assertRaises(ValueError):
            pr.validate_api("http://example.com:8765")
        self.assertEqual(pr.validate_api("http://127.0.0.1:8765/"), "http://127.0.0.1:8765")


if __name__ == "__main__":
    unittest.main()
