# -*- coding: utf-8 -*-
"""fullscope.py — before/after correction statistics over all circuits (sole implementation, finalized 2026-11-18).

Definitions (explicitly specified by the user on 2026-11-18):
  1. Prompt stage: skip the LLM only when Stage-1 detects no Trojan **and** the subgraph is empty; all other circuits must be corrected.
  2. Statistics stage: **all circuits** enter the denominator, and an uncorrected circuit has l = p (the original Stage-1 decision, unchanged by skipping).
  3. Per-dataset metrics strictly follow _pure_tbl.py / per_dataset_collect.py (paper tab:overall_performance):
       infected set R/P/F1/FPR = node-level pooling, GDR = fraction of graphs hitting at least 1 real Trojan node;
       benign set R/P/F1 are undefined, FPR = node-pooled false-positive rate, GDR = fraction of zero-alarm graphs (clean-graph).
     Infected and benign sets never enter the same GDR macro average.

Input preds/labels are npz-style dicts with keys y%04d / p%04d / l%04d.
Missing labels (uncorrected circuits) automatically fall back to p.
"""
from collections import defaultdict

import numpy as np

BENIGN_DIDS = (22, 23)          # 22=ISCAS_IWLS_dc, 23=EFPL_dc (core/config.py DID_NAME)


def new_acc():
    return dict(n=0, n_nodes=0, n_pos_nodes=0, tp=0, fp=0, fn=0, tn=0,
                hit=0, clean=0)


def _add(acc, y, pred):
    y = np.asarray(y, dtype=np.int8)
    pred = np.asarray(pred, dtype=np.int8)
    tp = int(((pred == 1) & (y == 1)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())
    tn = int(((pred == 0) & (y == 0)).sum())
    acc["n"] += 1
    acc["n_nodes"] += int(y.size)
    acc["n_pos_nodes"] += int((y == 1).sum())
    acc["tp"] += tp
    acc["fp"] += fp
    acc["fn"] += fn
    acc["tn"] += tn
    if int((y == 1).sum()) > 0:
        acc["hit"] += int(tp > 0)
    else:
        acc["clean"] += int(fp == 0)


def _divide(a, b):
    return float(a) / float(b) if b else float("nan")


def metrics(acc, benign):
    """Convert one accumulator into one metric row per the paper's definitions; R/P/F1 are None for benign."""
    out = dict(n_graph=acc["n"], n_nodes=acc["n_nodes"],
               TP=acc["tp"], FP=acc["fp"], FN=acc["fn"], TN=acc["tn"],
               POS=acc["n_pos_nodes"])
    out["FPR"] = _divide(acc["fp"], acc["fp"] + acc["tn"])
    if benign:
        out.update(R=None, P=None, F1=None,
                   GDR=_divide(acc["clean"], acc["n"]), n_clean=acc["clean"])
    else:
        r = _divide(acc["tp"], acc["tp"] + acc["fn"])
        p = _divide(acc["tp"], acc["tp"] + acc["fp"])
        f1 = _divide(2 * r * p, r + p) if (r == r and p == p and r + p) else float("nan")
        out.update(R=r, P=p, F1=f1,
                   GDR=_divide(acc["hit"], acc["n"]), n_hit=acc["hit"])
    return out


def _merge(dst, src):
    for k in dst:
        dst[k] += src[k]


def _row(name, did, family, subset, before, after):
    b = metrics(before, subset == "benign")
    a = metrics(after, subset == "benign")
    out = dict(name=name, did=did, family=family, subset=subset)
    for ph, m in (("s1", b), ("s2", a)):
        for k in ("R", "P", "F1", "FPR", "GDR", "n_graph", "n_nodes",
                  "TP", "FP", "FN", "TN", "POS"):
            out["%s_%s" % (ph, k)] = m.get(k)
        out["%s_n_hit" % ph] = m.get("n_hit", 0)
        out["%s_n_clean" % ph] = m.get("n_clean", 0)
    return out


def build(circuits, preds, labels=None):
    """circuits: all rows of circuits.csv (1428); preds: state/preds.npz; labels: corrected-label dict.

    Returns dict(by_dataset, by_family, overall_infected, overall_benign, n_invoked, n_total).
    """
    labels = labels or {}
    per_ds = defaultdict(lambda: dict(before=new_acc(), after=new_acc(),
                                      did=None, family=None, subset=None))
    per_fam = defaultdict(lambda: dict(before=new_acc(), after=new_acc(),
                                       did=None, subset=None))
    inf_b, inf_a = new_acc(), new_acc()
    ben_b, ben_a = new_acc(), new_acc()
    n_invoked = 0
    for c in circuits:
        i = int(c["id"])
        ky, kp, kl = "y%04d" % i, "p%04d" % i, "l%04d" % i
        if ky not in preds.files or kp not in preds.files:
            continue
        y = np.asarray(preds[ky], dtype=np.int8)
        p = np.asarray(preds[kp], dtype=np.int8)
        invoked = kl in labels
        l = np.asarray(labels[kl], dtype=np.int8) if invoked else p.copy()
        n_invoked += int(invoked)

        did = int(c["did"])
        subset = "benign" if did in BENIGN_DIDS else "infected"
        ds = c["dataset"]
        fam = c["family"]
        d = per_ds[ds]
        d["did"], d["family"], d["subset"] = did, fam, subset
        _add(d["before"], y, p)
        _add(d["after"], y, l)
        f = per_fam[fam]
        f["did"], f["subset"] = did, subset
        _add(f["before"], y, p)
        _add(f["after"], y, l)
        ib, ia = (ben_b, ben_a) if subset == "benign" else (inf_b, inf_a)
        _add(ib, y, p)
        _add(ia, y, l)

    by_ds = [_row(ds, v["did"], v["family"], v["subset"],
                  v["before"], v["after"]) for ds, v in sorted(per_ds.items())]
    by_fam = [_row(fam, v["did"], fam, v["subset"],
                   v["before"], v["after"]) for fam, v in sorted(per_fam.items())]
    return dict(
        by_dataset=by_ds, by_family=by_fam,
        overall_infected=_row("ALL_INFECTED", "ALL", "ALL", "infected", inf_b, inf_a),
        overall_benign=_row("ALL_BENIGN", "ALL", "ALL", "benign", ben_b, ben_a),
        n_circuits=sum(1 for c in circuits), n_invoked=n_invoked,
        n_not_invoked=sum(1 for c in circuits) - n_invoked)


def macro_over_dataset(rows, subset):
    """Equal-weight macro average over 17 datasets for the infected set (benign excluded); summary reference only, does not replace the per-dataset table."""
    rs = [r for r in rows if r["subset"] == subset]
    out = {}
    for k in ("R", "P", "F1", "FPR", "GDR"):
        v = [r["s1_" + k] for r in rs if r["s1_" + k] is not None
             and r["s1_" + k] == r["s1_" + k]]
        w = [r["s2_" + k] for r in rs if r["s2_" + k] is not None
             and r["s2_" + k] == r["s2_" + k]]
        out[k] = (sum(v) / len(v) if v else float("nan"),
                  sum(w) / len(w) if w else float("nan"))
    out["n_datasets"] = len(rs)
    return out
