# -*- coding: utf-8 -*-
"""任务 4：按冻结清单生成去重数据集（不覆盖官方 split）。

输入：removal_list_frozen.csv（14 行：7 train + 2 val + 5 test）
输出：fundus/HRSG_4_758_sq256_dedup14/
     + MANIFEST.csv（逐文件 sha256）
     + REMOVED.csv（实际移除清单与哈希）
用法（仓库根目录）：
    python -X utf8 classify_project/handoff_20261117/05_leader_task4/build_leakfix_split.py
"""
from __future__ import annotations

import csv
import hashlib
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]                       # classify_project/handoff_20261117/05 -> repo root
SRC = ROOT / "fundus/HRSG_4_758_sq256"
DST = ROOT / "fundus/HRSG_4_758_sq256_dedup14"
LIST = HERE / "removal_list_frozen.csv"
CLASSES = ["normal", "mild", "moderate", "severe"]
EXPECT = {("train", "normal"): 120, ("train", "mild"): 138, ("train", "moderate"): 137,
          ("train", "severe"): 150, ("val", "normal"): 34, ("val", "mild"): 40,
          ("val", "moderate"): 38, ("val", "severe"): 21, ("test", "normal"): 18,
          ("test", "mild"): 18, ("test", "moderate"): 18, ("test", "severe"): 12}


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    rows = list(csv.DictReader(open(LIST, encoding="utf-8-sig")))
    remove = {r["file"]: r for r in rows}
    if len(remove) != 14:
        print(f"错误：冻结清单应为 14 行，实际 {len(remove)}", file=sys.stderr)
        return 1
    if DST.exists() and any(DST.iterdir()):
        print(f"错误：输出目录已存在且非空 {DST}；不覆盖", file=sys.stderr)
        return 1

    counts = {}
    manifest = []
    removed = []
    for split in ("train", "val", "test"):
        for cls in CLASSES:
            d = SRC / split / cls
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
                out = DST / split / cls / p.name
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, out)
                counts[(split, cls)] = counts.get((split, cls), 0) + 1
                manifest.append((split, cls, rel, h, p.stat().st_size))

    # 清单里每个文件都必须真实存在且哈希一致
    bad = [(r, want, got) for r, got, want in removed if got != want]
    if len(removed) != 14 or bad:
        print(f"错误：移除数 {len(removed)}，哈希不符 {bad}", file=sys.stderr)
        return 1
    # 数量核验
    diff = {k: (v, counts.get(k, 0)) for k, v in EXPECT.items() if counts.get(k, 0) != v}
    if diff:
        print(f"错误：逐类数量不符 {diff}", file=sys.stderr)
        return 1

    with open(DST / "MANIFEST.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["split", "class", "file", "sha256", "bytes"])
        w.writerows(manifest)
    with open(DST / "REMOVED.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["file", "sha256_actual", "sha256_expected"])
        w.writerows(removed)

    print(f"OK → {DST}")
    for split in ("train", "val", "test"):
        n = sum(v for (s, _), v in counts.items() if s == split)
        per = [counts.get((split, c), 0) for c in CLASSES]
        print(f"  {split}: {n}  {dict(zip(CLASSES, per))}")
    print(f"  移除 14 张（train 7 / val 2 / test 5），MANIFEST {len(manifest)} 行")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
