# -*- coding: utf-8 -*-
"""冻结口径 B 的移除清单（任务4 追加，2026-11-25）。

口径 A：`removal_list_frozen.csv`（涉及 test 的 5 组，14 行）。
口径 B：在 A 之上，再移除审计中**不涉及 test 的 train↔val 重复组**。
本脚本把两者合成一张 45 行的自含清单，逐文件计算 sq256 实际 sha256。

规则（训练前冻结，不得按结果调整）：
- 只处理 `cross_split_audit_2026-11-06.csv` 中 split_a=train / split_b=val 的重复对；
- 与 A 清单有交集的 5 对视为已处理，不重复计入；
- 其余 18 对按连通分量归组（13 组），组内所有 train 与 val 文件全部移除；
- test 侧不新增移除（口径 A 已固定 66 张 test，B 与 A 必须同 test）。

输出：`removal_list_B_frozen.csv`（45 行，含 stage/group/split/class/file/sha256）。
用法（仓库根目录）：
    python -X utf8 classify_project/handoff_20261117/05_leader_task4/freeze_removal_B.py
"""
from __future__ import annotations

import csv
import hashlib
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SRC = ROOT / "fundus/HRSG_4_758_sq256"
A_LIST = HERE / "removal_list_frozen.csv"
AUDIT = HERE / "cross_split_audit_2026-11-06.csv"
OUT = HERE / "removal_list_B_frozen.csv"
BS = chr(92)


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    a_rows = list(csv.DictReader(open(A_LIST, encoding="utf-8-sig")))
    if len(a_rows) != 14:
        print(f"错误：口径 A 清单应为 14 行，实际 {len(a_rows)}", file=sys.stderr)
        return 1
    a_files = {r["file"].replace(BS, "/") for r in a_rows}

    pairs = list(csv.DictReader(open(AUDIT, encoding="utf-8-sig")))
    tv = [r for r in pairs if r["split_a"] == "train" and r["split_b"] == "val"]
    keep = [r for r in tv if not (r["file_a"] in a_files or r["file_b"] in a_files)]
    if len(tv) != 23 or len(keep) != 18:
        print(f"错误：train-val 对 {len(tv)}，应为 23；待处理 {len(keep)}，应为 18",
              file=sys.stderr)
        return 1

    # 连通分量（文件 → 组号）
    parent = list(range(len(keep)))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x: int, y: int) -> None:
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[ry] = rx

    node: dict[str, int] = {}
    for i, r in enumerate(keep):
        for f in (r["file_a"], r["file_b"]):
            node.setdefault(f, i)
    for r in keep:
        union(node[r["file_a"]], node[r["file_b"]])

    comps: dict[int, set[str]] = defaultdict(set)
    types: dict[int, set[str]] = defaultdict(set)
    for i, r in enumerate(keep):
        comps[find(i)].update([r["file_a"], r["file_b"]])
        types[find(i)].add(r["duplicate_type"])
    if len(comps) != 13:
        print(f"错误：应为 13 组，实际 {len(comps)}", file=sys.stderr)
        return 1

    # 组号按组内首文件排序，G6–G18（续接 A 的 G1–G5）
    ordered = sorted(comps.items(), key=lambda kv: min(kv[1]))
    rows = []
    for gi, (root, files) in enumerate(ordered, start=6):
        gid = f"G{gi}"
        for f in sorted(files):
            split, cls, _ = f.split("/")
            p = SRC / f
            if not p.exists():
                print(f"错误：文件不存在 {p}", file=sys.stderr)
                return 1
            rows.append({"stage": "B", "group": gid, "split": split,
                         "class": cls, "file": f, "sha256": sha256(p),
                         "duplicate_type": ";".join(sorted(types[root]))})
    if len(rows) != 31:
        print(f"错误：B 追加应为 31 个文件，实际 {len(rows)}", file=sys.stderr)
        return 1
    if sum(r["split"] == "train" for r in rows) != 18 or \
       sum(r["split"] == "val" for r in rows) != 13:
        print("错误：split 计数不是 18 train + 13 val", file=sys.stderr)
        return 1

    all_rows = [{"stage": "A", **{k: r[k] for k in
                 ("group", "split", "class", "file", "sha256")},
                 "duplicate_type": r.get("duplicate_type", "")} for r in a_rows]
    all_rows += rows
    if len(all_rows) != 45:
        print(f"错误：合计应为 45 行，实际 {len(all_rows)}", file=sys.stderr)
        return 1

    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["stage", "group", "split", "class",
                                          "file", "sha256", "duplicate_type"])
        w.writeheader()
        w.writerows(all_rows)

    print(f"OK → {OUT}")
    print(f"  合计 {len(all_rows)} 行（A 14 + B 31）；B：train 18 / val 13")
    print(f"  B 组：{len(comps)} 组，编号 G6–G18")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
