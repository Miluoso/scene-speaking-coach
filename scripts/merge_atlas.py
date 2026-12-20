#!/usr/bin/env python3
"""把 Word Atlas 词库（CC BY 4.0）编译成带场景标签的激活卡，与作品一的卡库并存。

背景：作品一的三本笔记只有英文 + 中文释义，1129/1220 张卡没有场景标签，落进 general 桶，
场景化覆盖率只有 7.5%（91/1220）。Word Atlas 自带 19 个话题分类与 CEFR 分级，能直接补场景标签。

做法：只取 B1–C2 且带搭配（col）的词条，按话题映射到本 Skill 的四个场景
（travel / interview / daily / cambridge_part3），每词取 N 个搭配转成一张卡
（en = 搭配英文，cn = 搭配中文），与现有卡库按 en 去重。
describe（人物/物品描述）在 Word Atlas 话题体系里没有对应分类，改由 DESCRIBE_PATTERNS
按外观、材质、气味、性格等关键词从搭配里挑选（上限 describe_cap=150），本次得到 136 张。

输入：Word Atlas data/word-atlas.json（https://github.com/designfuchen/word-atlas）
输出：references/activation_deck_atlas.json（不覆盖 activation_deck.json）

许可：词库内容为 CC BY 4.0，署名写在输出的 meta.source 与仓库 THIRD_PARTY_NOTICES.md，
      本脚本对内容做了裁剪（只留 B1+ 且有搭配的词条）与字段重排（拆分 en｜zh），属修改后使用。
"""
import argparse
import json
import re
from pathlib import Path

# Word Atlas 的 19 个话题 → 本 Skill 的四个场景。describe 无对应话题，按下方关键词规则单独挑选。
TOPIC_SCENE = {
    "travel": "travel",
    "city": "travel",
    "work": "interview",
    "daily": "daily",
    "emotion": "daily",
    "sport": "daily",
    "arts": "daily",
    "nature": "daily",
    "society": "cambridge_part3",
    "economy": "cambridge_part3",
    "government": "cambridge_part3",
    "technology": "cambridge_part3",
    "science": "cambridge_part3",
    "education": "cambridge_part3",
    "health": "cambridge_part3",
    "media": "cambridge_part3",
    "environment": "cambridge_part3",
    "thinking": "cambridge_part3",
    "history": "cambridge_part3",
}

SCENE_LABEL = {
    "travel": "旅行·机场·问路",
    "interview": "面试·职场",
    "daily": "日常·偏好·生活",
    "cambridge_part3": "雅思 Part 3·社会思辨",
    "describe": "雅思 Part 2·人/物描述",
}
GENERAL = "general"
BOOK = "Word Atlas 搭配"
LEVELS = ("B1", "B2", "C1", "C2")

# describe（描述一个人/一件物）在 Word Atlas 的 19 个话题里没有对应分类，
# 按语义关键词从搭配里挑：材质、外观、颜色、气味、性格、物品属性。
# 用词边界匹配，避免 address an issue 因含 dress 被误判成"衣着描述"。
DESCRIBE_PATTERNS = [
    r"\b(appearance|hair|eyes?|smile|tall|slim|plump|muscular|beard|complexion)\b",
    r"\b(personality|character|temper|mood|talkative|easy-going|kind-hearted|warm-hearted)\b",
    r"\b(generous|patient|humorous|outgoing|shy|confident|honest|diligent|hardworking|friendly|polite)\b",
    r"\b(material|wooden|metal|metallic|leather|cotton|silk|wool|plastic|glass|ceramic)\b",
    r"\b(shape|round|square|rectangular|shiny|smooth|rough|soft|fluffy)\b",
    r"\b(red|blue|green|black|white|yellow|brown|grey|gray|pink|purple)\b",
    r"\b(sour|sweet|bitter|salty|spicy|fragrant|smelly|taste|smell|flavour|flavor|texture)\b",
    r"\b(portable|durable|waterproof|lightweight|multi-functional|comfortable|cosy|cozy)\b",
    r"(外貌|长相|性格|脾气|材质|形状|颜色|质地|味道|气味|款式|品牌|便携|耐用|柔软|光滑|花纹|图案|尺寸|重量)",
]
DESCRIBE_RE = re.compile("|".join(DESCRIBE_PATTERNS), re.I)

SOURCE_NOTE = (
    "Word Atlas contributors — CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)。"
    "来源 https://github.com/designfuchen/word-atlas 的 data/word-atlas.json。"
    "本文件为修改后使用：只保留 CEFR B1–C2 且有 col 搭配的词条，按话题归入场景，"
    "每条取 1 个搭配拆为 en/cn 两字段，并与作品一卡库去重。"
)


