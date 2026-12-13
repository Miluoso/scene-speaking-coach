#!/usr/bin/env python3
"""把两份卡库合并成一份静态全量卡库，供跑不了脚本的宿主直接读。

问题：README 与脚本路径的场景卡量来自「基础卡库 + Word Atlas 卡库」合并结果，
但纯文本宿主按 activation.md 只读 activation_deck.json 时，拿到的卡量少一个数量级
（例如 cambridge_part3 只有 43 张，而合并后是 2970 张）。

做法：合并两份卡库，按场景分桶、按 en 去重，写入 references/activation_deck_full.json。
检索脚本默认优先用这份全量卡库；它不存在时回落到读取两份原始卡库再合并。

用法：python3 scripts/build_full_deck.py
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
REFS = HERE / "references"
BASE = REFS / "activation_deck.json"
ATLAS = REFS / "activation_deck_atlas.json"
OUT = REFS / "activation_deck_full.json"

SCENES = ["travel", "interview", "daily", "cambridge_part3", "describe", "general"]


def merge(base, atlas):
    deck = {sid: [] for sid in SCENES}
    seen = set()
    by_book = {}
    sources = [("activation_deck.json", base)] + ([("activation_deck_atlas.json", atlas)] if atlas else [])
    for _, data in sources:
        for sid, cards in data["deck"].items():
            deck.setdefault(sid, [])
            for c in cards:
                key = c["en"].lower().strip()
                if key in seen:
                    continue
                seen.add(key)
                deck[sid].append(c)
                by_book[c["book"]] = by_book.get(c["book"], 0) + 1
    stats = {
        "total": len(seen),
        "by_scene": {sid: len(v) for sid, v in deck.items()},
        "by_book": by_book,
        "scene_tagged": sum(len(v) for sid, v in deck.items() if sid != "general"),
    }
    meta = {
        "note": "由 build_full_deck.py 合并 activation_deck.json 与 activation_deck_atlas.json 生成，"
                "供不能执行脚本的宿主直接读取；跑得了脚本时用 retrieve_cards.py 即可。",
        "sources": [Path(n).name for n, _ in sources],
        "scenes": base["meta"].get("scenes", {}),
        "source": atlas["meta"].get("source", "") if atlas else "",
        "stats": stats,
    }
    return {"meta": meta, "deck": deck}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=str(BASE))
    ap.add_argument("--atlas", default=str(ATLAS))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--check", action="store_true", help="只校验现有全量卡库是否与两份源卡库一致")
    a = ap.parse_args()

    base = json.loads(Path(a.base).read_text(encoding="utf-8"))
    atlas_path = Path(a.atlas)
    atlas = json.loads(atlas_path.read_text(encoding="utf-8")) if atlas_path.is_file() else None
    data = merge(base, atlas)
    out = Path(a.out)

    if a.check:
        if not out.is_file():
            raise SystemExit(f"全量卡库不存在: {out}（先跑 scripts/build_full_deck.py）")
        current = json.loads(out.read_text(encoding="utf-8"))
        problems = []
        if set(current["deck"]) != set(data["deck"]):
            problems.append("场景集合不一致")
        for sid in data["deck"]:
            got = [c["en"].lower() for c in current["deck"].get(sid, [])]
            want = [c["en"].lower() for c in data["deck"][sid]]
            if got != want:
                only_new = [x for x in want if x not in got][:3]
                only_old = [x for x in got if x not in want][:3]
                problems.append(f"{sid}: 现有 {len(got)} vs 应为 {len(want)}；新增 {only_new}；过期 {only_old}")
        if problems:
            print("[stale] 全量卡库与源卡库不一致，跑 scripts/build_full_deck.py 重新生成")
            for p in problems:
                print("  -", p)
            raise SystemExit(1)
        print(f"[ok] 全量卡库一致：{data['meta']['stats']['total']} 张")
        return

    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1))
    print("全量卡库已生成:", out)
    print(json.dumps(data["meta"]["stats"]["by_scene"], ensure_ascii=False))
    print("total", data["meta"]["stats"]["total"], "scene_tagged", data["meta"]["stats"]["scene_tagged"])


if __name__ == "__main__":
    main()
