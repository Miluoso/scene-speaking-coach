"""测试夹具：统一把 scripts/ 加入 import 路径，并缓存卡库读取。"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
REFS = ROOT / "references"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def load(name: str):
    return json.loads((REFS / name).read_text(encoding="utf-8"))


def base_deck():
    return load("activation_deck.json")


def atlas_deck():
    path = REFS / "activation_deck_atlas.json"
    if not path.is_file():
        return None
    return load("activation_deck_atlas.json")


def questions():
    return load("part3-questions.json")


def topic_index():
    return load("part3-topics-index.json")
