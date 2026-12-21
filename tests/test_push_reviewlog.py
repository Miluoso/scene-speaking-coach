"""一键导入桥：CSV → Event → POST /api/emit，字段映射与回环守卫。"""
import http.server
import json
import tempfile
import threading
import unittest
from pathlib import Path

import common  # noqa: F401
import export_reviewlog as er
import push_reviewlog as pr


class MapTest(unittest.TestCase):
    def test_build_event_from_wrong_row(self):
        ev = pr.build_event({"user_id": "0", "item_id": "3", "gap_days": "2",
                             "outcome": "0", "category": "word_order"}, ts=1700000000000)
        self.assertEqual(ev["item_id"], 3)
        self.assertEqual(ev["event_type"], "speak")
        self.assertEqual(ev["severity"], "major")
        self.assertEqual(ev["source_agent"], "scene-speaking-coach")
        self.assertEqual(ev["payload"], {"category": "G", "score": 0.0})
        self.assertEqual(ev["ts"], 1700000000000)
        self.assertNotIn("event_key", ev)

    def test_build_event_transfer_and_correct(self):
        ev = pr.build_event({"user_id": "0", "item_id": "1", "gap_days": "0",
                             "outcome": "1", "category": "transfer"}, ts=1)
        self.assertEqual(ev["event_type"], "chinglish")
        self.assertEqual(ev["severity"], "style")
        self.assertEqual(ev["payload"], {"category": "V", "score": 1.0})

    def test_category_maps_to_bus_gvps(self):
        self.assertEqual(pr.BUS_CATEGORY["register"], "S")
        for cat in ("determiner", "noun", "preposition", "word_order", "verb_agreement", "tense"):
            self.assertEqual(pr.BUS_CATEGORY[cat], "G", cat)
        for cat in ("collocation", "transfer"):
            self.assertEqual(pr.BUS_CATEGORY[cat], "V", cat)
        self.assertTrue(set(pr.BUS_CATEGORY.values()) <= {"G", "V", "P", "S"})
        self.assertNotIn("P", set(pr.BUS_CATEGORY.values()))

    def test_event_matches_bus_contract_fields(self):
        ev = pr.build_event({"user_id": "0", "item_id": "0", "gap_days": "0",
                             "outcome": "0", "category": "determiner"}, ts=1, event_key="ssc:abc:1")
        self.assertEqual(set(ev), {"item_id", "event_type", "severity", "source_agent",
                                   "payload", "ts", "event_key"})
        self.assertIn(ev["event_type"], ("grade", "speak", "chinglish", "variant_fail", "review_pass", "cost"))
        self.assertIn(ev["severity"], ("major", "minor", "style"))
        allowed = {"category", "sentence_fp", "answer_fp", "user_fp", "score"}
        self.assertTrue(set(ev["payload"]) <= allowed)
        self.assertTrue(all(type(v) in (str, int, float, bool) for v in ev["payload"].values()))
        for forbidden in ("origin", "correct", "text", "sentence"):
            self.assertNotIn(forbidden, ev["payload"])

    def test_unknown_category_rejected(self):
        with self.assertRaises(ValueError):
            pr.build_event({"user_id": "0", "item_id": "1", "gap_days": "0",
                            "outcome": "0", "category": "no-such-cat"}, ts=1)

    def test_validate_api_loopback_only(self):
        self.assertEqual(pr.validate_api("http://127.0.0.1:8765/"), "http://127.0.0.1:8765")
        self.assertEqual(pr.validate_api("http://localhost:8765"), "http://localhost:8765")
        for bad in ("http://example.com:8765", "https://10.0.0.5:8765", "ftp://127.0.0.1", "not-a-url"):
            with self.assertRaises(ValueError, msg=bad):
                pr.validate_api(bad)
        self.assertEqual(pr.validate_api("http://example.com:8765", allow_remote=True),
                         "http://example.com:8765")


