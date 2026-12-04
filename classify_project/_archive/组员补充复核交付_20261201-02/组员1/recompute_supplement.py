# -*- coding: utf-8 -*-
"""Supplementary write-off for member 1, 2026-11-30.

Recomputes the DL-EX-027 rerun paired stratified bootstrap and the
six-dimension scores. Does not train, and does not edit the paper.
"""
from __future__ import annotations

import csv
import json
import platform
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\HuaweiMoveData\Users\HUAWEI\Desktop\_review_20261130")
PKG = ROOT / "组员终审_补充复核_组员1_20261130"
PRED = PKG / "01_材料" / "DL-EX-027_重跑逐图预测"
OLD = Path(
    r"D:\HuaweiMoveData\Users\HUAWEI\Desktop\_review_pkg_20261125"
    r"\组员终审_20261125_组员1\组员终审_20261125_组员1"
)
OUT = ROOT / "交付" / "recompute_supplement_results.json"

ARMS = ("A0", "A1", "A2")
SEEDS = (42, 52, 62)
LABELS = (0, 1, 2, 3)
W = (np.arange(4)[:, None] - np.arange(4)[None, :]) ** 2
PUBLISHED_A1 = [-0.05692989317455118, 0.0536478542274508]


def qwk_from_counts(y_true, y_pred):
    cm = np.bincount(y_true * 4 + y_pred, minlength=16).reshape(4, 4).astype(float)
    support = cm.sum(axis=1)
    predicted = cm.sum(axis=0)
    tp = np.diag(cm)
    recall = np.divide(tp, support, out=np.zeros(4), where=support > 0)
    precision = np.divide(tp, predicted, out=np.zeros(4), where=predicted > 0)
    denom = precision + recall
    f1 = np.divide(2 * precision * recall, denom, out=np.zeros(4), where=denom > 0)
    expected = np.outer(cm.sum(axis=0), cm.sum(axis=1)) / cm.sum()
    qwk = float(1.0 - np.sum(W * cm) / np.sum(W * expected))
    return {
        "qwk": qwk,
        "balanced_acc": float(recall.mean()),
        "macro_f1": float(f1.mean()),
        "severe_recall": float(recall[3]),
    }


def stratified_indices(y_true, rng):
    parts = []
    for c in LABELS:
        pool = np.flatnonzero(y_true == c)
        parts.append(rng.choice(pool, size=pool.size, replace=True))
    return np.concatenate(parts)


def quantile_ci(samples):
    # numpy>=1.22 uses method=; 1.21 and earlier use interpolation=.
    try:
        lo, hi = np.quantile(samples, [0.025, 0.975], method="linear")
        how = "method=linear"
    except TypeError:
        lo, hi = np.quantile(samples, [0.025, 0.975], interpolation="linear")
        how = "interpolation=linear"
    return [float(lo), float(hi)], how


def load_preds():
    bundle = {}
    y_true = None
    paths = None
    for arm in ARMS:
        bundle[arm] = {}
        for seed in SEEDS:
            path = PRED / f"{arm}_seed{seed}.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            images = data["images"]
            yt = np.asarray([im["y_true"] for im in images], dtype=int)
            yp = np.asarray([im["y_pred"] for im in images], dtype=int)
            logits = np.asarray([im["logits"] for im in images], dtype=float)
            yhat = np.argmax(logits, axis=1).astype(int)
            ps = [im["path"] for im in images]
            if y_true is None:
                y_true = yt
                paths = ps
            elif ps != paths or not np.array_equal(yt, y_true):
                raise SystemExit(f"alignment failed: {path.name}")
            if not np.array_equal(yp, yhat):
                raise SystemExit(f"argmax mismatch: {path.name}")
            bundle[arm][seed] = yhat
    return bundle, y_true


def point_table(bundle, y_true):
    rows = []
    means = {}
    for arm in ARMS:
        qwks = []
        for seed in SEEDS:
            m = qwk_from_counts(y_true, bundle[arm][seed])
            qwks.append(m["qwk"])
            rows.append({"arm": arm, "seed": seed, **m})
        means[arm] = float(np.mean(qwks))
    deltas = {}
    for arm in ("A1", "A2"):
        per = []
        for seed in SEEDS:
            a = qwk_from_counts(y_true, bundle[arm][seed])["qwk"]
            b = qwk_from_counts(y_true, bundle["A0"][seed])["qwk"]
            per.append(a - b)
        deltas[arm] = {
            "per_seed": [float(x) for x in per],
            "mean": float(np.mean(per)),
        }
    return rows, means, deltas


