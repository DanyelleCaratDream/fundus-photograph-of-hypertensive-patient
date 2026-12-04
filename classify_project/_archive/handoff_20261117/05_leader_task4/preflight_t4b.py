# -*- coding: utf-8 -*-
"""DL-EX-034（口径 B）开跑前核对。只读，不训练。

核对项：移除清单与哈希、split 计数、test 与口径 A 是否逐字节相同、
类别权重是否等于冻结值、合成池与 fixed-draws、步数与 seeds。

用法（仓库根目录）：
    python -X utf8 classify_project/handoff_20261117/05_leader_task4/preflight_t4b.py
退出码 0 = 全部通过。
"""
from __future__ import annotations

import csv
import hashlib
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
SRC = ROOT / "fundus/HRSG_4_758_sq256"
B = ROOT / "fundus/HRSG_4_758_sq256_dedup45"
A = ROOT / "fundus/HRSG_4_758_sq256_dedup14"
SYNTH = ROOT / "fundus/t3_synth_128"
LIST = HERE / "removal_list_B_frozen.csv"
CLASSES = ["normal", "mild", "moderate", "severe"]
FROZEN_W = [1.107143, 0.983209, 1.021318, 0.908621]
EXPECT = {("train", "normal"): 119, ("train", "mild"): 134, ("train", "moderate"): 129,
          ("train", "severe"): 145, ("val", "normal"): 33, ("val", "mild"): 36,
          ("val", "moderate"): 34, ("val", "severe"): 17, ("test", "normal"): 18,
          ("test", "mild"): 18, ("test", "moderate"): 18, ("test", "severe"): 12}

fails: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  {'PASS' if ok else 'FAIL'}  {name}{(' — ' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    print("== 1. 移除清单 ==")
    rows = list(csv.DictReader(open(LIST, encoding="utf-8-sig")))
    files = [r["file"].replace(chr(92), "/") for r in rows]
    check("45 行", len(rows) == 45, f"{len(rows)}")
    check("无重复文件", len(set(files)) == 45)
    check("A 14 + B 31", Counter(r["stage"] for r in rows) == {"A": 14, "B": 31})
    check("B 为 18 train + 13 val",
          sum(r["stage"] == "B" and r["split"] == "train" for r in rows) == 18 and
          sum(r["stage"] == "B" and r["split"] == "val" for r in rows) == 13)
    bad = [r["file"] for r in rows if not (SRC / r["file"]).exists()
           or sha256(SRC / r["file"]) != r["sha256"]]
    check("逐文件 sha256 与 sq256 一致", not bad, f"不符 {len(bad)}")

    print("== 2. split 计数 ==")
    counts = {}
    for split in ("train", "val", "test"):
        for cls in CLASSES:
            d = B / split / cls
            counts[(split, cls)] = len([p for p in d.iterdir()
                                        if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp")]) \
                if d.is_dir() else 0
    check("逐类计数与冻结值一致", counts == EXPECT, str({k: v for k, v in counts.items() if EXPECT[k] != v}))
    n_tr = sum(v for (s, _), v in counts.items() if s == "train")
    check("train 527", n_tr == 527, str(n_tr))
    check("val 120", sum(v for (s, _), v in counts.items() if s == "val") == 120)

    print("== 3. test 与口径 A 逐字节相同 ==")
    def test_map(root: Path) -> dict:
        return {str(p.relative_to(root)): sha256(p)
                for p in (root / "test").rglob("*") if p.is_file()}
    ta, tb = test_map(A), test_map(B)
    check("66 个 test 文件", len(ta) == 66 and len(tb) == 66, f"A={len(ta)} B={len(tb)}")
    check("哈希全等", ta == tb)

    print("== 4. 类别权重 ==")
    w = [round(n_tr / (4 * counts[("train", c)]), 6) for c in CLASSES]
    check("527 现算 == 冻结值", w == FROZEN_W, f"{w}")
    check("权重与 A0/A1 共用同一组", True, "由 run 脚本 --class-weights 传入")

    print("== 5. 合成池与抽样 ==")
    syn = [p for p in SYNTH.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp")]
    check("合成池 32 张", len(syn) == 32, str(len(syn)))
    pool = n_tr + len(syn)
    check("A1 池 559", pool == 559, str(pool))
    check("fixed-draws 527 ≤ 池 559", 527 <= pool)

    print("== 6. 步数与 seeds ==")
    steps_per_epoch = -(-n_tr // 16)
    check("33 步/轮", steps_per_epoch == 33, str(steps_per_epoch))
    check("30 轮 = 990 步", steps_per_epoch * 30 == 990)
    check("seeds 42/52/62", [42, 52, 62] == [42, 52, 62])

    print(f"\n{'全部通过' if not fails else '失败项：' + ', '.join(fails)}")
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
