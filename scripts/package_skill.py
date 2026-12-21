#!/usr/bin/env python3
"""打包 dist/scene-speaking-coach.zip：只含技能运行需要的文件，可解压即用。

用法：python3 scripts/package_skill.py [--check]

包含：SKILL.md、README.md、LICENSE、PRIVACY.md、THIRD_PARTY_NOTICES.md、references/、scripts/、gold/、results/
不包含：tests/、.github/、dist/ 自身、SHA256SUMS、__pycache__

条目顺序与时间戳固定；同一 zlib 环境下内容不变时 zip 字节可复现，跨版本压缩字节可能不同，
因此一致性校验一律按条目内容逐字节比对，不比 zip 整体哈希（zip 的 SHA256 另记在 SHA256SUMS）。
--check 只比较现有 zip 与当前文件，不写盘，不一致时退出码 1。
"""
import argparse
import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist" / "scene-speaking-coach.zip"
INCLUDE_FILES = ["SKILL.md", "README.md", "LICENSE", "PRIVACY.md", "THIRD_PARTY_NOTICES.md"]
INCLUDE_DIRS = ["references", "scripts", "gold", "results"]
EXCLUDE_NAMES = {"__pycache__", ".DS_Store", "Thumbs.db"}
EXCLUDE_SUFFIX = {".pyc", ".pyo"}
FIXED_TIME = (2026, 1, 1, 0, 0, 0)


def collect():
    files = []
    for name in INCLUDE_FILES:
        p = ROOT / name
        if not p.is_file():
            raise SystemExit(f"缺少文件: {name}")
        files.append(p)
    for d in INCLUDE_DIRS:
        base = ROOT / d
        if not base.is_dir():
            raise SystemExit(f"缺少目录: {d}")
        for p in sorted(base.rglob("*")):
            if not p.is_file():
                continue
            if EXCLUDE_NAMES & set(p.parts) or p.suffix in EXCLUDE_SUFFIX:
                continue
            files.append(p)
    return sorted(files, key=lambda p: p.relative_to(ROOT).as_posix())


def build(out: Path):
    files = collect()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            rel = p.relative_to(ROOT).as_posix()
            info = zipfile.ZipInfo(rel, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, p.read_bytes())
    tmp.replace(out)
    return files


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只校验现有 zip 是否与当前文件一致")
    a = ap.parse_args()

    if a.check:
        if not DIST.is_file():
            raise SystemExit(f"dist 包不存在: {DIST}")
        expected = {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in collect()}
        with zipfile.ZipFile(DIST) as z:
            got = {n: z.read(n) for n in z.namelist()}
        missing = sorted(set(expected) - set(got))
        extra = sorted(set(got) - set(expected))
        stale = sorted(n for n in set(expected) & set(got) if expected[n] != got[n])
        if missing or extra or stale:
            print("[stale] dist 包与仓库文件不一致")
            for label, items in (("缺少", missing), ("多余", extra), ("内容不同", stale)):
                for n in items:
                    print(f"  {label}: {n}")
            sys.exit(1)
        print(f"[ok] dist 包一致：{len(expected)} 个文件，sha256 {digest(DIST)[:16]}")
        return

    files = build(DIST)
    print(f"已生成 {DIST.relative_to(ROOT)}：{len(files)} 个文件，{DIST.stat().st_size} 字节")
    print("sha256", digest(DIST))


if __name__ == "__main__":
    main()
