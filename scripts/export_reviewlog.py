#!/usr/bin/env python3
"""把口语陪练复盘清单导出成「雅思遗忘体检」可导入的复习日志 CSV。

两个作品独立，只靠这个 CSV 格式对接。字段：user_id,item_id,gap_days,outcome,category
outcome: 1=用户对了一次, 0=答错/未重说
category: determiner/noun/preposition/word_order/verb_agreement/tense/collocation/register/transfer

用法：
  python3 export_reviewlog.py --input review.json --out reviewlog.csv
  python3 export_reviewlog.py --demo --out reviewlog.csv      # 生成示例

review.json 格式（一个数组，每条形如）：
  [
    {"item_id": 0, "outcome": 0, "category": "word_order", "origin": "I very like it", "correct": "I like it very much"},
    {"item_id": 1, "outcome": 1, "category": "transfer", "origin": "open the light", "correct": "turn on the light"}
  ]
"""
import argparse
import csv
import json
import sys
from pathlib import Path

FIELDS = ["user_id", "item_id", "gap_days", "outcome", "category"]
VALID_CATS = {
    "determiner", "noun", "preposition", "word_order", "verb_agreement",
    "tense", "collocation", "register", "transfer",
}

DEMO = [
    {"item_id": 0, "outcome": 0, "category": "word_order", "origin": "I very like it", "correct": "I like it very much"},
    {"item_id": 1, "outcome": 1, "category": "transfer", "origin": "open the light", "correct": "turn on the light"},
    {"item_id": 2, "outcome": 0, "category": "determiner", "origin": "a apple", "correct": "an apple"},
    {"item_id": 3, "outcome": 1, "category": "collocation", "origin": "I grew on this song", "correct": "this song grew on me"},
]


def load(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        data = data.get("items", [])
    if not isinstance(data, list):
        raise ValueError("review.json 顶层应为数组或含 items 数组的对象")
    return data


def normalize(rows, user_id):
    out = []
    seen = set()
    unknown = []
    for i, r in enumerate(rows):
        item_id = int(r.get("item_id", i))
        if item_id in seen:
            raise ValueError(f"item_id 重复：{item_id}")
        seen.add(item_id)
        cat = str(r.get("category", "transfer")).strip()
        if cat not in VALID_CATS:
            # 未知类别统一归 transfer，避免作品一导入时出错；但要点名，不静默吞掉
            unknown.append((item_id, cat))
            cat = "transfer"
        outcome = 1 if int(r.get("outcome", 0)) else 0
        out.append({
            "user_id": user_id,
            "item_id": item_id,
            "gap_days": r.get("gap_days", 0),
            "outcome": outcome,
            "category": cat,
        })
    if unknown:
        detail = "、".join(f"item {i}: {c}" for i, c in unknown[:10])
        more = f"（另有 {len(unknown) - 10} 条）" if len(unknown) > 10 else ""
        print(f"[warn] 未识别的 category 已按 transfer 导出：{detail}{more}", file=sys.stderr)
        print(f"[warn] 可选类别：{', '.join(sorted(VALID_CATS))}", file=sys.stderr)
    return out


def write_csv(rows, path):
    p = Path(path)
    if p.parent and not p.parent.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description="导出口语复盘为作品一可导入 CSV")
    ap.add_argument("--input", help="review.json 路径")
    ap.add_argument("--out", required=True, help="输出 CSV 路径")
    ap.add_argument("--user-id", type=int, default=0, help="用户编号，默认 0")
    ap.add_argument("--demo", action="store_true", help="用内置示例数据")
    args = ap.parse_args()

    if args.demo:
        rows = DEMO
    elif args.input:
        rows = load(args.input)
    else:
        ap.error("需指定 --input 或 --demo")

    normalized = normalize(rows, args.user_id)
    write_csv(normalized, args.out)
    print(f"已写入 {len(normalized)} 条到 {args.out}", file=sys.stderr)
    print(open(args.out, encoding="utf-8").read(), end="")


if __name__ == "__main__":
    main()
