# -*- coding: utf-8 -*-
"""metrics.py — per-circuit / per-benchmark-family / overall metric aggregation.

The definitions are exactly the same as in finetune/core/evaluate.py (to avoid the Table II-style accident of "two half-columns using different scripts"):
  * per circuit: TP/FP/FN are counted directly from the confusion matrix;
  * family-level TPR/P/R/F1 = arithmetic mean of the per-circuit metrics over the infected circuits of that family;
  * family-level FPR = mean of fp/(n-pos) over all circuits containing negative samples in that family;
  * family-level GDR = circuit-level correct-decision rate (infected circuit: tp>0 counts as correct; benign circuit: fp==0 counts as correct).
The same set of functions serves both stage-1 (Preliminary) and the final (Final Verified) columns, ensuring one common source for both halves.
"""
import numpy as np


def confusion(pred, y):
    pred = np.asarray(pred)
    y = np.asarray(y)
    tp = int(((pred == 1) & (y == 1)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())
    n = int(y.size)
    pos = int(y.sum())
    return tp, fp, fn, n, pos


def circuit_metrics(pred, y):
    tp, fp, fn, n, pos = confusion(pred, y)
    neg = n - pos
    return dict(
        n=n, pos=pos, tp=tp, fp=fp, fn=fn,
        recall=(tp / pos) if pos else float("nan"),
        fpr=(fp / neg) if neg else float("nan"),
        precision=(tp / (tp + fp)) if (tp + fp) else 0.0,
        f1=(2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) else 0.0,
        correct_circuit=(1 if tp > 0 else 0) if pos > 0 else (1 if fp == 0 else 0),
    )


def _mean(vals):
    v = [x for x in vals if x == x]
    return sum(v) / len(v) if v else float("nan")


def aggregate_family(rows):
    """rows: list of metrics dicts for all circuits under the same benchmark family."""
    tro = [r for r in rows if r["pos"] > 0]
    neg = [r for r in rows if r["n"] - r["pos"] > 0]
    return dict(
        n=len(rows),
        n_infected=len(tro),
        TPR=_mean([r["recall"] for r in tro]),
        Precision=_mean([r["precision"] for r in tro]),
        F1=_mean([r["f1"] for r in tro]),
        FPR=_mean([r["fpr"] for r in neg]),
        GDR=_mean([float(r["correct_circuit"]) for r in rows]),
        GDR_pooled=(sum(r["correct_circuit"] for r in rows) / len(rows)) if rows else float("nan"),
        TP=sum(r["tp"] for r in rows),
        FP=sum(r["fp"] for r in rows),
        FN=sum(r["fn"] for r in rows),
        POS=sum(r["pos"] for r in rows),
    )


def macro_over(families, dids, keys=("TPR", "Precision", "F1", "FPR", "GDR")):
    """Compute a macro average over the given benchmark families (equal weight per family, consistent with the paper's Average row)."""
    out = {}
    for k in keys:
        out[k] = _mean([families[d][k] for d in dids if d in families])
    tot = sum(families[d]["n"] for d in dids if d in families)
    cor = sum(families[d]["GDR"] * families[d]["n"] for d in dids if d in families)
    out["GDR_pooled"] = (cor / tot) if tot else float("nan")
    out["n_families"] = len([d for d in dids if d in families])
    tp = sum(families[d]["TP"] for d in dids if d in families)
    fp = sum(families[d]["FP"] for d in dids if d in families)
    fn = sum(families[d]["FN"] for d in dids if d in families)
    out["micro_F1"] = (2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) else float("nan")
    return out


def pct(x, nd=2):
    if x != x:
        return "--"
    return ("%." + str(nd) + "f") % (100.0 * x)


def delta(a, b, nd=2):
    """b - a, in percentage points, with sign."""
    if a != a or b != b:
        return "--"
    return ("%+." + str(nd) + "f") % (100.0 * (b - a))
