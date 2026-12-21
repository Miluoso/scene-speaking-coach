#!/usr/bin/env python3
"""分层抽样并冻结纠错评测集：gold/candidates.json（125 条候选）→ 100 条冻结样本。

用法：
  python3 scripts/build_sample.py           # 生成 gold/items.jsonl、gold/sample_ids.json、gold/provenance.json
  python3 scripts/build_sample.py --check   # 校验三份文件与当前候选池/种子一致（冻结后不得漂移）

分层配额（固定种子 20261221）：
  正例 60：ArtOrDet / Nn_SVA / Prep / Wci / Wform / R 各 10 条；
  负例 40：从负例候选池随机抽 40 条；
  合并后用同一 RNG 打乱，再按顺序编号 S001–S100（标注者看不出正负分组）。

来源与局限：
  本 Skill 不落盘用户对话日志，样本只能以自有卡库为锚点构造：候选句按 IELTS 口语语体写，
  card 字段记录对应的固定表达卡（references/activation_deck.json，1220 张）。
  负例是卡句的正确用法与口语可接受变体；正例是在对照句上注入单一典型错误。
  该局限写在 gold/README.md 与 results/report.md，不外推为真实用户分布。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GOLD = ROOT / "gold"
CANDIDATES = GOLD / "candidates.json"
ITEMS = GOLD / "items.jsonl"
SAMPLE_IDS = GOLD / "sample_ids.json"
PROVENANCE = GOLD / "provenance.json"

SEED = 20261221
FROZEN_AT = "2026-12-21"
TYPES = ("ArtOrDet", "Nn_SVA", "Prep", "Wci", "Wform", "R")
PER_TYPE = 10
N_NEG = 40


def _jsonl(rows):
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def build():
    pool = json.loads(CANDIDATES.read_text(encoding="utf-8"))["candidates"]
    by_type = {t: sorted([c for c in pool if c["bucket"] == t], key=lambda c: c["cid"]) for t in TYPES}
    negs = sorted([c for c in pool if c["bucket"] == "negative"], key=lambda c: c["cid"])
    rng = random.Random(SEED)

    picked = []
    for t in TYPES:
        if len(by_type[t]) < PER_TYPE:
            raise SystemExit(f"{t} 候选不足 {PER_TYPE} 条")
        picked += rng.sample(by_type[t], PER_TYPE)
    if len(negs) < N_NEG:
        raise SystemExit(f"负例候选不足 {N_NEG} 条")
    picked += rng.sample(negs, N_NEG)
    rng.shuffle(picked)

    items, prov = [], {}
    for i, c in enumerate(picked, 1):
        sid = f"S{i:03d}"
        items.append({"id": sid, "utterance": c["utterance"]})
        prov[sid] = {"cid": c["cid"], "bucket": c["bucket"], "should_correct": c["should_correct"],
                     "error_type": c["error_type"], "card": c["card"], "note": c["note"]}

    items_text = _jsonl(items)
    sample = {
        "frozen_at": FROZEN_AT,
        "seed": SEED,
        "candidates": "gold/candidates.json",
        "source_corpus": "references/activation_deck.json（1220 张卡）",
        "n": len(items),
        "positive": sum(1 for x in prov.values() if x["should_correct"]),
        "negative": sum(1 for x in prov.values() if not x["should_correct"]),
        "strata": {t: PER_TYPE for t in TYPES},
        "shuffled": True,
        "items_sha256": hashlib.sha256(items_text.encode("utf-8")).hexdigest(),
        "ids": [x["id"] for x in items],
    }
    return {
        ITEMS: items_text,
        PROVENANCE: json.dumps(prov, ensure_ascii=False, indent=1) + "\n",
        SAMPLE_IDS: json.dumps(sample, ensure_ascii=False, indent=1) + "\n",
    }


def main():
    ap = argparse.ArgumentParser(description="分层抽样并冻结 100 条纠错评测样本")
    ap.add_argument("--check", action="store_true", help="只校验冻结文件与当前候选池/种子一致")
    a = ap.parse_args()
    out = build()
    if a.check:
        stale = [p.name for p, text in out.items()
                 if not p.is_file() or p.read_text(encoding="utf-8") != text]
        if stale:
            print("[stale] 抽样文件与候选池/种子不一致：" + ", ".join(stale) + "，跑 scripts/build_sample.py 重新生成")
            sys.exit(1)
        print(f"[ok] 样本冻结一致：{json.loads(out[SAMPLE_IDS])['n']} 条，seed={SEED}")
        return
    for p, text in out.items():
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print(f"已冻结 {json.loads(out[SAMPLE_IDS])['n']} 条 → gold/items.jsonl / sample_ids.json / provenance.json")


if __name__ == "__main__":
    main()