def bootstrap(bundle, y_true, b, seed, kind):
    if kind == "generator":
        rng = np.random.default_rng(seed)
    elif kind == "randomstate":
        rng = np.random.RandomState(seed)
    else:
        raise ValueError(kind)
    samples = {arm: np.empty(b) for arm in ("A1", "A2")}
    for i in range(b):
        idx = stratified_indices(y_true, rng)
        base = [qwk_from_counts(y_true[idx], bundle["A0"][s][idx])["qwk"] for s in SEEDS]
        for arm in ("A1", "A2"):
            alt = [qwk_from_counts(y_true[idx], bundle[arm][s][idx])["qwk"] for s in SEEDS]
            samples[arm][i] = float(np.mean(alt) - np.mean(base))
    out = {}
    how = None
    for arm in ("A1", "A2"):
        ci, how = quantile_ci(samples[arm])
        out[arm] = {"mean": float(np.mean(samples[arm])), "ci95": ci}
    return {"B": b, "seed": seed, "kind": kind, "quantile": how, "merged_qwk": out}


def normalize_member(raw, direction):
    """Same maps as eval_scripts/score_scheme.py, keyed by model."""
    vals = list(raw.values())
    if direction == "lower":
        lo, hi = min(vals), max(vals)
        span = hi - lo if hi > lo else 1.0
        return {m: (hi - v) / span for m, v in raw.items()}
    if direction == "higher":
        lo, hi = min(vals), max(vals)
        span = hi - lo if hi > lo else 1.0
        return {m: (v - lo) / span for m, v in raw.items()}
    if direction == "close1":
        scale = max(1.0, max(abs(v - 1.0) for v in vals))
        return {m: max(0.0, 1.0 - abs(v - 1.0) / scale) for m, v in raw.items()}
    if direction == "close05":
        return {m: max(0.0, 1.0 - abs(v - 0.5) / 0.5) for m, v in raw.items()}
    raise ValueError(direction)


def load_model_metrics():
    scores = json.loads((OLD / "artifacts" / "eval_data" / "_scores.json").read_text(encoding="utf-8"))
    names = list(scores["scores"])
    new_dir = PKG / "01_材料" / "传统ML_metrics"
    old_dir = OLD / "artifacts" / "eval_data"
    models = {}
    sample_keys = []
    for name in names:
        if name in {"pca", "gmm", "patch", "poisson", "retinex"}:
            gpath = new_dir / f"{name}_metrics.json"
            fpath = new_dir / f"{name}_fundus_metrics.json"
        else:
            gpath = old_dir / f"{name}_metrics.json"
            fpath = old_dir / f"{name}_fundus_metrics.json"
        g = json.loads(gpath.read_text(encoding="utf-8"))
        f = json.loads(fpath.read_text(encoding="utf-8"))
        models[name] = {"g": g, "f": f}
        for src, blob in (("g", g), ("f", f)):
            for k, v in blob.items():
                if any(tok in k.lower() for tok in ("n_", "num", "count", "sample", "size")):
                    sample_keys.append((name, src, k, v if not isinstance(v, list) else "list"))
    return scores, models, sample_keys


def recompute_scores(scores, models):
    names = list(scores["scores"])
    dim_out = {n: {} for n in names}
    for dim in scores["dimensions"]:
        per_member = {}
        for spec in dim["metrics"]:
            raw = {}
            for n in names:
                blob = models[n][spec["src"]]
                v = blob.get(spec["key"])
                if isinstance(v, (int, float)):
                    raw[n] = float(v)
            if raw:
                per_member[spec["key"]] = (spec["weight"], normalize_member(raw, spec["direction"]))
        for n in names:
            present = []
            for spec in dim["metrics"]:
                packed = per_member.get(spec["key"])
                if packed is None or n not in packed[1]:
                    continue
                present.append((spec["weight"], packed[1][n]))
            if not present:
                continue
            wsum = sum(w for w, _s in present)
            dim_out[n][dim["name"]] = sum((w / wsum) * s for w, s in present)
    wsum = sum(dim["weight"] for dim in scores["dimensions"])
    totals = {}
    ungated = {}
    for n in names:
        gate = max(0.0, min(1.0, dim_out[n]["D2 抗识破+分布"]))
        total = 0.0
        plain = 0.0
        for dim in scores["dimensions"]:
            v = dim_out[n][dim["name"]]
            plain += (dim["weight"] / wsum) * v
            total += (dim["weight"] / wsum) * (v * gate if dim["gated"] else v)
        totals[n] = total * 100.0
        ungated[n] = plain * 100.0
    return dim_out, totals, ungated


