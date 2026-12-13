#!/usr/bin/env python3
"""对话中按当前场景/话题，从激活卡库挑出可埋点的表达。

用法：
  python3 retrieve_cards.py --scene travel --n 5
  python3 retrieve_cards.py --scene general --n 8 --topic 天气 交通
  python3 retrieve_cards.py --scene cambridge_part3 --n 3 --book 雅思真题拓展词组
  python3 retrieve_cards.py --list-scenes

逻辑：先取该场景的卡，不足则从 general 通用池补足。卡库由两部分合并：
  references/activation_deck.json        作品一三本笔记（英语重点短语 / 六级 / 雅思真题）
  references/activation_deck_atlas.json  Word Atlas 搭配（CC BY 4.0，自带话题标签）
两份卡库按来源本轮转混排，保证取前 N 张时各来源都有机会出现。输出 JSON 数组，
每张卡带 hint（触发时机），供教练在对话里自然引出。
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
DEFAULT_DECK = HERE / "references" / "activation_deck.json"
ATLAS_DECK = HERE / "references" / "activation_deck_atlas.json"

# 轮转顺序：作品一三本在前，Word Atlas 搭配在后（新增来源不影响原有抽卡分布）
BOOK_ORDER = ["英语重点短语", "六级真题核心词组", "雅思真题拓展词组", "Word Atlas 搭配"]
MAX_N = 50


def load_deck(deck_path: Path, include_atlas: bool = True):
    data = json.loads(deck_path.read_text(encoding="utf-8"))
    deck = data["deck"]
    if include_atlas:
        atlas_path = deck_path.parent / "activation_deck_atlas.json"
        if atlas_path.is_file():
            atlas = json.loads(atlas_path.read_text(encoding="utf-8"))
            for sid, cards in atlas["deck"].items():
                deck[sid] = list(deck.get(sid, [])) + list(cards)
    return deck


def _dedup(cards, n):
    seen, out = set(), []
    for c in cards:
        key = c["en"].lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(c)
        if len(out) >= n:
            break
    return out


def _books_in(cards):
    books = [b for b in BOOK_ORDER if any(c["book"] == b for c in cards)]
    extra = [b for b in {c["book"] for c in cards} if b not in BOOK_ORDER]
    return books + sorted(extra)


def _round_robin(cards):
    """按来源本轮转重排，保证取前 N 张时各来源都有机会出现。"""
    order = _books_in(cards)
    by_book = {b: [c for c in cards if c["book"] == b] for b in order}
    merged, i = [], 0
    while True:
        added = False
        for b in order:
            if i < len(by_book[b]):
                merged.append(by_book[b][i])
                added = True
        if not added:
            break
        i += 1
    return merged


def retrieve(deck_path: Path, scene: str, n: int, topic: str = "", book: str = "", include_atlas: bool = True):
    if n < 1:
        raise ValueError("--n 必须 >= 1")
    if n > MAX_N:
        raise ValueError(f"--n 上限 {MAX_N}，一次抽太多不适合对话埋点")
    deck = load_deck(deck_path, include_atlas)
    if scene not in deck:
        raise ValueError(f"未知场景 {scene}，可选：{', '.join(deck)}")
    pool = list(deck.get(scene, []))
    # 场景卡不足，用通用池补足。general 桶已按来源轮转，直接顺序取即可覆盖各来源。
    if len(pool) < n:
        pool += deck.get("general", [])[: n * 6]
    # 可选：只看某一本笔记（--book），用于定向激活雅思真题表达
    if book:
        pool = [c for c in pool if c["book"] == book]
        if len(pool) < n:
            pool += [c for c in deck.get("general", []) if c["book"] == book][: n * 2]
    if not pool:
        return []
    # 先轮转保证来源多样 + 去重，再按话题把命中项提到前面
    ordered = _dedup(_round_robin(pool), len(pool))
    if topic:
        kws = [k.strip().lower() for k in topic.replace("，", ",").split(",") if k.strip()]
        kw_hit = [c for c in ordered if any(k in (c["en"] + c["cn"]).lower() for k in kws)]
        if kw_hit:
            ordered = kw_hit + [c for c in ordered if c not in kw_hit]
    return ordered[:n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", default=str(DEFAULT_DECK))
    ap.add_argument("--scene", default="general")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--topic", default="")
    ap.add_argument("--book", default="", help="只看某一本：" + " / ".join(BOOK_ORDER))
    ap.add_argument("--no-atlas", action="store_true", help="只用作品一三本笔记，不含 Word Atlas 搭配")
    ap.add_argument("--list-scenes", action="store_true", help="列出可用场景与卡数")
    a = ap.parse_args()

    deck = load_deck(Path(a.deck), not a.no_atlas)
    if a.list_scenes:
        for sid, cards in deck.items():
            print(f"{sid}\t{len(cards)}")
        return
    cards = retrieve(Path(a.deck), a.scene, a.n, a.topic, a.book, not a.no_atlas)
    print(json.dumps(cards, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
