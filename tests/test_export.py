"""CSV 导出：表头顺序、取值、未知类别告警、目录自动创建、重复 item_id 报错。"""
import csv
import io
import tempfile
import unittest
from pathlib import Path

import export_reviewlog as er


class ExportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def read_csv(self, path):
        with open(path, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    def test_demo_header_and_rows(self):
        out = self.dir / "reviewlog.csv"
        er.write_csv(er.normalize(er.DEMO, 7), out)
        rows = self.read_csv(out)
        self.assertEqual(len(rows), len(er.DEMO))
        self.assertEqual(list(rows[0].keys()), er.FIELDS)
        self.assertTrue(all(r["user_id"] == "7" for r in rows))

    def test_outcome_normalized_to_01(self):
        rows = er.normalize([{"item_id": 0, "outcome": 5, "category": "tense"},
                             {"item_id": 1, "outcome": 0, "category": "tense"}], 0)
        self.assertEqual([r["outcome"] for r in rows], [1, 0])

    def test_unknown_category_falls_back_with_warning(self):
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            rows = er.normalize([{"item_id": 0, "outcome": 0, "category": "spelling"}], 0)
        self.assertEqual(rows[0]["category"], "transfer")
        self.assertIn("spelling", buf.getvalue())
        self.assertIn("[warn]", buf.getvalue())

    def test_duplicate_item_id_rejected(self):
        with self.assertRaises(ValueError):
            er.normalize([{"item_id": 1}, {"item_id": 1}], 0)

    def test_writes_into_missing_directory(self):
        out = self.dir / "nested" / "deeper" / "reviewlog.csv"
        er.write_csv(er.normalize(er.DEMO, 0), out)
        self.assertTrue(out.is_file())

    def test_load_accepts_wrapped_items(self):
        p = self.dir / "review.json"
        p.write_text('{"items":[{"item_id":0,"category":"tense","outcome":1}]}', encoding="utf-8")
        rows = er.load(p)
        self.assertEqual(len(rows), 1)


if __name__ == "__main__":
    unittest.main()
