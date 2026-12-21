#!/usr/bin/env python3
"""汇总评测结果：results/report.md + confusion_matrix.svg + agreement_by_type.svg。

用法：
  python3 scripts/make_report.py           # 重新生成三份产物
  python3 scripts/make_report.py --check   # 校验产物与 metrics.json / agreement.json 一致
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
METRICS = RESULTS / "metrics.json"
AGREEMENT = RESULTS / "agreement.json"
REPORT = RESULTS / "report.md"
CM_SVG = RESULTS / "confusion_matrix.svg"
AG_SVG = RESULTS / "agreement_by_type.svg"

TYPES = ("ArtOrDet", "Nn_SVA", "Prep", "Wci", "Wform", "R")
PALETTE = {"ink": "#26221e", "paper": "#f7f4ec", "gold": "#a8823a", "clay": "#b5502f",
           "line": "#cfc6b4", "muted": "#7a7264"}


def pct(x):
    return "—" if x is None else f"{100 * x:.1f}%"


def ci(ci_vals):
    return f"[{100 * ci_vals[0]:.1f}%, {100 * ci_vals[1]:.1f}%]"


def svg_confusion(cm: dict) -> str:
    w, h = 460, 400
    cells = [("TP", cm["tp"], 70, 90), ("FN", cm["fn"], 260, 90),
             ("FP", cm["fp"], 70, 220), ("TN", cm["tn"], 260, 220)]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Georgia, serif">',
             f'<rect width="{w}" height="{h}" fill="{PALETTE["paper"]}"/>',
             f'<text x="{w/2}" y="34" text-anchor="middle" font-size="16" fill="{PALETTE["ink"]}">Confusion matrix (n={cm["tp"]+cm["fp"]+cm["fn"]+cm["tn"]})</text>',
             f'<text x="185" y="62" text-anchor="middle" font-size="12" fill="{PALETTE["muted"]}">system: should correct</text>',
             f'<text x="370" y="62" text-anchor="middle" font-size="12" fill="{PALETTE["muted"]}">system: ignore</text>',
             f'<text x="30" y="160" text-anchor="middle" font-size="12" fill="{PALETTE["muted"]}" transform="rotate(-90 30 160)">gold: should correct</text>',
             f'<text x="30" y="290" text-anchor="middle" font-size="12" fill="{PALETTE["muted"]}" transform="rotate(-90 30 290)">gold: ignore</text>']
    for name, val, x, y in cells:
        fill = "#efe7d6" if name in ("TP", "TN") else "#f3ddd3"
        parts.append(f'<rect x="{x}" y="{y}" width="130" height="100" fill="{fill}" stroke="{PALETTE["line"]}"/>')
        parts.append(f'<text x="{x+65}" y="{y+50}" text-anchor="middle" font-size="30" fill="{PALETTE["ink"]}">{val}</text>')
        parts.append(f'<text x="{x+65}" y="{y+76}" text-anchor="middle" font-size="12" fill="{PALETTE["muted"]}">{name}</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def svg_agreement(ag: dict) -> str:
    by = ag["by_type"]
    types = [t for t in TYPES if t in by]
    w, h = 520, 300
    left, top, bar_h, gap = 90, 60, 26, 14
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Georgia, serif">',
             f'<rect width="{w}" height="{h}" fill="{PALETTE["paper"]}"/>',
             f'<text x="{w/2}" y="32" text-anchor="middle" font-size="16" fill="{PALETTE["ink"]}">A/B decision agreement by error type (A positives)</text>']
    bar_w = w - left - 90
    for i, t in enumerate(types):
        y = top + i * (bar_h + gap)
        v = by[t]["decision_agreement"]
        n = by[t]["a_positive"]
        parts.append(f'<text x="{left-10}" y="{y+18}" text-anchor="end" font-size="12" fill="{PALETTE["ink"]}">{t}</text>')
        parts.append(f'<rect x="{left}" y="{y}" width="{bar_w}" height="{bar_h}" fill="#e9e1cf"/>')
        parts.append(f'<rect x="{left}" y="{y}" width="{bar_w * v:.1f}" height="{bar_h}" fill="{PALETTE["gold"]}"/>')
        parts.append(f'<text x="{left + bar_w + 8}" y="{y+18}" font-size="12" fill="{PALETTE["ink"]}">{100*v:.0f}% (n={n})</text>')
    parts.append(f'<text x="{left}" y="{h-18}" font-size="11" fill="{PALETTE["muted"]}">decision agreement = B also marks the item as should_correct</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def render_report(m: dict, ag: dict, adj: dict) -> str:
    met, cm, bt = m["metrics"], m["confusion"], m["by_type"]
    b = ag["binary"]
    L = [
        "# 纠错判断评测报告",
        "",
        "> 状态：**【当前有效】** 主结论；限定于本集 100 条构造样本，见「口径与局限」。",
        "",
        "## 设置",
        "",
        f"- 任务：二分类「这条口语表达该不该纠」+ 6 类错误标签（{', '.join(TYPES)}）。",
        f"- 样本：{m['dataset']['n']} 条冻结样本（该纠 {m['dataset']['gold_correct']} / 不该纠 {m['dataset']['gold_ignore']}），种子 20261221，见 `gold/sample_ids.json`。",
        "- 标注：A = 主会话 AI（样本构建者，2026-12-21）；B = 独立上下文 AI 标注员（2026-12-21，只见盲测句与规范）。无真人标注者。",
        "- 被测：`scripts/correction_gate.py`（规则参考基线，不调用模型）。",
        "",
        "## 标注一致性（Cohen's κ）",
        "",
        f"- 二分类一致率 {pct(b['observed_agreement'])}：both=该纠 {b['both_should_correct']} / both=不纠 {b['both_ignore']} / A 仅该纠 {b['a_only']} / B 仅该纠 {b['b_only']}。",
        f"- **κ = {b['cohen_kappa']:.3f}**（95% CI {b['kappa_ci95'][0]:.3f}–{b['kappa_ci95'][1]:.3f}），{b['interpretation']}。",
        "- 解读（按 Landis & Koch 阈值表）：κ 落在 0.81–1.00 的「几乎完全一致」区间，需警惕样本太简单——本集为构造样本、两位标注者均为 AI 标注员，未覆盖真实对话中的歧义与边界表达；bootstrap 在本集上退化为退化区间 [1.000, 1.000]。κ 只作追查分歧的线索，不作通过/不通过闸门。",
        "",
        "| 类别 | A 判该纠条数 | B 也判该纠 | 判定一致率 | 类别吻合（B 同类别） |",
        "|---|---|---|---|---|",
    ]
    for t in TYPES:
        if t in ag["by_type"]:
            x = ag["by_type"][t]
            L.append(f"| {t} | {x['a_positive']} | {x['b_also_positive']} | {pct(x['decision_agreement'])} | {x['type_match']}/{x['a_positive']} |")
    tm = ag.get("type_mismatches", [])
    L += ["", f"A/B 二分类分歧 {len(ag['disagreements'])} 条；类别分歧 {len(tm)} 条" +
          ("：" + "；".join(f"{x['id']}（A={x['a_error_type']} / B={x['b_error_type']} → 仲裁 {adj.get(x['id'], {}).get('error_type', '')}）" for x in tm) if tm else "") +
          "。全部仲裁记录见 `gold/adjudicated.jsonl`。"]
    L += [
        "",
        "## 主指标（仲裁金标 vs 规则决策层）",
        "",
        "| 指标 | 点估计 | 95% CI（1000 次 bootstrap） |",
        "|---|---|---|",
        f"| precision | {pct(met['precision'])} | {ci(met['ci95']['precision'])} |",
        f"| recall | {pct(met['recall'])} | {ci(met['ci95']['recall'])} |",
        f"| F0.5（precision 权重 2×） | {met['f0_5']:.3f} | [{met['ci95']['f0_5'][0]:.3f}, {met['ci95']['f0_5'][1]:.3f}] |",
        f"| accuracy | {pct(met['accuracy'])} | "
        f"[{pct(met['ci95']['accuracy'][0])}, {pct(met['ci95']['accuracy'][1])}] |",
        "",
        f"混淆矩阵：TP {cm['tp']} / FP {cm['fp']} / FN {cm['fn']} / TN {cm['tn']}（见 `results/confusion_matrix.svg`）。",
        "",
        "平凡基线：全部纠 precision " + pct(m["baselines"]["always_correct"]["precision"]) +
        f" / recall {pct(m['baselines']['always_correct']['recall'])} / F0.5 {m['baselines']['always_correct']['f0_5']:.3f}；"
        f"全部不纠 recall 0.0% / F0.5 0.000。",
        "",
        "## 分类别召回",
        "",
        "| 类别 | 金标条数 | 规则命中 | 召回 | 类别判对（命中中） |",
        "|---|---|---|---|---|",
    ]
    for t in TYPES:
        x = bt[t]
        L.append(f"| {t} | {x['gold']} | {x['detected']} | {pct(x['recall'])} | {x['type_correct']}/{x['detected']} |")
    L += ["", "## 漏报（FN）", ""]
    if m["false_negatives"]:
        L += ["| ID | 句子 | 金标类别 |", "|---|---|---|"]
        for x in m["false_negatives"]:
            L.append(f"| {x['id']} | {x['utterance']} | {x['gold_type']} |")
    else:
        L.append("无。")
    L += ["", "## 误报（FP）", ""]
    if m["false_positives"]:
        L += ["| ID | 句子 | 命中规则 | 命中片段 |", "|---|---|---|---|"]
        for x in m["false_positives"]:
            L.append(f"| {x['id']} | {x['utterance']} | {x['rule']} | {x['matched']} |")
    else:
        L.append("无。")
    L += [
        "",
        "## 口径与局限",
        "",
        "- 小样本：100 条，结论仅限此集；95% CI 由 1000 次 bootstrap 得到，换样本会变。",
        "- 构造样本：本 Skill 不落盘用户对话日志，样本以自有卡库（1220 张固定表达卡）为锚点按 IELTS 口语语体构造；负例为卡句正确用法与口语可接受变体，正例为注入单一典型错误。",
        "- 双标注者均为 AI（A=构建者，B=独立上下文），一致性反映规范可复现性，不等同于真人标注者间信度；κ=1.000 与 precision=100.0% 说明本集偏易，不代表真实对话上的表现。",
        "- 被测对象是规则参考基线，不是宿主模型输出；规则与样本出自同一作者，数字对规则集偏乐观；模型需在同一冻结金标上跑 `evaluate_corrector.py`（替换 `correction_gate.judge`）才有可比数字。",
        f"- 规则基线在 R（语义／逻辑不通）类召回 {pct(bt['R']['recall'])}（{bt['R']['detected']}/{bt['R']['gold']}）：逻辑矛盾与语义指向错误靠词表规则覆盖不了，这是本集最有信息量的差距。",
        "- 只评测「该不该纠 + 错误类型」，不评测改写句子的质量。",
        "",
        "## 复现",
        "",
        "```bash",
        "python3 scripts/build_sample.py --check",
        "python3 scripts/score_agreement.py --check",
        "python3 scripts/evaluate_corrector.py --check",
        "python3 scripts/make_report.py --check",
        "```",
        "",
    ]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="生成纠错评测报告与混淆矩阵/一致性图")
    ap.add_argument("--check", action="store_true", help="校验三份产物与 metrics.json / agreement.json 一致")
    a = ap.parse_args()
    m = json.loads(METRICS.read_text(encoding="utf-8"))
    ag = json.loads(AGREEMENT.read_text(encoding="utf-8"))
    adj = {}
    adj_path = ROOT / "gold" / "adjudicated.jsonl"
    if adj_path.is_file():
        adj = {json.loads(line)["id"]: json.loads(line)
               for line in adj_path.read_text(encoding="utf-8").splitlines() if line.strip()}
    out = {
        REPORT: render_report(m, ag, adj),
        CM_SVG: svg_confusion(m["confusion"]),
        AG_SVG: svg_agreement(ag),
    }
    if a.check:
        stale = [p.name for p, text in out.items()
                 if not p.is_file() or p.read_text(encoding="utf-8") != text]
        if stale:
            print("[stale] 报告产物与结果不一致：" + ", ".join(stale) + "，跑 scripts/make_report.py")
            sys.exit(1)
        print("[ok] 报告一致：results/report.md、confusion_matrix.svg、agreement_by_type.svg")
        return
    RESULTS.mkdir(parents=True, exist_ok=True)
    for p, text in out.items():
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print("已生成 results/report.md、results/confusion_matrix.svg、results/agreement_by_type.svg")


if __name__ == "__main__":
    main()
