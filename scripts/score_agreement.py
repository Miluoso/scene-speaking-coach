#!/usr/bin/env python3
"""标注一致性：Cohen's κ（二分类 should_correct）+ 逐类一致率 + 分歧清单。

用法：
  python3 scripts/score_agreement.py           # 写 results/agreement.json
  python3 scripts/score_agreement.py --check   # 校验结果与当前 A/B 标注一致

口径：
- 二分类：should_correct（该不该纠）；κ = (Po − Pe) / (1 − Pe)，附 1000 次 bootstrap 95% CI。
- 阈值解释沿用 Landis & Koch (1977)：<0 低于随机；0.01–0.20 轻微；0.21–0.40 一般；
  0.41–0.60 中等；0.61–0.80 较高；0.81–1.00 几乎完全一致。κ 只作追查分歧的线索，不作闸门。
- 逐类一致率：在 A 判为某类的条目上，B 是否也判「该纠」；并统计 A/B 均判该纠时的类别吻合。
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GOLD = ROOT / "gold"
RESULTS = ROOT / "results"
A_PATH = GOLD / "annotations_A.jsonl"
B_PATH = GOLD / "annotations_B.jsonl"
OUT = RESULTS / "agreement.json"

TYPES = ("ArtOrDet", "Nn_SVA", "Prep", "Wci", "Wform", "R")
BOOT = 1000
SEED = 20261221


def load_jsonl(path: Path) -> list:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def cohen_kappa(a: list, b: list) -> float:
    """二分类 Cohen's κ；pe=1（两人都恒定同一类）时无定义返回 0.0。"""
    n = len(a)
    if n == 0:
        return 0.0
    a1, b1 = sum(a), sum(b)
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    pe = (a1 * b1 + (n - a1) * (n - b1)) / (n * n)
    if pe == 1.0:
        return 0.0
    return (po - pe) / (1 - pe)


def bootstrap_kappa(a: list, b: list, boot: int = BOOT, seed: int = SEED) -> list:
    rng = random.Random(seed)
    n = len(a)
    vals = []
    for _ in range(boot):
        idx = [rng.randrange(n) for _ in range(n)]
        vals.append(cohen_kappa([a[i] for i in idx], [b[i] for i in idx]))
    vals.sort()
    lo = vals[int(0.025 * (boot - 1))]
    hi = vals[int(0.975 * (boot - 1))]
    return [round(lo, 4), round(hi, 4)]


def interpret(k: float) -> str:
    if k < 0:
        return "低于随机（Landis & Koch）"
    if k <= 0.20:
        return "轻微（Landis & Koch）"
    if k <= 0.40:
        return "一般（Landis & Koch）"
    if k <= 0.60:
        return "中等（Landis & Koch）"
    if k <= 0.80:
        return "较高（Landis & Koch）"
    return "几乎完全一致（Landis & Koch）"


def evaluate(a_rows: list, b_rows: list) -> dict:
    a = {r["id"]: r for r in a_rows}
    b = {r["id"]: r for r in b_rows}
    ids = [r["id"] for r in a_rows]
    if set(ids) != set(b):
        raise ValueError("A/B 标注的 id 集合不一致")
    av = [1 if a[i]["should_correct"] else 0 for i in ids]
    bv = [1 if b[i]["should_correct"] else 0 for i in ids]
    n = len(ids)
    both1 = sum(1 for x, y in zip(av, bv) if x == 1 and y == 1)
    both0 = sum(1 for x, y in zip(av, bv) if x == 0 and y == 0)
    a_only = sum(1 for x, y in zip(av, bv) if x == 1 and y == 0)
    b_only = sum(1 for x, y in zip(av, bv) if x == 0 and y == 1)
    po = (both1 + both0) / n if n else 0.0
    k = cohen_kappa(av, bv)

    by_type = {}
    for t in TYPES:
        tids = [i for i in ids if a[i]["should_correct"] and a[i]["error_type"] == t]
        if not tids:
            continue
        agree = sum(1 for i in tids if b[i]["should_correct"])
        type_match = sum(1 for i in tids if b[i]["should_correct"] and b[i]["error_type"] == t)
        by_type[t] = {"a_positive": len(tids), "b_also_positive": agree,
                      "decision_agreement": round(agree / len(tids), 4),
                      "type_match": type_match}

    disagreements = []
    type_mismatches = []
    for i in ids:
        if bool(a[i]["should_correct"]) != bool(b[i]["should_correct"]):
            disagreements.append({"id": i, "a_should_correct": a[i]["should_correct"],
                                  "a_error_type": a[i]["error_type"],
                                  "b_should_correct": b[i]["should_correct"],
                                  "b_error_type": b[i]["error_type"]})
        elif a[i]["should_correct"] and b[i]["should_correct"] and a[i]["error_type"] != b[i]["error_type"]:
            type_mismatches.append({"id": i, "a_error_type": a[i]["error_type"],
                                    "b_error_type": b[i]["error_type"]})
    return {
        "n": n,
        "binary": {
            "both_should_correct": both1,
            "both_ignore": both0,
            "a_only": a_only,
            "b_only": b_only,
            "observed_agreement": round(po, 4),
            "cohen_kappa": round(k, 4),
            "kappa_ci95": bootstrap_kappa(av, bv),
            "interpretation": interpret(k),
        },
        "by_type": by_type,
        "disagreements": disagreements,
        "type_mismatches": type_mismatches,
        "label_counts_a": dict(Counter(r["error_type"] or "ignore" for r in a_rows)),
        "label_counts_b": dict(Counter(r["error_type"] or "ignore" for r in b_rows)),
    }


def main():
    ap = argparse.ArgumentParser(description="计算 A/B 标注的 Cohen's κ 与逐类一致率")
    ap.add_argument("--check", action="store_true", help="校验 results/agreement.json 与当前标注一致")
    a = ap.parse_args()
    rep = evaluate(load_jsonl(A_PATH), load_jsonl(B_PATH))
    text = json.dumps(rep, ensure_ascii=False, indent=1) + "\n"
    if a.check:
        if not OUT.is_file() or OUT.read_text(encoding="utf-8") != text:
            print("[stale] results/agreement.json 与当前标注不一致，跑 scripts/score_agreement.py")
            sys.exit(1)
        b = rep["binary"]
        print(f"[ok] 一致性一致：n={rep['n']} κ={b['cohen_kappa']} CI={b['kappa_ci95']} 分歧 {len(rep['disagreements'])} 条")
        return
    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    b = rep["binary"]
    print(f"已生成 results/agreement.json：n={rep['n']} κ={b['cohen_kappa']} CI={b['kappa_ci95']} "
          f"一致率={b['observed_agreement']} 分歧 {len(rep['disagreements'])} 条")


if __name__ == "__main__":
    main()