def split_col(col: str):
    """"book a hotel｜预订酒店" -> ("book a hotel", "预订酒店")"""
    parts = re.split(r"[｜|]", col, maxsplit=1)
    if len(parts) != 2:
        return None
    en, cn = parts[0].strip(), parts[1].strip()
    if not en or not cn:
        return None
    return en, cn


def hint_for(en: str, cn: str, topic: str) -> str:
    first = re.split(r"[；;，,／/]", cn)[0].strip().rstrip("。")
    return f"想表达「{first}」时用 {en}（话题：{topic}）"


def build(atlas: list, base_deck: dict, per_word: int, levels=LEVELS, describe_cap: int = 150):
    seen = set()
    for bucket in base_deck.get("deck", {}).values():
        for c in bucket:
            seen.add(c["en"].lower().strip())

    deck = {sid: [] for sid in SCENE_LABEL}
    deck[GENERAL] = []
    stats = {"atlas_words": len(atlas), "eligible": 0, "cards": 0, "skipped_dupe": 0,
             "skipped_no_col": 0, "skipped_level": 0, "by_scene": {}, "by_topic": {},
             "describe_from_atlas": 0, "describe_capped": 0}

    for entry in atlas:
        if entry.get("cefr") not in levels:
            stats["skipped_level"] += 1
            continue
        cols = [c for c in (entry.get("col") or []) if split_col(c)]
        if not cols:
            stats["skipped_no_col"] += 1
            continue
        stats["eligible"] += 1
        topic = (entry.get("topic") or "").strip()
        sid = TOPIC_SCENE.get(topic, GENERAL)
        taken = 0
        for col in cols:
            if taken >= per_word:
                break
            pair = split_col(col)
            if not pair:
                continue
            en, cn = pair
            key = en.lower().strip()
            if key in seen:
                stats["skipped_dupe"] += 1
                continue
            # 描述人/物语义优先落 describe（Word Atlas 没有这个话题，按语义关键词补）
            card_scene = sid
            if DESCRIBE_RE.search(en + " " + cn):
                if stats["describe_from_atlas"] < describe_cap:
                    card_scene = "describe"
                    stats["describe_from_atlas"] += 1
                else:
                    stats["describe_capped"] += 1
            seen.add(key)
            deck[card_scene].append({
                "en": en,
                "cn": cn,
                "book": BOOK,
                "scene": card_scene,
                "conf": "topic",
                "topic": topic,
                "hint": hint_for(en, cn, topic),
            })
            stats["cards"] += 1
            taken += 1

    for sid in deck:
        stats["by_scene"][sid] = len(deck[sid])
    for entry in atlas:
        t = (entry.get("topic") or "").strip()
        if t:
            stats["by_topic"][t] = stats["by_topic"].get(t, 0) + 1

    meta = {
        "note": "场景标签来自 Word Atlas 的 topic 字段（非关键词规则），conf 固定为 topic。"
                "describe 场景无对应话题，按外观、材质、气味、性格等关键词从搭配里挑出，"
                f"上限 {describe_cap}，本次 {stats['describe_from_atlas']} 张。",
        "scenes": SCENE_LABEL,
        "source": SOURCE_NOTE,
        "params": {"per_word": per_word, "levels": list(levels), "book": BOOK},
        "stats": stats,
    }
    return {"meta": meta, "deck": deck}


def main():
    here = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--atlas", default="", help="Word Atlas data/word-atlas.json 路径")
    ap.add_argument("--deck", default=str(here / "references" / "activation_deck.json"),
                    help="用于去重的基础卡库")
    ap.add_argument("--out", default=str(here / "references" / "activation_deck_atlas.json"))
    ap.add_argument("--per-word", type=int, default=1, help="每个词条取几个搭配转卡")
    a = ap.parse_args()

    atlas_path = Path(a.atlas).expanduser() if a.atlas else None
    if atlas_path is None or not atlas_path.is_file():
        raise SystemExit(
            "需要 --atlas 指向 Word Atlas 的 data/word-atlas.json（CC BY 4.0）。"
            "仓库：https://github.com/designfuchen/word-atlas"
        )

    atlas = json.loads(atlas_path.read_text(encoding="utf-8"))
    base = json.loads(Path(a.deck).read_text(encoding="utf-8"))
    data = build(atlas, base, a.per_word)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1))
    print("卡库已生成:", out)
    print(json.dumps(data["meta"]["stats"]["by_scene"], ensure_ascii=False))
    print("cards:", data["meta"]["stats"]["cards"])


if __name__ == "__main__":
    main()
