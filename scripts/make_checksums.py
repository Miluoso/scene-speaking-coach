#!/usr/bin/env python3
"""生成 SHA256SUMS：列出发布文件的哈希，供用户核对未被篡改。

覆盖范围与 dist 包一致（SKILL.md、README.md、LICENSE、PRIVACY.md、THIRD_PARTY_NOTICES.md、
references/、scripts/、gold/、results/）+ dist/scene-speaking-coach.zip 本身。
不包含：SHA256SUMS 自身、tests/、.github/（这些是仓库侧文件，不随技能分发）。

用法：
  python3 scripts/make_checksums.py            # 写入 SHA256SUMS
  python3 scripts/make_checksums.py --check    # 只校验，不一致退出码 1
"""
import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "SHA256SUMS"
DIST = ROOT / "dist" / "scene-speaking-coach.zip"
EXTRA_FILES = ["SKILL.md", "README.md", "LICENSE", "PRIVACY.md", "THIRD_PARTY_NOTICES.md"]
EXTRA_DIRS = ["references", "scripts", "gold", "results", "assets"]
EXCLUDE = {"__pycache__"}
EXCLUDE_SUFFIX = {".pyc", ".pyo"}


def targets():
    files = []
    for name in EXTRA_FILES:
        p = ROOT / name
        if p.is_file():
            files.append(p)
    for d in EXTRA_DIRS:
        base = ROOT / d
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file() and not (EXCLUDE & set(p.parts)) and p.suffix not in EXCLUDE_SUFFIX:
                files.append(p)
    if DIST.is_file():
        files.append(DIST)
    return sorted(files, key=lambda p: p.relative_to(ROOT).as_posix())


def digest(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def render():
    lines = []
    for p in targets():
        lines.append(f"{digest(p)}  {p.relative_to(ROOT).as_posix()}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只校验现有 SHA256SUMS")
    a = ap.parse_args()
    expected = render()
    if a.check:
        if not OUT.is_file():
            raise SystemExit("SHA256SUMS 不存在，先跑 scripts/make_checksums.py")
        current = OUT.read_text(encoding="utf-8")
        if current != expected:
            cur = {l.split("  ", 1)[1].strip(): l.split("  ", 1)[0] for l in current.strip().splitlines() if "  " in l}
            exp = {l.split("  ", 1)[1].strip(): l.split("  ", 1)[0] for l in expected.strip().splitlines() if "  " in l}
            diff = [k for k in set(cur) | set(exp) if cur.get(k) != exp.get(k)]
            print("[stale] SHA256SUMS 与当前文件不一致：")
            for k in sorted(diff)[:10]:
                print(f"  - {k}")
            sys.exit(1)
        print(f"[ok] SHA256SUMS 一致：{len(expected.strip().splitlines())} 个文件")
        return
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(expected)
    print(f"已写入 {OUT.relative_to(ROOT)}：{len(expected.strip().splitlines())} 个文件")


if __name__ == "__main__":
    main()
