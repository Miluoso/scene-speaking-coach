#!/usr/bin/env python3
"""记录一次固定表达的提取结果，维护可选的激活状态文件。

背景：激活判定要求「累计提取 3 次、且跨 2 个场景」才成立。retrieve_cards.py 是纯函数，
不写状态；要让进度跨会话保留，就用本脚本把结果写进一个用户侧 JSON 文件。

用法：
  python3 record_activation.py --state activate_state.json --en "to be fair" --scene daily
  python3 record_activation.py --state activate_state.json --report

状态文件结构：
  {"version": 1,
   "cards": {"to be fair": {"hits": 2, "scenes": ["daily", "travel"], "last": "2026-12-13"}}}

约定：只在用户真的自己说出（不是靠提示给出答案）时记录。靠提示才说出不记 hits，
      由 SKILL.md 的复盘步骤决定是否调用本脚本。
"""
import argparse
import json
from datetime import date
from pathlib import Path

ACTIVATE_HITS = 3
ACTIVATE_SCENES = 2


def load(path: Path):
    if path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
        data.setdefault("version", 1)
        data.setdefault("cards", {})
        return data
    return {"version": 1, "cards": {}}


def record(data, en: str, scene: str, when: str = ""):
    key = en.lower().strip()
    if not key:
        raise ValueError("en 不能为空")
    rec = data["cards"].setdefault(key, {"hits": 0, "scenes": [], "last": ""})
    rec["hits"] = int(rec.get("hits", 0)) + 1
    scenes = list(rec.get("scenes", []))
    if scene and scene not in scenes:
        scenes.append(scene)
    rec["scenes"] = scenes
    rec["last"] = when or date.today().isoformat()
    rec["en"] = en
    rec["activated"] = rec["hits"] >= ACTIVATE_HITS and len(set(scenes)) >= ACTIVATE_SCENES
    return rec


def report(data):
    cards = data.get("cards", {})
    activated = [k for k, v in cards.items() if v.get("activated")]
    retry = [k for k, v in cards.items() if not v.get("activated") and v.get("hits", 0) > 0]
    return {
        "cards": len(cards),
        "activated": len(activated),
        "retry": len(retry),
        "activated_list": sorted(activated)[:20],
        "retry_list": sorted(retry)[:20],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default="activate_state.json")
    ap.add_argument("--en", default="", help="本轮成功自己说出的表达")
    ap.add_argument("--scene", default="", help="本轮所在场景，用于跨场景判定")
    ap.add_argument("--when", default="", help="日期，默认今天")
    ap.add_argument("--report", action="store_true", help="只输出统计，不写入")
    a = ap.parse_args()

    path = Path(a.state)
    data = load(path)
    if a.report:
        print(json.dumps(report(data), ensure_ascii=False, indent=1))
        return
    if not a.en:
        raise SystemExit("需要 --en（或 --report 查看进度）")
    rec = record(data, a.en, a.scene, a.when)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1))
    print(json.dumps({"en": a.en, **rec}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
