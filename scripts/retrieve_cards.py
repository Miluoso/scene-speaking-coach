#!/usr/bin/env python3
"""对话中按当前场景/话题，从激活卡库挑出可埋点的表达。

用法：
  python3 retrieve_cards.py --scene travel --n 5
  python3 retrieve_cards.py --scene general --n 8 --topic 天气 交通

逻辑：先取该场景的卡，不足则从 general 通用池补足。general 里的表达
（in advance / after all 等）任何话题都可能用上，是主要的埋点来源。
输出为 JSON 数组，每张卡带 hint（触发时机），供教练在对话里自然引出。
"""
import argparse
import json
from pathlib import Path

DEFAULT_DECK = Path(__file__).resolve().parent.parent / "references" / "activation_deck.json"


BOOKS = ["英语重点短语", "六级真题核心词组", "雅思真题拓展词组"]


def _dedup(cards, n):
    seen, out = set(), []
    for c in cards:
        if c["en"].lower() in seen:
            continue
        seen.add(c["en"].lower())
        out.append(c)
        if len(out) >= n:
            break
    return out


def _round_robin(cards):
    """按来源本轮转重排，保证取前 N 张时三本笔记都有机会出现。"""
    by_book = {b: [c for c in cards if c["book"] == b] for b in BOOKS}
    merged, i = [], 0
    while True:
        added = False
        for b in BOOKS:
            if i < len(by_book[b]):
                merged.append(by_book[b][i])
                added = True
        if not added:
            break
        i += 1
    return merged


def retrieve(deck_path: Path, scene: str, n: int, topic: str = "", book: str = ""):
    data = json.loads(deck_path.read_text(encoding="utf-8"))
    deck = data["deck"]
    pool = list(deck.get(scene, []))
    # 场景卡不足，用通用池补足。general 桶已按三本笔记轮转，直接顺序取即可覆盖三本。
    if len(pool) < n:
        need = n - len(pool)
        pool += deck.get("general", [])[:need * 6]
    # 可选：只看某一本笔记（--book），用于定向激活雅思真题表达
    if book:
        pool = [c for c in pool if c["book"] == book]
        # 某一本在该场景不足时，从该本的通用池补
        if len(pool) < n:
            pool += [c for c in deck.get("general", []) if c["book"] == book][:n * 2]
    # 先轮转保证来源多样 + 去重，再按话题把命中项提到前面（避免轮转覆盖话题优先级）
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
    ap.add_argument("--book", default="", help="只看某一本：英语重点短语 / 六级真题核心词组 / 雅思真题拓展词组")
    a = ap.parse_args()
    cards = retrieve(Path(a.deck), a.scene, a.n, a.topic, a.book)
    print(json.dumps(cards, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
