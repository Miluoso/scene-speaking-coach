#!/usr/bin/env python3
"""对话中按当前场景/话题，从激活卡库挑出可埋点的表达。

用法：
  python3 retrieve_cards.py --scene travel --n 5
  python3 retrieve_cards.py --scene cambridge_part3 --n 3 --atlas-topic society
  python3 retrieve_cards.py --scene cambridge_part3 --n 3 --book 雅思真题拓展词组
  python3 retrieve_cards.py --scene travel --n 3 --state activate_state.json
  python3 retrieve_cards.py --list-scenes

卡库：默认读 references/activation_deck_full.json（基础卡库 + Word Atlas 合并后的全量卡库）。
      该文件不存在时，回落到读取 activation_deck.json 与 activation_deck_atlas.json 后再合并。

状态：--state 指向一个可选的 JSON 状态文件（记录每张卡的 hits 与出现过的场景）。
      给了状态文件时，取卡顺序为「待复现 → 未提取过 → 已激活（默认排除）」；
      不给状态文件时，激活判定只在本次会话内有效。
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
REFS = HERE / "references"
FULL_DECK = REFS / "activation_deck_full.json"
DEFAULT_DECK = REFS / "activation_deck.json"
ATLAS_DECK = REFS / "activation_deck_atlas.json"

# 轮转顺序：作品一三本在前，Word Atlas 搭配在后（新增来源不影响原有抽卡分布）
BOOK_ORDER = ["英语重点短语", "六级真题核心词组", "雅思真题拓展词组", "Word Atlas 搭配"]
MAX_N = 50
ACTIVATE_HITS = 3
ACTIVATE_SCENES = 2


def load_deck(deck_path: Path, include_atlas: bool = True):
    """优先读全量卡库；没有则读基础卡库并按需合并 Word Atlas 卡库。"""
    if include_atlas and deck_path == DEFAULT_DECK and FULL_DECK.is_file():
        return json.loads(FULL_DECK.read_text(encoding="utf-8"))["deck"]
    data = json.loads(deck_path.read_text(encoding="utf-8"))
    deck = data["deck"]
    if include_atlas:
        atlas_path = deck_path.parent / "activation_deck_atlas.json"
        if atlas_path.is_file():
            atlas = json.loads(atlas_path.read_text(encoding="utf-8"))
            for sid, cards in atlas["deck"].items():
                deck[sid] = list(deck.get(sid, [])) + list(cards)
    return deck


def load_state(path):
    if not path:
        return {}
    p = Path(path)
    if not p.is_file():
        return {}
    data = json.loads(p.read_text(encoding="utf-8"))
    return data.get("cards", data)


def state_of(state, card):
    rec = state.get(card["en"].lower().strip()) if state else None
    if not rec:
        return {"hits": 0, "scenes": [], "activated": False}
    hits = int(rec.get("hits", 0))
    scenes = list(rec.get("scenes", []))
    return {"hits": hits, "scenes": scenes, "activated": hits >= ACTIVATE_HITS and len(set(scenes)) >= ACTIVATE_SCENES}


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


def retrieve(deck_path, scene, n, topic="", book="", include_atlas=True, state=None,
             include_activated=False, strict_topic=False, atlas_topic=""):
    if n < 1:
        raise ValueError("--n 必须 >= 1")
    if n > MAX_N:
        raise ValueError(f"--n 上限 {MAX_N}，一次抽太多不适合对话埋点")
    deck = load_deck(Path(deck_path), include_atlas)
    if scene not in deck:
        raise ValueError(f"未知场景 {scene}，可选：{', '.join(deck)}")
    pool = list(deck.get(scene, []))
    # --atlas-topic 按卡片的结构化 topic 字段精确过滤（Word Atlas 的 19 个大类），
    # 比 --topic 的文本子串匹配可靠：话题名不一定出现在搭配文本里。
    if atlas_topic:
        topics = {t.strip().lower() for t in atlas_topic.replace("，", ",").split(",") if t.strip()}
        filtered = [c for c in pool if str(c.get("topic", "")).lower() in topics]
        if not filtered:
            known = sorted({c.get("topic") for c in deck.get(scene, []) if c.get("topic")})
            raise ValueError(
                f"--atlas-topic {atlas_topic} 在场景 {scene} 下没有卡。"
                f"该场景可用的 atlas topic：{', '.join(known) if known else '（无）'}"
            )
        pool = filtered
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
    ordered = _dedup(_round_robin(pool), len(pool))

    matched = None
    if topic:
        kws = [k.strip().lower() for k in topic.replace("，", ",").split(",") if k.strip()]
        kw_hit = [c for c in ordered if any(k in (c["en"] + c["cn"]).lower() for k in kws)]
        matched = bool(kw_hit)
        if kw_hit:
            ordered = kw_hit + [c for c in ordered if c not in kw_hit]
        elif strict_topic:
            print(f"[warn] topic “{topic}” 未命中任何卡，返回的是场景轮转卡，与话题无关。"
                  f"可用 --topic 试更短的关键词，或省略该参数。", file=sys.stderr)

    # 状态排序：待复现（已出现但未激活）→ 未提取过 → 已激活
    # 只在需要排除已激活卡时重排；--include-activated 表示不排斥，保持原有轮转顺序。
    if state and not include_activated:
        def rank(c):
            st = state_of(state, c)
            if st["activated"]:
                return 3
            return 1 if st["hits"] > 0 else 2
        ordered = sorted(ordered, key=rank)  # 稳定排序，保持轮转内的相对顺序

    picked = []
    for c in ordered:
        if len(picked) >= n:
            break
        st = state_of(state, c)
        if st["activated"] and not include_activated:
            continue
        card = dict(c)
        if state:
            card["state"] = st
        if matched is not None:
            card["topic_matched"] = matched
        picked.append(card)
    # 全部激活时兜底，避免返回空列表
    if not picked and ordered:
        picked = [dict(ordered[0], topic_matched=matched) if matched is not None else dict(ordered[0])]
    return picked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", default=str(DEFAULT_DECK), help="卡库路径，默认用全量卡库（存在时）")
    ap.add_argument("--scene", default="general")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--topic", default="", help="文本关键词，对 en+cn 做子串匹配（可能不命中）")
    ap.add_argument("--atlas-topic", default="", help="Word Atlas 大类精确过滤，如 society / technology")
    ap.add_argument("--book", default="", help="只看某一本：" + " / ".join(BOOK_ORDER))
    ap.add_argument("--no-atlas", action="store_true", help="只用作品一三本笔记，不含 Word Atlas 搭配")
    ap.add_argument("--state", default="", help="可选：激活状态 JSON，取卡时优先未激活/待复现的卡")
    ap.add_argument("--include-activated", action="store_true", help="已激活的卡也参与抽取")
    ap.add_argument("--strict-topic", action="store_true", help="topic 无命中时向 stderr 报警")
    ap.add_argument("--list-scenes", action="store_true", help="列出可用场景与卡数")
    a = ap.parse_args()

    deck = load_deck(Path(a.deck), not a.no_atlas)
    if a.list_scenes:
        for sid, cards in deck.items():
            print(f"{sid}\t{len(cards)}")
        return
    cards = retrieve(Path(a.deck), a.scene, a.n, a.topic, a.book, not a.no_atlas,
                     load_state(a.state), a.include_activated, a.strict_topic, a.atlas_topic)
    print(json.dumps(cards, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
