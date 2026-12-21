#!/usr/bin/env python3
"""一键导入：把 reviewlog.csv 逐行 POST 成 Event，写进「雅思遗忘体检」的证据总线。

路线 A：CSV → Event → POST /api/emit（作品一 server，默认 http://127.0.0.1:8765）。
只发由 CSV 派生的最小事件：不发口语原文，payload 只保留作品一契约允许的
category（G/V/S）与 score；目标默认只允许回环地址（127.0.0.1 / localhost / ::1），
传非回环地址会被拒绝（除非显式加 --allow-remote）。

用法：
  python3 scripts/push_reviewlog.py --csv reviewlog.csv
  python3 scripts/push_reviewlog.py --csv reviewlog.csv --dry-run
  python3 scripts/push_reviewlog.py --csv reviewlog.csv --user-id u_abc123

字段映射（对齐作品一 server/contracts.py 的 Event 契约 v0.2.0）：
  item_id          → item_id（0..1,000,000）
  category=transfer → event_type="chinglish"；其余 → event_type="speak"
  outcome=0        → severity="major"（Event.grade=0，Again），score=0.0
  outcome=1        → severity="style"（Event.grade=2，Good），score=1.0
  category         → payload.category：G 语法（determiner/noun/preposition/word_order/
                     verb_agreement/tense）、V 词汇搭配（collocation/transfer）、
                     S 语域（register）；P（发音）本 Skill 不产出
  event_key        → "ssc:<CSV sha256 前 16 位>:<行号>"，同一份 CSV 重复导入幂等
  source_agent     → "scene-speaking-coach"
  gap_days         → 不发送：事件库用 ts 排序重放，gap_days 无落点（CSV 仍保留该列）

依赖：只用标准库（urllib.request）。运行前先起作品一后端：
  cd ielts-forgetting-kt && python3 -m uvicorn server.app:app --host 127.0.0.1 --port 8765
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import ProxyHandler, Request, build_opener

# 本机回环请求不走系统代理：系统代理（如 127.0.0.1:10809）会把发往 127.0.0.1 的请求
# 转给代理进程，导致 503 / 连接失败。显式禁用 ProxyHandler 后只直连回环地址。
_OPENER = build_opener(ProxyHandler({}))

FIELDS = ["user_id", "item_id", "gap_days", "outcome", "category"]
VALID_CATS = {
    "determiner", "noun", "preposition", "word_order", "verb_agreement",
    "tense", "collocation", "register", "transfer",
}
# 本 Skill 的 9 类错误 → 作品一 explainer 的 G/V/P/S 分类（P 发音不产出）
BUS_CATEGORY = {
    "determiner": "G", "noun": "G", "preposition": "G", "word_order": "G",
    "verb_agreement": "G", "tense": "G", "collocation": "V", "transfer": "V",
    "register": "S",
}
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
DEFAULT_API = "http://127.0.0.1:8765"
SOURCE_AGENT = "scene-speaking-coach"
USER_ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")  # 与作品一 /api/emit 的 user_id 校验一致


def validate_api(api: str, allow_remote: bool = False) -> str:
    """校验后端地址：默认只接受回环地址，防止把学习记录发到外部。"""
    u = urlparse(api)
    if u.scheme not in ("http", "https") or not u.netloc:
        raise ValueError(f"无效的后端地址：{api}")
    host = (u.hostname or "").lower()
    if host not in LOOPBACK_HOSTS and not allow_remote:
        raise ValueError(f"拒绝向非回环地址 {api} 发送事件（确需远端请显式加 --allow-remote）")
    return api.rstrip("/")


def load_rows(path: Path) -> list:
    """读 reviewlog.csv；支持有表头与无表头两种写法。"""
    with open(path, encoding="utf-8", newline="") as f:
        rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]
    if not rows:
        return []
    header = [c.strip() for c in rows[0]]
    if header[:5] == FIELDS:
        body = rows[1:]
    else:
        body = rows
    out = []
    for i, r in enumerate(body):
        if len(r) < 5:
            raise ValueError(f"第 {i + 1} 行不足 5 列：{r}")
        rec = dict(zip(FIELDS, [c.strip() for c in r[:5]]))
        out.append(rec)
    return out


def build_event(row: dict, ts: int | None = None, event_key: str = "") -> dict:
    """一行 CSV → 一条 Event（字段名与 payload 白名单对齐作品一 server/contracts.py）。"""
    item_id = int(row["item_id"])
    if not 0 <= item_id <= 1_000_000:
        raise ValueError(f"item_id 超出 0..1,000,000：{item_id}")
    outcome = int(row["outcome"])
    if outcome not in (0, 1):
        raise ValueError(f"outcome 只能是 0 或 1：{row}")
    category = (row.get("category") or "").strip()
    if category not in VALID_CATS:
        raise ValueError(f"未知错误类别：{category!r}")
    ev = {
        "item_id": item_id,
        "event_type": "chinglish" if category == "transfer" else "speak",
        "severity": "major" if outcome == 0 else "style",
        "source_agent": SOURCE_AGENT,
        "payload": {
            "category": BUS_CATEGORY[category],
            "score": 0.0 if outcome == 0 else 1.0,
        },
        "ts": int(ts if ts is not None else time.time() * 1000),
    }
    if event_key:
        ev["event_key"] = event_key
    return ev


def _csv_key(path: Path, index: int) -> str:
    """同一份 CSV 的同一行生成稳定的 event_key，作品一按 (user_id, event_key) 幂等。"""
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    return f"ssc:{digest}:{index}"


def post_event(api: str, user_id: str, event: dict, timeout: float = 5.0) -> int:
    """POST 一条 Event 到 /api/emit?user_id=...，返回后端事件 id。"""
    url = f"{api}/api/emit?user_id={user_id}"
    data = json.dumps(event, ensure_ascii=False).encode("utf-8")
    req = Request(url, data=data, method="POST",
                  headers={"Content-Type": "application/json"})
    with _OPENER.open(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8")
    j = json.loads(body) if body else {}
    return int(j.get("id", 0))


def push(csv_path: Path, api: str = DEFAULT_API, user_id: str = "", dry_run: bool = False,
         timeout: float = 5.0) -> dict:
    """批量推送。user_id 为空时用 CSV 的 user_id；仍为空则用 'default'。"""
    api = validate_api(api)
    rows = load_rows(csv_path)
    events, errors = [], []
    for i, row in enumerate(rows, 1):
        try:
            uid = user_id or row.get("user_id") or "default"
            if not USER_ID_RE.match(uid):
                raise ValueError(f"user_id 非法（需 ^[A-Za-z0-9_.:-]{{1,64}}$）：{uid!r}")
            ev = build_event(row, event_key=_csv_key(csv_path, i))
            events.append({"user_id": uid, "event": ev})
        except Exception as e:  # noqa: BLE001 逐行报错不中断
            errors.append({"row": i, "error": str(e), "row_data": row})
    sent = []
    if not dry_run:
        for item in events:
            try:
                eid = post_event(api, item["user_id"], item["event"], timeout=timeout)
                sent.append({"row": eid, "user_id": item["user_id"], "item_id": item["event"]["item_id"]})
            except Exception as e:  # noqa: BLE001
                errors.append({"row": None, "error": f"POST 失败：{e}", "item_id": item["event"]["item_id"]})
    return {"rows": len(rows), "events": events, "sent": sent, "errors": errors, "dry_run": dry_run}


def main():
    ap = argparse.ArgumentParser(description="把 reviewlog.csv 导入作品一证据总线（POST /api/emit）")
    ap.add_argument("--csv", required=True, help="export_reviewlog.py 生成的 reviewlog.csv")
    ap.add_argument("--api", default=DEFAULT_API, help="作品一后端地址（默认 http://127.0.0.1:8765，只允许回环地址）")
    ap.add_argument("--user-id", default="", help="写入账本的 user_id；空则用 CSV 的 user_id")
    ap.add_argument("--dry-run", action="store_true", help="只打印将要发送的 Event，不发请求")
    ap.add_argument("--timeout", type=float, default=5.0)
    ap.add_argument("--allow-remote", action="store_true", help="允许非回环地址（不推荐）")
    a = ap.parse_args()

    try:
        api = validate_api(a.api, a.allow_remote)
    except ValueError as e:
        raise SystemExit(str(e))

    res = push(Path(a.csv), api, a.user_id, a.dry_run, a.timeout)
    if a.dry_run:
        print(json.dumps(res["events"], ensure_ascii=False, indent=1))
        print(f"[dry-run] {res['rows']} 行 → {len(res['events'])} 条 Event，未发送；错误 {len(res['errors'])} 条",
              file=sys.stderr)
        return
    print(json.dumps({"rows": res["rows"], "sent": len(res["sent"]), "errors": res["errors"]},
                     ensure_ascii=False, indent=1))
    if res["errors"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
