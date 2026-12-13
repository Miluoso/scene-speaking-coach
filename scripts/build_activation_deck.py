#!/usr/bin/env python3
"""把作品一「雅思遗忘体检」的四本笔记编译成口语激活卡库。

背景：作品一里 PHRASES/CET6/IELTSX 三本只有英文短语+中文释义，没有语境，
属于「认得但用不出来」的被动词汇。本脚本给每条补一层「触发语境壳」：
场景标签 + 一句中文触发提示，让它变成对话里可被主动弹出的提取练习入口。

输入：作品一 assets/app_v9_source.html 里的 BANK / PHRASES / CET6 / IELTSX 数组
     （v9 起四个数组才齐全；v8 只有 BANK，用它建库会直接报「未找到数组 PHRASES」）
输出：references/activation_deck.json（按场景分组，供对话时按当前场景抽卡）

源文件不在本仓库内，需用 --source 指定，或放在与本仓库同级的 ielts-forgetting-kt 目录下。

不接额外小模型：场景归类用关键词规则，低置信度进 general，标出来由用户在对话里纠正。
方向单向：读作品一的数据快照，不写回。作品一代码与界面零改动。
"""
import argparse
import json
import re
from pathlib import Path

# 场景标签与关键词（对齐 scenes.md 五个首发场景 + 留学/日常通用）
SCENE_RULES = {
    "travel": {
        "label": "旅行·机场·问路",
        "kw": ["flight", "airport", "delay", "luggage", "baggage", "travel", "trip",
               "hotel", "reservation", "book", "passport", "customs", "board", "destination",
               "transit", "schedule", "bound for", "vantage point", "far and wide",
               "航班", "机场", "行李", "延误", "旅行", "酒店", "预订", "护照", "问路", "方向", "途中"],
    },
    "interview": {
        "label": "面试·职场",
        "kw": ["interview", "candidate", "resume", "cv", "position", "salary", "colleague",
               "manager", "boss", "hire", "recruit", "apply", "promotion", "qualification",
               "civil servant", "career", "occupation", "duty", "liable", "initiative",
               "面试", "职位", "薪水", "同事", "老板", "申请", "晋升", "职场", "工作", "公务员", "职责"],
    },
    "daily": {
        "label": "日常·偏好·生活",
        "kw": ["hobby", "habit", "daily", "routine", "hometown", "weekend", "free time",
               "favorite", "prefer", "often", "usually", "neighbour", "neighbor", "family",
               "friend", "sleep", "wake", "weather", "food", "snack", "shopping", "meal",
               "日常", "习惯", "家乡", "周末", "喜欢", "朋友", "家人", "天气", "购物", "醒来", "吃饭"],
    },
    "cambridge_part3": {
        "label": "雅思 Part 3·社会思辨",
        "kw": ["tendency", "misconception", "society", "government", "policy", "technology",
               "impact", "effect", "consequence", "reason", "cause", "education", "health",
               "environment", "economic", "global", "trend", "issue", "debate", "argue",
               "prerequisite", "proportion", "detrimental", "beneficial", "scale", "contrast",
               "attribute", "ascribe", "credit", "evidence", "factor", "majority", "significant",
               "coral reef", "chop down", "species", "culture", "in summary", "to be fair",
               "社会", "政府", "政策", "科技", "环境", "教育", "健康", "经济", "影响", "趋势", "原因",
               "先决条件", "比例", "有害", "大规模", "对比", "归因", "证据", "因素", "多数", "显著", "总之", "公平"],
    },
    "describe": {
        # 只收"描述一个人/一件物"的语义：外貌、性格、材质、形状、用途。
        # 不能用 influence / characteristic / 影响 这类抽象词——它们会把"影响类"表达错归到描述场景，
        # 而这类表达属于 Part 3 思辨（见 cambridge_part3 的关键词表）。
        "label": "雅思 Part 2·人/物描述",
        "kw": ["appearance", "look like", "personality", "character", "temper", "diligent",
               "generous", "patient", "outgoing", "easy-going", "humorous",
               "material", "made of", "shape", "colour", "color", "texture", "flavour", "flavor",
               "smell", "taste", "design", "pattern", "brand", "portable",
               "durable", "multi-functional",
               "外貌", "长相", "性格", "脾气", "材质", "形状", "颜色", "质地", "味道",
               "气味", "设计", "款式", "品牌", "便携", "耐用", "多功能",
               "勤快", "大方", "耐心", "外向", "幽默"],
    },
}
GENERAL = "general"

# 作品一源数据里少数 PDF 拆字残留，只修这几个无歧义的，避免把 OCR 错误带进卡库。
# 其余低频词多为六级/雅思正式词汇，不动。
WORD_FIX = {
    "have an in fluence on": "have an influence on",
    "in novation in sth": "innovation in sth",
    "to uch on sth": "touch on sth",
}


def clean_en(en: str) -> str:
    return WORD_FIX.get(en.strip().lower(), en)


def extract_arrays(source_html: str):
    out = {}
    for var in ("PHRASES", "CET6", "IELTSX"):
        m = re.search(r"var\s+" + var + r"\s*=\s*(\[.*?\]);", source_html, re.S)
        if not m:
            raise SystemExit(f"未找到数组 {var}")
        out[var] = json.loads(m.group(1))
    return out


