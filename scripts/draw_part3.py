#!/usr/bin/env python3
"""按话题抽雅思 Part 3 题，供 part3-drill 模式开场用。

用法：
  python3 draw_part3.py --random --n 1
  python3 draw_part3.py --topic technology --n 2
  python3 draw_part3.py --random --tier any --n 1     # 连个人化提问一起抽
  python3 draw_part3.py --list-topics

输出 JSON：题目 + 论证方向 + 论证套路标签 + 该方向在 references/part3-angle-framework.md 的章节名，
教练据此给 2–3 个中文角度提示，再用命中话题的 Word Atlas 搭配落到英文。
"""
import argparse
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
QUESTIONS = HERE / "references" / "part3-questions.json"
INDEX = HERE / "references" / "part3-topics-index.json"

# direction → part3-angle-framework.md 的章节
ANGLE_SECTION = {
    "利弊权衡": "利弊权衡（advantages / disadvantages / pros and cons）",
    "成因分析": "成因分析（why / reasons / causes）",
    "影响/机制": "影响 / 机制（how / impact / effect / change）",
    "重要性/责任": "重要性 / 责任（should / important / responsibility）",
    "对比差异": "对比差异（difference / compare / same or different）",
    "趋势预测": "趋势预测（future / will / in the future）",
    "立场陈述": "立场陈述（do you think / your opinion / your country）",
    "经历举例": "经历举例（have you ever / when did / describe / what kind）",
    "观点陈述": "立场陈述（do you think / your opinion / your country）",
}


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def draw(data, n, topic="", tier="part3", seed=None, topics_index=None):
    rng = random.Random(seed)
    topics = data["topics"]
    if topic:
        if topic not in topics:
            raise ValueError(f"未知话题 {topic}，可用：{', '.join(sorted(topics))[:300]}…")
        pool = [(topic, q) for q in topics[topic]["questions"]]
    else:
        pool = [(t, q) for t, body in topics.items() for q in body["questions"]]
    if tier != "any":
        pool = [(t, q) for t, q in pool if q.get("tier") == tier]
    if not pool:
        raise ValueError(f"话题 {topic} 下没有 tier={tier} 的题目，试试 --tier any")
    picks = rng.sample(pool, min(n, len(pool)))
    out = []
    for t, q in picks:
        direction = q.get("direction", "")
        meta = (topics_index or {}).get(t, {})
        atlas_topic = meta.get("atlas_topic", "")
        atlas_scene = meta.get("atlas_scene", "cambridge_part3")
        out.append({
            "topic": t,
            "scene": topics[t].get("scene", "cambridge_part3"),
            "question": q["q"],
            "tier": q.get("tier"),
            "direction": direction,
            "frames": q.get("frames", []),
            "angle_section": ANGLE_SECTION.get(direction, ""),
            "atlas_topic": atlas_topic,
            "atlas_scene": atlas_scene,
            # 用结构化字段取卡：atlas_topic 是 Word Atlas 的 19 个大类，atlas_scene 是它所在的场景桶。
            # 不用 --topic：那是文本子串匹配，233 个话题里只有 39.9% 能命中。
            "atlas_hint": (f"用 scripts/retrieve_cards.py --scene {atlas_scene} --atlas-topic {atlas_topic}"
                           if atlas_topic else
                           "用 scripts/retrieve_cards.py --scene cambridge_part3 抽该场景搭配"),
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", default=str(QUESTIONS))
    ap.add_argument("--index", default=str(INDEX))
    ap.add_argument("--topic", default="")
    ap.add_argument("--random", action="store_true", help="不指定话题，从全库随机抽（与省略 --topic 相同）")
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--tier", default="part3", choices=["part3", "part1", "unsure", "any"])
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--list-topics", action="store_true")
    a = ap.parse_args()

    if a.list_topics:
        idx = load(Path(a.index))
        for t, v in sorted(idx.items(), key=lambda kv: -kv[1]["n"])[:50]:
            print(f"{t}\t{v['scene']}\t{v['n']}")
        return
    if a.n < 1:
        raise SystemExit("--n 必须 >= 1")
    data = load(Path(a.questions))
    index = load(Path(a.index)) if Path(a.index).is_file() else {}
    print(json.dumps(draw(data, a.n, a.topic, a.tier, a.seed, index), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
