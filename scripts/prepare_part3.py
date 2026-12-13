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

# Part 3 话题是 233 个具体 slug（picnic / recycling / money-&-expensive-things），
# 卡库话题是 Word Atlas 的 19 个大类。直接用 slug 检索卡库只有 39.9% 命中，
# 所以在这里做一次显式映射：slug + 题面关键词 → 19 个大类之一，抽题时给教练正确的检索词。
ATLAS_TOPIC_RULES = {
    "society": ["society", "social", "people", "community", "behaviour", "behavior", "tradition",
                "culture", "family", "friend", "neighbour", "neighbor", "generation", "gender",
                "charity", "volunteer", "law", "crime", "religion", "festival", "gift", "prize"],
    "economy": ["money", "econom", "price", "expensive", "cost", "income", "salary", "job", "work",
                "career", "business", "shop", "shopping", "market", "advertis", "consumer", "tax"],
    "government": ["government", "politic", "policy", "public", "citizen", "state", "leader", "vote",
                   "regulation", "law"],
    "technology": ["technolog", "computer", "internet", "phone", "texting", "online", "digital",
                   "app", "robot", "device", "smartphone", "social media"],
    "science": ["science", "research", "space", "experiment", "discover", "invent"],
    "education": ["educat", "school", "study", "student", "teacher", "learn", "exam", "university",
                  "homework", "course", "language"],
    "health": ["health", "doctor", "hospital", "ill", "sick", "fitness", "exercise", "diet", "sleep",
               "stress", "medicine", "mental"],
    "media": ["media", "news", "television", "tv", "film", "movie", "radio", "journal", "celebrity",
              "newspaper", "entertain"],
    "environment": ["environment", "climate", "pollution", "recycl", "waste", "energy", "green",
                    "plastic", "sustainab", "litter", "water"],
    "thinking": ["think", "decision", "memory", "memoris", "memoriz", "opinion", "idea", "belief",
                 "logic", "habit", "attitude", "imagination", "creativ"],
    "history": ["history", "histor", "past", "tradition", "museum", "ancient", "heritage"],
    "nature": ["nature", "animal", "plant", "weather", "season", "forest", "sea", "mountain",
               "river", "bird", "garden", "flower"],
    "travel": ["travel", "trip", "holiday", "tour", "abroad", "airport", "hotel", "transport",
               "journey", "vacation", "visa"],
    "city": ["city", "town", "urban", "street", "building", "traffic", "park", "village",
             "accommodation", "house", "home", "furnitur"],
    "work": ["work", "career", "colleague", "office", "manager", "boss", "interview", "employ",
             "profession", "job", "team"],
    "daily": ["daily", "routine", "weekend", "morning", "evening", "chore", "cook", "meal", "food",
              "clothes", "fashion", "shopping", "hobby", "music", "sport", "game",
              "bag", "hair", "camp", "hurry", "rush", "name", "plan", "sunglasses", "shoes"],
    "emotion": ["emotion", "feel", "happy", "sad", "anger", "angry", "fear", "worry", "smile",
                "laugh", "joke", "comedy", "surprise", "stress", "mood", "confidence"],
    "arts": ["art", "paint", "draw", "craft", "design", "photograph", "dance", "theatre", "theater",
             "concert", "instrument"],
    "sport": ["sport", "game", "football", "basketball", "swim", "run", "gym", "exercise",
              "competition", "team", "match"],
}
DEFAULT_ATLAS_TOPIC = "society"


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


def atlas_topic_of(slug: str, questions) -> str:
    """把 Part 3 的具体话题 slug 映射到 Word Atlas 的 19 个大类。

    打分依据：slug 命中次数权重 2，题面命中次数权重 1；全不命中时落到 DEFAULT_ATLAS_TOPIC。
    """
    text = slug.replace("-", " ").replace("&", " ").lower()
    qtext = " ".join(q.get("q", "") for q in questions).lower()
    best, best_score = DEFAULT_ATLAS_TOPIC, 0
    for topic, kws in ATLAS_TOPIC_RULES.items():
        score = 2 * sum(1 for k in kws if k in text) + sum(1 for k in kws if k in qtext)
        if score > best_score:
            best, best_score = topic, score
    return best


def atlas_scene_map(atlas_deck_path=None):
    """从 atlas 卡库读出「atlas topic → 场景桶」的真实分布，不依赖其它脚本的常量。"""
    path = Path(atlas_deck_path) if atlas_deck_path else HERE / "references" / "activation_deck_atlas.json"
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    mapping = {}
    for sid, cards in data.get("deck", {}).items():
        for c in cards:
            t = c.get("topic")
            if t and t not in mapping:
                mapping[t] = sid
    return mapping


def atlas_scene_of(atlas_topic: str, mapping=None) -> str:
    """Word Atlas 的 19 个大类落在本 Skill 的哪个场景桶里（按卡库实际分布）。"""
    if mapping and atlas_topic in mapping:
        return mapping[atlas_topic]
    return "cambridge_part3"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True, help="原始题库 JSON 路径")
    ap.add_argument("--out", default=str(HERE / "references" / "part3-questions.json"))
    ap.add_argument("--index-out", default=str(HERE / "references" / "part3-topics-index.json"))
    a = ap.parse_args()

    raw = json.loads(Path(a.raw).read_text(encoding="utf-8"))
    scene_map = atlas_scene_map()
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
        atlas_topic = atlas_topic_of(topic, qs)
        stats["by_atlas_topic"] = stats.get("by_atlas_topic", {})
        stats["by_atlas_topic"][atlas_topic] = stats["by_atlas_topic"].get(atlas_topic, 0) + 1
        atlas_scene = atlas_scene_of(atlas_topic, scene_map)
        out_topics[topic] = {"scene": scene, "atlas_topic": atlas_topic,
                             "atlas_scene": atlas_scene, "questions": qs}
        index[topic] = {"scene": scene, "n": len(qs), "atlas_topic": atlas_topic,
                        "atlas_scene": atlas_scene}

    meta = {
        "version": "1.2",
        "source": (raw.get("meta", {}).get("source", "") or "")
                  + (f"；来源标称话题数未校正，去空后实际入库 {stats['topics']} 个话题、{stats['questions']} 题"
                     if raw.get("meta", {}).get("source") else ""),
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
