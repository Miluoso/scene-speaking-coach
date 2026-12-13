#!/usr/bin/env python3
"""把第三方题库原始文件整理成仓库内的 Part 3 抽题数据。

输入：--raw 原始题库 JSON（结构 {"meta":..., "topics":{topic:{scene,questions:[{q,direction,frames}]}}}）
输出：references/part3-questions.json（每条加 tier 字段）与 references/part3-topics-index.json

做三件事：
1. 按提问形式给每题打 tier：part3（抽象/社会性讨论）、part1（个人化事实提问）、unsure（无法判定）。
   来源题库把个人化提问也一并收在话题下，直接当 Part 3 抽会抽到 "Do you have a lot of furniture?" 这类题。
2. 修正少量录入错误（拼写、缺空格），不改变语义；修正规则列在 TYPO_FIX，可逐条核对。
3. 从题目重新统计话题 → 场景 + 题量，生成索引，避免索引与题库不同步。

版权：来源仓库无 LICENSE，本仓库只保留题目文本与中文方向标签，不含其英文回答、地道表达与译文。
"""
import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent

# 抽象讨论型提问 → Part 3
PART3_PAT = re.compile(
    r"(why do you think|do you think|in your opinion|what role|should\s|how has|how have"
    r"|in the future|is it important|what are (the|some) (advantages|disadvantages|benefits|drawbacks|reasons)"
    r"|(advantages?|disadvantages?|benefits?|drawbacks?)\b"
    r"|why (do|does|are|is|did)\b"
    r"|how (can|do) (governments?|people|society)|what impact|what effect|compare"
    r"|difference between|do people|are people|has .* changed)",
    re.I,
)
# 个人化事实提问 → Part 1
PART1_PAT = re.compile(
    r"^(do|did|does|have|has|are|is|was|were|can|could|would|will|what kind of|what sort of"
    r"|what type of|how often|how long|where|who|when|which)\b",
    re.I,
)

TYPO_FIX = {
    "a lof of": "a lot of",
    "lof of": "lot of",
    "  ": " ",
}


def fix_text(s: str, stats=None) -> str:
    for bad, good in TYPO_FIX.items():
        s = s.replace(bad, good)
    s = re.sub(r"\s+([?.!,])", r"\1", s).strip()
    # 来源里少量题面在问句后跟了一句答者评论（如 "...? I don't think so."），只保留问句。
    # 只处理形如 "Xxx yyy." 的陈述句尾巴，括号收尾（"...(Does it help?)"）不动。
    idx = s.rfind("?")
    if idx != -1:
        tail = s[idx + 1:].strip()
        if tail and len(tail) <= 80 and re.fullmatch(r"[A-Z][^()]*[.!]?", tail):
            s = s[: idx + 1]
            if stats is not None:
                stats["trimmed"] = stats.get("trimmed", 0) + 1
    return s.strip()


def tier_of(q: str) -> str:
    if PART3_PAT.search(q):
        return "part3"
    if PART1_PAT.search(q):
        return "part1"
    return "unsure"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True, help="原始题库 JSON 路径")
    ap.add_argument("--out", default=str(HERE / "references" / "part3-questions.json"))
    ap.add_argument("--index-out", default=str(HERE / "references" / "part3-topics-index.json"))
    a = ap.parse_args()

    raw = json.loads(Path(a.raw).read_text(encoding="utf-8"))
    topics = raw.get("topics", {})
    stats = {"topics": 0, "questions": 0, "by_tier": {}, "fixed": 0, "trimmed": 0}
    out_topics = {}
    index = {}

    for topic, body in topics.items():
        scene = body.get("scene", "cambridge_part3")
        qs = []
        for item in body.get("questions", []):
            text = str(item.get("q", "")).strip()
            if not text:
                continue
            fixed = fix_text(text, stats)
            if fixed != text:
                stats["fixed"] += 1
            tier = tier_of(fixed)
            stats["by_tier"][tier] = stats["by_tier"].get(tier, 0) + 1
            stats["questions"] += 1
            qs.append({
                "q": fixed,
                "tier": tier,
                "direction": item.get("direction", ""),
                "frames": item.get("frames", []),
            })
        if not qs:
            continue
        stats["topics"] += 1
        out_topics[topic] = {"scene": scene, "questions": qs}
        index[topic] = {"scene": scene, "n": len(qs)}

    meta = {
        "version": "1.1",
        "source": raw.get("meta", {}).get("source", ""),
        "source_license": "来源仓库无 LICENSE 文件；本文件只保留题目文本与中文方向标签，不含其英文回答与地道表达",
        "note": "tier 由提问形式判定：part3 为抽象/社会性讨论，part1 为个人化事实提问，unsure 无法判定。"
                "draw_part3.py 默认只抽 part3。",
        "typo_fix": {k: v for k, v in TYPO_FIX.items() if k.strip()},
        "stats": stats,
    }

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"meta": meta, "topics": out_topics}, ensure_ascii=False, indent=1))
    with open(a.index_out, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(index, ensure_ascii=False, indent=1))

    print("题目:", out, "| 索引:", a.index_out)
    print("topics", stats["topics"], "questions", stats["questions"], "by_tier", stats["by_tier"], "fixed", stats["fixed"])


if __name__ == "__main__":
    main()
