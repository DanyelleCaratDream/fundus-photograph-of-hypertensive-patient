# -*- coding: utf-8 -*-
"""按任意冻结移除清单生成去重数据集（不覆盖官方 split）。

通用版；口径 A 的既有产物仍由 `build_leakfix_split.py` 负责（不改动）。
本脚本用于口径 B（`removal_list_B_frozen.csv`，45 行 → train 527 / val 120 / test 66）。

用法（仓库根目录）：
    python -X utf8 classify_project/handoff_20261117/05_leader_task4/build_removal_split.py \
        --list classify_project/handoff_20261117/05_leader_task4/removal_list_B_frozen.csv \
        --dst fundus/HRSG_4_758_sq256_dedup45
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
import sys
from pathlib import Path

CLASSES = ["normal", "mild", "moderate", "severe"]
BS = chr(92)


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="fundus/HRSG_4_758_sq256")
    ap.add_argument("--list", required=True)
    ap.add_argument("--dst", required=True)
    args = ap.parse_args()

    src, dst = Path(args.src), Path(args.dst)
    rows = list(csv.DictReader(open(args.list, encoding="utf-8-sig")))
    remove = {r["file"].replace(BS, "/"): r for r in rows}
    if len(remove) != len(rows):
        print("错误：清单内有重复文件", file=sys.stderr)
        return 1
    if dst.exists() and any(dst.iterdir()):
        print(f"错误：输出目录已存在且非空 {dst}；不覆盖", file=sys.stderr)
        return 1

    counts: dict[tuple[str, str], int] = {}
    manifest, removed = [], []
    for split in ("train", "val", "test"):
        for cls in CLASSES:
            d = src / split / cls
            if not d.is_dir():
                continue
            for p in sorted(d.iterdir()):
                if p.suffix.lower() not in (".jpg", ".jpeg", ".png", ".bmp"):
                    continue
                rel = f"{split}/{cls}/{p.name}"
                h = sha256(p)
                if rel in remove:
                    removed.append((rel, h, remove[rel]["sha256"]))
                    continue
                out = dst / split / cls / p.name
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, out)
                counts[(split, cls)] = counts.get((split, cls), 0) + 1
                manifest.append((split, cls, rel, h, p.stat().st_size))

    bad = [(r, want, got) for r, got, want in removed if got != want]
    if bad:
        print(f"错误：哈希不符 {bad}", file=sys.stderr)
        return 1
    missing = sorted(set(remove) - {r for r, _, _ in removed})
    if missing:
        print(f"错误：清单中有 {len(missing)} 个文件在源数据里找不到：{missing[:5]}",
              file=sys.stderr)
        return 1

    with open(dst / "MANIFEST.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["split", "class", "file", "sha256", "bytes"])
        w.writerows(manifest)
    with open(dst / "REMOVED.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["file", "sha256_actual", "sha256_expected"])
        w.writerows(removed)

    print(f"OK → {dst}")
    for split in ("train", "val", "test"):
        n = sum(v for (s, _), v in counts.items() if s == split)
        per = [counts.get((split, c), 0) for c in CLASSES]
        print(f"  {split}: {n}  {dict(zip(CLASSES, per))}")
    print(f"  移除 {len(removed)} 张，MANIFEST {len(manifest)} 行")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
