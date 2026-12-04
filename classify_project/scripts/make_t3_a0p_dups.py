# -*- coding: utf-8 -*-
"""DL-EX-035（A0' 对照）重复真实图目录构建。

生成两个目录：
  fundus/t3_a0p_dup8x4/  —— T3 的 8 张 severe 来源图，各复制 4 份（主对照）
  fundus/t3_a0p_dup32/   —— 32 张不同 severe 原图，各复制 1 份（宽口径对照）

用法（仓库根目录）：
  python -X utf8 classify_project/scripts/make_t3_a0p_dups.py [--force]
"""
from __future__ import annotations

import argparse
import hashlib
import random
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEVERE = ROOT / "fundus/HRSG_4_758_sq256/train/severe"
OUT8 = ROOT / "fundus/t3_a0p_dup8x4"
OUT32 = ROOT / "fundus/t3_a0p_dup32"
IMG_SUFFIX = {".jpg", ".jpeg", ".png", ".bmp"}

# T3 的 8 个条件来源（顺序同 T3_来源图重叠检查_20261118.md:13-23）
SOURCE_STEMS = [
    "0bf8a9db042015e556be924ec11f3bba06f10cf2",
    "101a775efe69f6fd9d6766d5ffd592c8d6569891",
    "1077",
    "15419",
    "15683",
    "15684",
    "1757",
    "1ffa95a4-8d87-11e8-9daf-6045cb817f5b.",
]
DUP8X4_REPEATS = 4
DUP32_N = 32
DUP32_RNG_SEED = 20261204


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_source(stem: str) -> Path:
    """按 stem 精确匹配，排除 _aug 副本。"""
    hits = [p for p in SEVERE.iterdir()
            if p.is_file() and p.suffix.lower() in IMG_SUFFIX
            and p.stem == stem]
    if len(hits) != 1:
        raise RuntimeError(f"来源图 {stem!r} 命中 {len(hits)} 个文件：{hits}")
    return hits[0]


def prepare(out: Path, force: bool) -> None:
    if out.exists() and any(out.iterdir()):
        if not force:
            raise RuntimeError(f"{out} 非空；确认后加 --force 重建")
        for p in out.iterdir():
            if p.is_file():
                p.unlink()
    out.mkdir(parents=True, exist_ok=True)


def write_manifest(out: Path, title: str, rows: list[tuple[str, str, int]]) -> None:
    lines = [f"# {title}", "",
             "> DL-EX-035 A0' 对照用重复真实图；由 "
             "`classify_project/scripts/make_t3_a0p_dups.py` 生成。", "",
             "| 生成文件前缀 | 来源文件 | 复制次数 | 来源 sha256 |",
             "|---|---|---:|---|"]
    for prefix, src, n in rows:
        lines.append(f"| `{prefix}` | `{src}` | {n} | `{sha256(SEVERE / src)}` |")
    (out / "MANIFEST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    prepare(OUT8, args.force)
    prepare(OUT32, args.force)

    # ---- A0p8：8 来源 × 4 份 ----
    rows8 = []
    for i, stem in enumerate(SOURCE_STEMS):
        src = resolve_source(stem)
        for k in range(DUP8X4_REPEATS):
            dst = OUT8 / f"dup8x4_{i:02d}_{k}.{src.suffix.lstrip('.').lower()}"
            shutil.copyfile(src, dst)
        rows8.append((f"dup8x4_{i:02d}_*", src.name, DUP8X4_REPEATS))
    write_manifest(OUT8, "A0p8：T3 来源真实图 ×4", rows8)

    # ---- A0p32：32 张不同原图 × 1 份 ----
    pool = sorted(p for p in SEVERE.iterdir()
                  if p.is_file() and p.suffix.lower() in IMG_SUFFIX
                  and "_aug" not in p.stem.lower())
    if len(pool) < DUP32_N:
        raise RuntimeError(f"非 _aug severe 原图只有 {len(pool)} 张，不足 {DUP32_N}")
    picked = random.Random(DUP32_RNG_SEED).sample(pool, DUP32_N)
    rows32 = []
    for i, src in enumerate(picked):
        dst = OUT32 / f"dup32_{i:02d}.{src.suffix.lstrip('.').lower()}"
        shutil.copyfile(src, dst)
        rows32.append((f"dup32_{i:02d}", src.name, 1))
    write_manifest(OUT32, "A0p32：32 张不同 severe 原图 ×1", rows32)

    print(f"A0p8 : {len(rows8)} 来源 → "
          f"{len([p for p in OUT8.iterdir() if p.suffix.lower() in IMG_SUFFIX])} 张")
    print(f"A0p32: {len(rows32)} 来源 → "
          f"{len([p for p in OUT32.iterdir() if p.suffix.lower() in IMG_SUFFIX])} 张")


if __name__ == "__main__":
    main()