def tag_scene(en: str, cn: str):
    """返回 (scene_id, confidence)。命中任一关键词即在对应场景，可多标签时取第一个。"""
    text = (en + " " + cn).lower()
    hits = []
    for sid, rule in SCENE_RULES.items():
        n = sum(1 for kw in rule["kw"] if kw.lower() in text)
        if n:
            hits.append((n, sid))
    if not hits:
        # 未命中具体场景 = 通用表达，任何话题都可能用上，不是"低质量"
        return GENERAL, "general"
    hits.sort(reverse=True)
    # 场景卡内部再分置信度：命中多个词或跨场景为 high
    conf = "high" if hits[0][0] >= 2 or len(hits) > 1 else "mid"
    return hits[0][1], conf


def trigger_hint(en: str, cn: str) -> str:
    """触发语境壳：一句中文提示，说明'什么时候该说它'。不编造例句，只给使用时机。"""
    cn = cn.strip().rstrip("。；;")
    if not cn:
        return f"想表达「{en}」的意思时"
    # 多义释义取第一条作为提示锚点
    first = re.split(r"[；;，,／/]", cn)[0].strip()
    return f"想表达「{first}」时，主动用它"


def build(source_html: str):
    arrays = extract_arrays(source_html)
    deck = {sid: [] for sid in SCENE_RULES}
    deck[GENERAL] = []
    seen = set()
    stats = {"total": 0, "dupe": 0, "by_scene": {}, "scene_tagged": 0, "general": 0}

    for var, book in (("PHRASES", "英语重点短语"), ("CET6", "六级真题核心词组"), ("IELTSX", "雅思真题拓展词组")):
        for it in arrays[var]:
            en = clean_en((it.get("g") or "").strip())
            cn = (it.get("cn") or "").strip()
            if not en:
                continue
            stats["total"] += 1
            key = en.lower()
            if key in seen:
                stats["dupe"] += 1
                continue
            seen.add(key)
            sid, conf = tag_scene(en, cn)
            if sid == GENERAL:
                stats["general"] += 1
            else:
                stats["scene_tagged"] += 1
            card = {
                "en": en,
                "cn": cn,
                "book": book,
                "scene": sid,
                "conf": conf,
                "hint": trigger_hint(en, cn),
            }
            deck[sid].append(card)

    # 关键：每个场景桶内按「三本笔记轮转」重排，避免 general 桶前段全是重点短语、
    # 雅思真题被压在尾部 800 张之后而永远抽不到。轮转后每次取前 N 张都能覆盖三本。
    BOOK_ORDER = ["英语重点短语", "六级真题核心词组", "雅思真题拓展词组"]
    for sid in deck:
        by_book = {b: [] for b in BOOK_ORDER}
        for c in deck[sid]:
            by_book.setdefault(c["book"], []).append(c)
        merged = []
        i = 0
        while True:
            added = False
            for b in BOOK_ORDER:
                if i < len(by_book.get(b, [])):
                    merged.append(by_book[b][i])
                    added = True
            if not added:
                break
            i += 1
        deck[sid] = merged

    for sid in deck:
        stats["by_scene"][sid] = len(deck[sid])
    # per-book 统计：让「雅思表达已进入卡库」可被验证，而不是只写在文档里
    stats["by_book"] = {}
    for b in BOOK_ORDER:
        stats["by_book"][b] = sum(1 for v in deck.values() for c in v if c["book"] == b)
    stats["by_book_scene"] = {}
    for sid in deck:
        stats["by_book_scene"][sid] = {
            b: sum(1 for c in deck[sid] if c["book"] == b) for b in BOOK_ORDER
        }
    meta = {
        "note": "场景归类为关键词规则结果，非小模型分类；low/mid 置信度卡由对话中用户纠正后移入正确场景。方向单向：本卡库是作品一数据快照，不写回。每个场景桶按三本笔记轮转排列，保证雅思真题表达可被抽到。",
        "scenes": {sid: r["label"] for sid, r in SCENE_RULES.items()},
        "stats": stats,
    }
    return {"meta": meta, "deck": deck}


def resolve_source(explicit: str) -> Path:
    """定位作品一的 v9 源文件。

    不写死绝对路径：先看 --source，再按同级仓库约定找，最后报错并给出解决办法。
    """
    if explicit:
        p = Path(explicit).expanduser()
        if not p.is_file():
            raise SystemExit(f"--source 指向的文件不存在: {p}")
        return p

    here = Path(__file__).resolve().parent.parent
    candidates = [
        here.parent / "ielts-forgetting-kt" / "assets" / "app_v9_source.html",
        here / "assets" / "app_v9_source.html",
    ]
    for c in candidates:
        if c.is_file():
            return c
    raise SystemExit(
        "找不到作品一源文件 app_v9_source.html。请从 "
        "https://github.com/Miluoso/ielts-forgetting-kt 取 assets/app_v9_source.html，"
        "用 --source 指定路径，或把该仓库放在本仓库同级目录。\n已尝试：\n  "
        + "\n  ".join(str(c) for c in candidates)
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="", help="作品一 assets/app_v9_source.html 路径")
    ap.add_argument(
        "--out",
        default=str(Path(__file__).resolve().parent.parent / "references" / "activation_deck.json"),
        help="输出卡库路径，默认写到本仓库 references/activation_deck.json",
    )
    a = ap.parse_args()
    src = resolve_source(a.source)
    html = src.read_text(encoding="utf-8")
    data = build(html)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    # newline="\n"：固定换行符，避免在 Windows 上重建出 CRLF 版本导致 git 全量 diff
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1))
    print("源文件:", src)
    print("卡库已生成:", out)
    print(json.dumps(data["meta"]["stats"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
