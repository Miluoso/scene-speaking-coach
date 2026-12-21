#!/usr/bin/env python3
"""在 100 条仲裁金标上评测纠错决策层：precision / recall / F0.5（bootstrap 95% CI）。

用法：
  python3 scripts/evaluate_corrector.py           # 写 results/metrics.json
  python3 scripts/evaluate_corrector.py --check   # 校验结果与当前金标/规则一致
  python3 scripts/evaluate_corrector.py --json    # 只打印指标

口径（CoNLL-2014 风格，precision 权重是 recall 的 2 倍）：
- 正类 = 该纠；TP = 系统判该纠且金标该纠；FP = 金标不该纠但系统判该纠；
  FN = 金标该纠但系统没判；
- F0.5 = (1 + 0.25) · P · R / (0.25 · P + R)；
- 95% CI：对 100 条样本做 1000 次有放回重抽样（固定种子），取 2.5% / 97.5% 分位数；
- 被测对象：scripts/correction_gate.py（correction.md 判断口径的规则参考基线）。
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
ITEMS = GOLD / "items.jsonl"
GOLD_LABELS = GOLD / "adjudicated.jsonl"
OUT = RESULTS / "metrics.json"

TYPES = ("ArtOrDet", "Nn_SVA", "Prep", "Wci", "Wform", "R")
BOOT = 1000
SEED = 20261221
BETA2 = 0.25

sys.path.insert(0, str(ROOT / "scripts"))
import correction_gate as gate  # noqa: E402


def load_jsonl(path: Path) -> list:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def prf(tp: int, fp: int, fn: int):
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / (tp + fn) if (tp + fn) else None
    if precision is None or recall is None:
        f05 = 0.0 if not recall else None
    else:
        f05 = (1 + BETA2) * precision * recall / (BETA2 * precision + recall) if (BETA2 * precision + recall) else 0.0
    return precision, recall, f05


def percentile(sorted_vals, q):
    if not sorted_vals:
        return None
    k = (len(sorted_vals) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(sorted_vals) - 1)
    frac = k - lo
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * frac


def bootstrap_ci(pairs, boot: int = BOOT, seed: int = SEED):
    """pairs: [(gold_pos: bool, pred_pos: bool)]；返回 P/R/F0.5/accuracy 的 95% CI。"""
    rng = random.Random(seed)
    n = len(pairs)
    ps, rs, fs, accs = [], [], [], []
    for _ in range(boot):
        idx = [rng.randrange(n) for _ in range(n)]
        tp = fp = fn = tn = 0
        for i in idx:
            g, p = pairs[i]
            if p and g:
                tp += 1
            elif p and not g:
                fp += 1
            elif (not p) and g:
                fn += 1
            else:
                tn += 1
        p_, r_, f_ = prf(tp, fp, fn)
        if p_ is not None:
            ps.append(p_)
        if r_ is not None:
            rs.append(r_)
        if f_ is not None:
            fs.append(f_)
        accs.append((tp + tn) / n)
    ci = {}
    for name, vals in (("precision", ps), ("recall", rs), ("f0_5", fs), ("accuracy", accs)):
        vals = sorted(vals)
        ci[name] = [round(percentile(vals, 0.025), 4), round(percentile(vals, 0.975), 4)]
    return ci


def evaluate(items: list, gold_rows: list) -> dict:
    gmap = {r["id"]: r for r in gold_rows}
    imap = {r["id"]: r for r in items}
    ids = [r["id"] for r in items]
    tp = fp = fn = tn = 0
    pairs = []
    fns, fps, mismatches = [], [], []
    by_type = {t: {"gold": 0, "detected": 0, "type_correct": 0} for t in TYPES}
    preds = {}
    for i in ids:
        u = imap[i]["utterance"]
        g = gmap[i]
        res = gate.judge(u)
        pred = bool(res["should_correct"])
        preds[i] = {"should_correct": pred, "error_type": res["category"]}
        gpos = bool(g["should_correct"])
        pairs.append((gpos, pred))
        if gpos:
            by_type[g["error_type"]]["gold"] += 1
        if pred and gpos:
            tp += 1
            by_type[g["error_type"]]["detected"] += 1
            if res["category"] == g["error_type"]:
                by_type[g["error_type"]]["type_correct"] += 1
            else:
                mismatches.append({"id": i, "utterance": u, "gold_type": g["error_type"],
                                   "predicted_type": res["category"], "rule": res["rule"]})
        elif pred and not gpos:
            fp += 1
            fps.append({"id": i, "utterance": u, "rule": res["rule"], "matched": res["match"],
                        "predicted_type": res["category"]})
        elif (not pred) and gpos:
            fn += 1
            fns.append({"id": i, "utterance": u, "gold_type": g["error_type"]})
        else:
            tn += 1

    precision, recall, f05 = prf(tp, fp, fn)
    n = len(ids)
    gold_pos = sum(1 for i in ids if gmap[i]["should_correct"])
    ci = bootstrap_ci(pairs)
    return {
        "dataset": {"items": "gold/items.jsonl", "gold": "gold/adjudicated.jsonl", "n": n,
                    "gold_correct": gold_pos, "gold_ignore": n - gold_pos},
        "system": "scripts/correction_gate.py（规则参考基线）",
        "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
        "metrics": {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f0_5": round(f05, 4),
            "accuracy": round((tp + tn) / n, 4),
            "ci95": ci,
        },
        "by_type": {
            t: {"gold": by_type[t]["gold"], "detected": by_type[t]["detected"],
                "recall": round(by_type[t]["detected"] / by_type[t]["gold"], 4) if by_type[t]["gold"] else None,
                "type_correct": by_type[t]["type_correct"]}
            for t in TYPES
        },
        "baselines": {
            "always_correct": {"precision": round(gold_pos / n, 4), "recall": 1.0,
                               "f0_5": round((1 + BETA2) * (gold_pos / n) * 1.0 /
                                             (BETA2 * (gold_pos / n) + 1.0), 4)},
            "always_ignore": {"precision": None, "recall": 0.0, "f0_5": 0.0},
        },
        "false_negatives": fns,
        "false_positives": fps,
        "category_mismatches": mismatches,
    }


def main():
    ap = argparse.ArgumentParser(description="在 100 条仲裁金标上评测纠错决策层（P/R/F0.5 + bootstrap CI）")
    ap.add_argument("--check", action="store_true", help="校验 results/metrics.json 与当前金标/规则一致")
    ap.add_argument("--json", action="store_true", help="只打印指标 JSON")
    a = ap.parse_args()
    rep = evaluate(load_jsonl(ITEMS), load_jsonl(GOLD_LABELS))
    text = json.dumps(rep, ensure_ascii=False, indent=1) + "\n"
    if a.json:
        print(json.dumps(rep["metrics"], ensure_ascii=False, indent=1))
        return
    if a.check:
        if not OUT.is_file() or OUT.read_text(encoding="utf-8") != text:
            print("[stale] results/metrics.json 与当前金标/规则不一致，跑 scripts/evaluate_corrector.py")
            sys.exit(1)
        m = rep["metrics"]
        print(f"[ok] 指标一致：P={m['precision']} R={m['recall']} F0.5={m['f0_5']} "
              f"TP={rep['confusion']['tp']} FP={rep['confusion']['fp']} FN={rep['confusion']['fn']}")
        return
    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    m = rep["metrics"]
    print(f"已生成 results/metrics.json：P={m['precision']} R={m['recall']} F0.5={m['f0_5']} "
          f"TP={rep['confusion']['tp']} FP={rep['confusion']['fp']} FN={rep['confusion']['fn']} TN={rep['confusion']['tn']}")


if __name__ == "__main__":
    main()