class LoadRowsTest(unittest.TestCase):
    def test_roundtrip_with_export_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "reviewlog.csv"
            er.write_csv(er.normalize(er.DEMO, 0), out)
            rows = pr.load_rows(out)
        self.assertEqual(len(rows), len(er.DEMO))
        self.assertEqual(set(rows[0]), set(pr.FIELDS))

    def test_headerless_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "noheader.csv"
            p.write_text("0,7,0,1,collocation\n", encoding="utf-8")
            rows = pr.load_rows(p)
        self.assertEqual(rows, [{"user_id": "0", "item_id": "7", "gap_days": "0",
                                 "outcome": "1", "category": "collocation"}])

    def test_bad_outcome_rejected(self):
        with self.assertRaises(ValueError):
            pr.build_event({"item_id": "1", "outcome": "2", "category": "tense", "gap_days": "0"})


class _Handler(http.server.BaseHTTPRequestHandler):
    received = []

    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n).decode("utf-8"))
        type(self).received.append({"path": self.path, "body": body})
        out = json.dumps({"id": len(type(self).received)}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):  # 静默
        pass


class PushIntegrationTest(unittest.TestCase):
    def setUp(self):
        _Handler.received = []
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.port = self.srv.server_address[1]
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def test_push_posts_all_rows_to_emit(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "reviewlog.csv"
            er.write_csv(er.normalize(er.DEMO, 0), out)
            res = pr.push(out, f"http://127.0.0.1:{self.port}", user_id="tester", timeout=5)
        self.assertEqual(res["rows"], len(er.DEMO))
        self.assertEqual(len(res["sent"]), len(er.DEMO))
        self.assertEqual(res["errors"], [])
        self.assertEqual(len(_Handler.received), len(er.DEMO))
        for r in _Handler.received:
            self.assertEqual(r["path"], "/api/emit?user_id=tester")
            self.assertEqual(r["body"]["source_agent"], "scene-speaking-coach")
            self.assertIn(r["body"]["event_type"], ("speak", "chinglish"))
            self.assertTrue(r["body"]["event_key"].startswith("ssc:"))
            self.assertTrue(set(r["body"]["payload"]) <= {"category", "score"})
            self.assertNotIn("origin", json.dumps(r["body"]))
            self.assertNotIn("correct", json.dumps(r["body"]))

    def test_same_csv_same_event_keys(self):
        """同一份 CSV 重复导入时 event_key 稳定（作品一据此幂等）。"""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "reviewlog.csv"
            er.write_csv(er.normalize(er.DEMO, 0), out)
            keys1 = [e["event"]["event_key"] for e in pr.push(out, dry_run=True)["events"]]
            keys2 = [e["event"]["event_key"] for e in pr.push(out, dry_run=True)["events"]]
        self.assertEqual(keys1, keys2)
        self.assertEqual(len(set(keys1)), len(keys1))

    def test_dry_run_sends_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "reviewlog.csv"
            er.write_csv(er.normalize(er.DEMO, 0), out)
            res = pr.push(out, f"http://127.0.0.1:{self.port}", dry_run=True)
        self.assertEqual(len(res["events"]), len(er.DEMO))
        self.assertEqual(_Handler.received, [])

    def test_csv_user_id_used_when_no_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "reviewlog.csv"
            out.write_text("user_id,item_id,gap_days,outcome,category\n0,4,0,1,tense\n", encoding="utf-8")
            pr.push(out, f"http://127.0.0.1:{self.port}", timeout=5)
        self.assertEqual(_Handler.received[0]["path"], "/api/emit?user_id=0")
        self.assertEqual(_Handler.received[0]["body"]["item_id"], 4)
        self.assertEqual(_Handler.received[0]["body"]["severity"], "style")

    def test_invalid_user_id_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "reviewlog.csv"
            er.write_csv(er.normalize(er.DEMO, 0), out)
            res = pr.push(out, f"http://127.0.0.1:{self.port}", user_id="bad id!", timeout=5)
        self.assertTrue(res["errors"])
        self.assertIn("user_id", res["errors"][0]["error"])
        self.assertEqual(_Handler.received, [])


if __name__ == "__main__":
    unittest.main()