def compare_scores(scores, dim_out, totals):
    rows = []
    for n, published in scores["scores"].items():
        dim_err = 0.0
        for k, v in scores["dims_scores"][n].items():
            dim_err = max(dim_err, abs(dim_out[n][k] - v))
        rows.append({
            "model": n,
            "published": published,
            "recomputed": round(totals[n], 2),
            "abs_total": abs(totals[n] - published),
            "max_abs_dim": dim_err,
        })
    return rows


def removal_audit():
    path = PKG / "01_材料" / "removal_list_46.csv"
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    names = [r["文件名"] for r in rows]
    batches = {}
    for r in rows:
        batches.setdefault(r["批次"], 0)
        batches[r["批次"]] += 1
    audit_path = OLD / "artifacts" / "splits" / "cross_split_audit_2026-11-06.csv"
    with audit_path.open(encoding="utf-8-sig", newline="") as f:
        audit = list(csv.DictReader(f))
    want = {
        "80038.jpg": "80029.jpg",
        "80052.jpg": "80024.jpg",
        "80055.jpg": "80028.jpg",
        "32_left.jpg": "1003_left.jpg",
    }
    hits = []
    for row in audit:
        fa = Path(row["file_a"]).name
        fb = Path(row["file_b"]).name
        if fa in want and want[fa] == fb:
            hits.append({
                "file_a": row["file_a"],
                "file_b": row["file_b"],
                "duplicate_type": row["duplicate_type"],
                "mse_same": float(row["mse_same"]),
                "md5_equal": row["md5_a"] == row["md5_b"],
                "md5": row["md5_a"],
            })
    return {
        "n_rows": len(rows),
        "n_unique": len(set(names)),
        "batches": batches,
        "names": names,
        "audit_hits_for_supplement": hits,
    }


def main():
    bundle, y_true = load_preds()
    rows, means, deltas = point_table(bundle, y_true)
    boots = [
        bootstrap(bundle, y_true, 1000, 20261117, "generator"),
        bootstrap(bundle, y_true, 1000, 20261115, "generator"),
        bootstrap(bundle, y_true, 1000, 20261115, "randomstate"),
    ]
    scores, models, sample_keys = load_model_metrics()
    dim_out, totals, ungated = recompute_scores(scores, models)
    result = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "class_n": [int(np.sum(y_true == c)) for c in LABELS],
        "n": int(y_true.shape[0]),
        "point_rows": rows,
        "qwk_means": means,
        "deltas": deltas,
        "bootstrap": boots,
        "published_a1_ci": PUBLISHED_A1,
        "score_compare": compare_scores(scores, dim_out, totals),
        "ungated_vae": ungated["vae"],
        "current_no_gate": scores["no_gate"],
        "current_vae": scores["scores"]["vae"],
        "sample_like_keys": sample_keys,
        "removal": removal_audit(),
        "traditional_dim_max_err": max(
            r["max_abs_dim"] for r in compare_scores(scores, dim_out, totals)
            if r["model"] in {"pca", "gmm", "patch", "poisson", "retinex"}
        ),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", OUT)
    print("means", {k: round(v, 6) for k, v in means.items()})
    print("delta", {k: v["mean"] for k, v in deltas.items()})
    for b in boots:
        print(b["kind"], b["seed"], b["merged_qwk"]["A1"]["ci95"], b["quantile"])
    print("vae ungated", ungated["vae"], "published gated", scores["scores"]["vae"])
    for r in result["score_compare"]:
        if r["model"] in {"pca", "gmm", "patch", "poisson", "retinex", "vae"}:
            print(r)


if __name__ == "__main__":
    main()
