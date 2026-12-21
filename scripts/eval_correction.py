#!/usr/bin/env python3
"""在 100 条人工标注集上评测纠错决策层，产出 precision / recall / F1 报告。

用法：
  python3 scripts/eval_correction.py            # 重新生成 eval/correction_report.{json,md}
  python3 scripts/eval_correction.py --check    # 只校验现有报告是否与当前规则/数据一致
  python3 scripts/eval_correction.py --json     # 只打印指标 JSON

口径：
- 正类 = 「应该纠」（系统判 should_correct 且金标 correct 记 TP）；
- 误报 FP = 金标 ignore 但系统判该纠；漏报 FN = 金标 correct 但系统没判该纠；
- precision / recall 附 Wilson 95% 置信区间；
- 同时给出「全纠」「全不纠」两个平凡基线的数值作对照。
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
GOLD = HERE / "eval" / "correction_gold.json"
REPORT_JSON = HERE / "eval" / "correction_report.json"
REPORT_MD = HERE / "eval" / "correction_report.md"

sys.path.insert(0, str(HERE / "scripts"))
import correction_gate as gate  # noqa: E402


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return [round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)]


def evaluate(items):
    tp = fp = fn = tn = 0
    by_cat = {}
    fps, fns, mismatches = [], [], []
    for it in items:
        res = gate.judge(it["utterance"], it.get("context", "casual"))
        pred = bool(res["should_correct"])
        gold_pos = it["gold_decision"] == "correct"
        if gold_pos:
            c = by_cat.setdefault(it["gold_category"], {"gold": 0, "flagged": 0, "category_correct": 0})
            c["gold"] += 1
        if pred and gold_pos:
            tp += 1
            by_cat[it["gold_category"]]["flagged"] += 1
            if res["category"] == it["gold_category"]:
                by_cat[it["gold_category"]]["category_correct"] += 1
            else:
                mismatches.append({"id": it["id"], "utterance": it["utterance"],
                                   "gold_category": it["gold_category"],
                                   "predicted_category": res["category"], "rule": res["rule"]})
        elif pred and not gold_pos:
            fp += 1
            fps.append({"id": it["id"], "utterance": it["utterance"],
                        "rule": res["rule"], "category": res["category"], "match": res["match"]})
        elif (not pred) and gold_pos:
            fn += 1
            fns.append({"id": it["id"], "utterance": it["utterance"],
                        "gold_category": it["gold_category"]})
        else:
            tn += 1

    n = len(items)
    precision = round(tp / (tp + fp), 4) if (tp + fp) else None
    recall = round(tp / (tp + fn), 4) if (tp + fn) else None
    f1 = (round(2 * precision * recall / (precision + recall), 4)
          if precision and recall else 0.0)
    accuracy = round((tp + tn) / n, 4) if n else 0.0

    gold_pos_n = sum(1 for x in items if x["gold_decision"] == "correct")
    always_correct = {
        "precision": round(gold_pos_n / n, 4) if n else None,
        "recall": 1.0 if n else None,
        "f1": round(2 * (gold_pos_n / n) * 1.0 / ((gold_pos_n / n) + 1.0), 4) if n else 0.0,
    }

    return {
        "dataset": {
            "file": "eval/correction_gold.json",
            "items": n,
            "gold_correct": gold_pos_n,
            "gold_ignore": n - gold_pos_n,
            "contexts": {c: sum(1 for x in items if x.get("context") == c)
                         for c in sorted({x.get("context") for x in items})},
            "categories": {k: by_cat[k]["gold"] for k in gate.CATEGORIES if k in by_cat},
        },
        "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
        "metrics": {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "accuracy": accuracy,
            "precision_ci95": wilson(tp, tp + fp),
            "recall_ci95": wilson(tp, tp + fn),
        },
        "by_category": {
            k: {
                "gold": by_cat[k]["gold"],
                "flagged": by_cat[k]["flagged"],
                "recall": round(by_cat[k]["flagged"] / by_cat[k]["gold"], 4),
                "category_correct": by_cat[k]["category_correct"],
            }
            for k in gate.CATEGORIES if k in by_cat
        },
        "baselines": {"always_correct": always_correct, "always_ignore": {"precision": None, "recall": 0.0, "f1": 0.0}},
        "false_negatives": fns,
        "false_positives": fps,
        "category_mismatches": mismatches,
    }


def pct(x):
    return "—" if x is None else f"{100 * x:.1f}%"


def render_md(rep):
    m, c, d = rep["metrics"], rep["confusion"], rep["dataset"]
    lines = [
        "# 纠错决策评测报告（100 条人工标注集）",
        "",
        f"数据：`{d['file']}`，{d['items']} 条（应纠 {d['gold_correct']} / 不纠 {d['gold_ignore']}；"
        f"场景 casual {d['contexts'].get('casual', 0)} / formal {d['contexts'].get('formal', 0)}）。",
        "被测对象：`scripts/correction_gate.py`（correction.md「只纠影响理解或学习目标的错误」的规则参考实现）。",
        "正类 = 应纠。报告由 `scripts/eval_correction.py` 生成，`--check` 校验与当前规则/数据一致。",
        "",
        "## 指标",
        "",
        "| 指标 | 数值 | 95% CI（Wilson） |",
        "|---|---|---|",
        f"| precision | {pct(m['precision'])} | {pct(m['precision_ci95'][0])} – {pct(m['precision_ci95'][1])} |",
        f"| recall | {pct(m['recall'])} | {pct(m['recall_ci95'][0])} – {pct(m['recall_ci95'][1])} |",
        f"| F1 | {m['f1']:.3f} | — |",
        f"| accuracy | {pct(m['accuracy'])} | — |",
        "",
        f"混淆矩阵：TP {c['tp']} / FP {c['fp']} / FN {c['fn']} / TN {c['tn']}。",
        "",
        "## 平凡基线对照",
        "",
        "| 策略 | precision | recall | F1 |",
        "|---|---|---|---|",
        f"| 全部纠 | {pct(rep['baselines']['always_correct']['precision'])} | {pct(rep['baselines']['always_correct']['recall'])} | "
        f"{rep['baselines']['always_correct']['f1']:.3f} |",
        f"| 全部不纠 | — | {pct(rep['baselines']['always_ignore']['recall'])} | 0.000 |",
        f"| 规则决策层 | {pct(m['precision'])} | {pct(m['recall'])} | {m['f1']:.3f} |",
        "",
        "## 分类别召回",
        "",
        "| 类别 | 金标条数 | 规则命中 | 类别召回 | 类别判对（TP 中） |",
        "|---|---|---|---|---|",
    ]
    for cat in gate.CATEGORIES:
        if cat in rep["by_category"]:
            b = rep["by_category"][cat]
            lines.append(f"| {cat} | {b['gold']} | {b['flagged']} | {pct(b['recall'])} | {b['category_correct']}/{b['flagged']} |")
    lines += ["", "## 漏报（FN）", ""]
    if rep["false_negatives"]:
        lines += ["| ID | 句子 | 金标类别 |", "|---|---|---|"]
        for x in rep["false_negatives"]:
            lines.append(f"| {x['id']} | {x['utterance']} | {x['gold_category']} |")
    else:
        lines.append("无。")
    lines += ["", "## 误报（FP）", ""]
    if rep["false_positives"]:
        lines += ["| ID | 句子 | 命中规则 | 命中片段 |", "|---|---|---|---|"]
        for x in rep["false_positives"]:
            lines.append(f"| {x['id']} | {x['utterance']} | {x['rule']} | {x['match']} |")
    else:
        lines.append("无。")
    lines += ["", "## 类别不符（TP 中预测类别与金标不同）", ""]
    if rep["category_mismatches"]:
        lines += ["| ID | 句子 | 金标类别 | 预测类别 | 命中规则 |", "|---|---|---|---|---|"]
        for x in rep["category_mismatches"]:
            lines.append(f"| {x['id']} | {x['utterance']} | {x['gold_category']} | {x['predicted_category']} | {x['rule']} |")
    else:
        lines.append("无。")
    lines += [
        "",
        "## 口径与局限",
        "",
        "- 标注：单标注者（AI 按 `references/correction.md` 的三层错误与「不纠的情况」逐条标注），无第二标注者一致性数据（Cohen's kappa 待补）；金标与句子均为构造样本，不是真实用户转写。",
        "- 被测：规则决策层是 correction.md 判断口径的可执行基线，不调用模型；规则词表决定其召回上限，FN 集中在未入词表的隐含错误（冠词特指、prefer A to B、过去时背景混用、-ed/-ing 形容词）。",
        "- 用途：换用 LLM 判错时可直接在同一份金标上跑同一套评测脚本，得到可比的 precision / recall；本基线作为回归对照。",
        "",
    ]
    return "\n".join(lines)


def render(rep):
    return json.dumps(rep, ensure_ascii=False, indent=1) + "\n", render_md(rep)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只校验报告与当前规则/数据一致")
    ap.add_argument("--json", action="store_true", help="只打印指标 JSON")
    a = ap.parse_args()

    items = json.loads(GOLD.read_text(encoding="utf-8"))
    rep = evaluate(items)
    js, md = render(rep)

    if a.json:
        print(json.dumps(rep["metrics"], ensure_ascii=False, indent=1))
        return

    if a.check:
        stale = []
        if not REPORT_JSON.is_file() or REPORT_JSON.read_text(encoding="utf-8") != js:
            stale.append(REPORT_JSON.name)
        if not REPORT_MD.is_file() or REPORT_MD.read_text(encoding="utf-8") != md:
            stale.append(REPORT_MD.name)
        if stale:
            print("[stale] 纠错评测报告过期：" + ", ".join(stale) + "，跑 scripts/eval_correction.py 重新生成")
            sys.exit(1)
        print(f"[ok] 纠错评测报告一致：{rep['dataset']['items']} 条，P={pct(rep['metrics']['precision'])} "
              f"R={pct(rep['metrics']['recall'])} F1={rep['metrics']['f1']:.3f}")
        return

    with open(REPORT_JSON, "w", encoding="utf-8", newline="\n") as f:
        f.write(js)
    with open(REPORT_MD, "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    print(f"已生成 {REPORT_MD.relative_to(HERE)}：{rep['dataset']['items']} 条，"
          f"P={pct(rep['metrics']['precision'])} R={pct(rep['metrics']['recall'])} F1={rep['metrics']['f1']:.3f} "
          f"(TP {rep['confusion']['tp']} / FP {rep['confusion']['fp']} / FN {rep['confusion']['fn']} / TN {rep['confusion']['tn']})")


if __name__ == "__main__":
    main()
