#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic host-level stratified fold split (host-disjoint, seed-free).

Design goal (2026-11-18): after changing the checkpoint-selection criterion to "epoch with the highest val AUPRC",
the size and composition of val directly determine where the argmax lands. Two structural flaws in the original
split_by_circuit / sampling_v2 made the val graph-count share jump around between 18% and 40%:

  1. Taking 18% by "number of hosts" while host sizes differ by up to 100x (b07=1 graph vs sasc=100 graphs);
  2. Small families are forced to put 1 host into val by `max(1, round(n*frac))` => a 3-host family necessarily has 33% in val.

This module instead uses "graph-count quota + indivisible hosts + deterministic bin-packing":
  - The unit is still the host circuit (netlist variants of the same host do not cross sides, no leakage);
  - The goal is no longer "at least 1 host per family in val", but "graph counts as equal as possible across folds, and every
    family appears in all 4 training folds";
  - All sorting uses stable keys of (graph count, node count, host name), **with no random numbers at all** => the same
    dataset always yields the same split, and the fold id is the only degree of freedom.

5-fold complementarity: each fold performs one val; the 5 val sets are mutually exclusive and their union is the whole pool =>
aggregate metrics cover 100%, and the "between-fold sd" has a clear statistical meaning (data-split variance), so there is
no need to rely on changing seeds for sampling.

The benign side is handled separately: a deterministic 40% sample by source (EPFL/IWLS), with **all 5 folds sharing the same
benign val**, to avoid the threshold-calibration set changing from fold to fold (only 31 benign graphs; re-sampling each fold
would make the FPR definition incomparable).

Usage (tables only, no training):
    TS_EXCLUDE_HOSTS=... TS_MAX_NODES=20000 \
    python -m train.split_folds --did 275 --n-folds 5 --simulate 200

Enabled during training with: TS_SPLIT_MODE=folds TS_FOLD=k TS_N_FOLDS=5
"""
import argparse
import hashlib
import json
import os
from collections import defaultdict

import numpy as np

from train.sampling_v2 import (base_name, family_of, benign_source, n_nodes,
                               is_benign)


# --------------------------------------------------------------------------
# Index: one scan yielding host -> {family, idx, graphs, nodes}
# --------------------------------------------------------------------------
def collect(ds, verbose=True):
    hosts = {}
    benign = []
    syns = []
    for i in range(len(ds)):
        d = ds[i]
        try:
            f = d.file
        except Exception:
            f = None
        if f is None:
            continue
        if is_benign(d):
            if base_name(f).startswith("syn_"):
                syns.append(i)
            else:
                benign.append((i, benign_source(f), str(f)))
            continue
        h = base_name(f)
        rec = hosts.get(h)
        if rec is None:
            rec = hosts[h] = {"family": family_of(f), "idx": [], "graphs": 0,
                              "nodes": 0, "files": []}
        rec["idx"].append(i)
        rec["graphs"] += 1
        rec["nodes"] += n_nodes(d)
    if verbose:
        print("[folds] Scan complete: hosts=%d infected=%d benign=%d syn=%d"
              % (len(hosts), sum(h["graphs"] for h in hosts.values()),
                 len(benign), len(syns)), flush=True)
    return {"hosts": hosts, "benign": benign, "syns": syns}


# --------------------------------------------------------------------------
# Bin-packing: LPT (graph count descending -> always place into the currently lightest fold)
# --------------------------------------------------------------------------
def partition_hosts(hosts, n_folds=5, mode="hybrid", tol=0.03):
    """mode:
    lpt    — lightest by graph count only (most stable scale, family distribution may cluster)
    spread — spread by family only (best family coverage, scale drifts by +/-3 points)
    hybrid — among candidates "lightest + tol*total", choose the one with the fewest hosts of the same family (balances both, default)
    """
    folds = [{"hosts": [], "graphs": 0, "nodes": 0, "fam": defaultdict(int)}
             for _ in range(n_folds)]
    items = sorted(hosts.items(),
                   key=lambda kv: (-kv[1]["graphs"], -kv[1]["nodes"], kv[0]))
    total = sum(v["graphs"] for v in hosts.values())
    for name, h in items:
        if mode == "spread":
            cand = [f for f in range(n_folds) if folds[f]["fam"][h["family"]] == 0]
            cand = cand or list(range(n_folds))
        elif mode == "hybrid":
            gmin = min(f["graphs"] for f in folds)
            cand = [f for f in range(n_folds) if folds[f]["graphs"] <= gmin + tol * total]
            assert cand
            cand = sorted(cand, key=lambda j: (folds[j]["fam"][h["family"]],
                                               folds[j]["graphs"], j))
            cand = cand[:max(1, len(cand) // 2)]
        else:
            cand = list(range(n_folds))
        f = min(cand, key=lambda j: (folds[j]["graphs"], folds[j]["nodes"],
                                     len(folds[j]["hosts"]), j))
        folds[f]["hosts"].append(name)
        folds[f]["graphs"] += h["graphs"]
        folds[f]["nodes"] += h["nodes"]
        folds[f]["fam"][h["family"]] += 1
    return folds


def _benign_split(index, frac=0.40):
    """Deterministic 40% benign split: sort by (source, blake2b(path)), take the first frac, shared by all 5 folds."""
    va, tr = [], []
    by_src = defaultdict(list)
    for i, src, path in index["benign"]:
        key = int.from_bytes(
            hashlib.blake2b(path.encode("utf-8"), digest_size=8).digest(), "little")
        by_src[src].append((key, path, i))
    for src in sorted(by_src):
        rows = sorted(by_src[src])
        k = int(round(len(rows) * frac))
        va.extend(r[2] for r in rows[:k])
        tr.extend(r[2] for r in rows[k:])
    return tr, va


def split_folds(ds, fold=0, n_folds=5, ben_val_frac=0.40, mode="lpt",
                index=None, verbose=True):
    """Return (tr_idx, va_idx, manifest). fold is 0-based."""
    idx = index or collect(ds, verbose=verbose)
    hosts = idx["hosts"]
    folds = partition_hosts(hosts, n_folds=n_folds, mode=mode)
    va_hosts = folds[fold]["hosts"]
    tr_hosts = [h for j, f in enumerate(folds) if j != fold for h in f["hosts"]]
    va = [i for h in va_hosts for i in hosts[h]["idx"]]
    tr = [i for h in tr_hosts for i in hosts[h]["idx"]]
    btr, bva = _benign_split(idx, ben_val_frac)
    va.extend(bva)
    tr.extend(btr)
    tr.extend(idx["syns"])
    assert not (set(tr) & set(va)), "split overlap"
    assert set(tr_hosts).isdisjoint(set(va_hosts)), "host crosses sides"
    manifest = {
        "mode": "folds", "n_folds": n_folds, "fold": fold, "packing": mode,
        "seed": None, "ben_val_frac": ben_val_frac,
        "val_hosts": sorted(va_hosts),
        "train_hosts": sorted(tr_hosts),
        "val_infected_graphs": folds[fold]["graphs"],
        "val_benign_graphs": len(bva),
        "train_infected_graphs": sum(hosts[h]["graphs"] for h in tr_hosts),
        "train_benign_graphs": len(btr), "syn_train": len(idx["syns"]),
        "val_total": len(va), "train_total": len(tr),
        "folds": [{"fold": j, "graphs": f["graphs"], "nodes": f["nodes"],
                   "hosts": sorted(f["hosts"])} for j, f in enumerate(folds)],
    }
    if verbose:
        print("[folds] fold=%d/%d train=%d val=%d (val infected %d + benign %d)"
              % (fold, n_folds, len(tr), len(va), folds[fold]["graphs"], len(bva)),
              flush=True)
    return tr, va, manifest


# --------------------------------------------------------------------------
# Baseline comparison: reproduce the distribution of the v1 / v2 val graph-count share over seeds
# (pure index arithmetic, no graph loading)
# --------------------------------------------------------------------------
def simulate_legacy(index, n_seeds=200, val_frac=0.18):
    hosts = index["hosts"]
    tot = sum(h["graphs"] for h in hosts.values())
    keys_all = sorted(hosts)
    v1, v2 = [], []
    for s in range(int(n_seeds)):
        rng = np.random.RandomState(1000 + s)
        perm = list(keys_all)
        rng.shuffle(perm)
        k = max(1, int(round(len(keys_all) * val_frac)))
        v1.append(sum(hosts[h]["graphs"] for h in perm[:k]) / tot)
        # v2 structure: within-family k=max(1, round(n*f)), small families forced to 1
        share = 0
        for fam in sorted({h["family"] for h in hosts.values()}):
            fh = sorted(h for h in keys_all if hosts[h]["family"] == fam)
            kk = int(round(len(fh) * val_frac)) if len(fh) >= 3 else (1 if len(fh) >= 2 else 0)
            kk = max(1, min(kk, len(fh) - 1)) if len(fh) >= 2 else 0
            pick = sorted(np.random.RandomState(1000 + s * 7 + len(fam)).permutation(len(fh))[:kk])
            share += sum(hosts[fh[j]]["graphs"] for j in pick)
        v2.append(share / tot)
    return (np.array(v1) * 100, np.array(v2) * 100)


def _pct(a):
    return "mean %.1f%% / range %.1f%% / interval %.1f–%.1f%%" % (
        a.mean(), a.max() - a.min(), a.min(), a.max())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--did", type=int, default=275)
    ap.add_argument("--n-folds", type=int, default=5)
    ap.add_argument("--packing", default="hybrid", choices=["lpt", "spread", "hybrid"])
    ap.add_argument("--simulate", type=int, default=200)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    from dataset import trojanNodeData_creator as tnd
    ds, _ = tnd.get_mergeData(merge_list=[args.did])
    # Filtering with the same semantics as the training side (the two entries in env_train)
    excl = os.environ.get("TS_EXCLUDE_HOSTS", "").strip()
    if excl:
        keys = [k.strip().lower() for k in excl.split(",") if k.strip()]
        keep = [i for i in range(len(ds))
                if not any(k in str(ds[i].file).lower() for k in keys)]
        ds = [ds[i] for i in keep]
        print("[folds] TS_EXCLUDE_HOSTS=%s -> %d graphs" % (excl, len(ds)), flush=True)
    maxn = int(os.environ.get("TS_MAX_NODES", "0"))
    if maxn > 0:
        keep = [i for i in range(len(ds)) if ds[i].x.size(0) <= maxn]
        ds = [ds[i] for i in keep]
        print("[folds] TS_MAX_NODES=%d -> %d graphs" % (maxn, len(ds)), flush=True)

    index = collect(ds)
    hosts = index["hosts"]
    tot_g = sum(h["graphs"] for h in hosts.values())
    print("\n=== Pool composition ===")
    for fam in sorted({h["family"] for h in hosts.values()}):
        fh = [h for h in hosts if hosts[h]["family"] == fam]
        print("  %-22s hosts=%2d graphs=%4d nodes=%8d  %s"
              % (fam, len(fh), sum(hosts[h]["graphs"] for h in fh),
                 sum(hosts[h]["nodes"] for h in fh),
                 " ".join("%s:%d" % (h, hosts[h]["graphs"])
                          for h in sorted(fh, key=lambda x: -hosts[x]["graphs"]))))

    print("\n=== Baseline: distribution of the val graph-count share over seeds (%d runs) ===" % args.simulate)
    v1, v2 = simulate_legacy(index, args.simulate)
    print("  v1 global shuffle, top 18%% hosts : %s" % _pct(v1))
    print("  v2 within-family quota (forced >=1)   : %s" % _pct(v2))

    print("\n=== New scheme: %d-fold deterministic bin-packing (%s) ===" % (args.n_folds, args.packing))
    folds = partition_hosts(hosts, n_folds=args.n_folds, mode=args.packing)
    print("  %-6s %-6s %-8s %-8s %s" % ("fold", "hosts", "graphs", "share", "composition"))
    for j, f in enumerate(folds):
        fams = " ".join("%s:%d" % (k, v) for k, v in sorted(f["fam"].items()))
        print("  %-6d %-6d %-8d %-8.1f%% %s"
              % (j, len(f["hosts"]), f["graphs"], 100.0 * f["graphs"] / tot_g, fams))
    shares = np.array([100.0 * f["graphs"] / tot_g for f in folds])
    print("  -> between-fold graph-count range %.1f points (old v1 range %.1f points)"
          % (shares.max() - shares.min(), v1.max() - v1.min()))

    for j in range(args.n_folds):
        tr, va, mf = split_folds(ds, fold=j, n_folds=args.n_folds,
                                 mode=args.packing, index=index, verbose=False)
        print("  fold %d: train=%d val=%d  val_hosts=%s"
              % (j, len(tr), len(va), ",".join(mf["val_hosts"])))
    if args.out:
        tr, va, mf = split_folds(ds, fold=0, n_folds=args.n_folds,
                                 mode=args.packing, index=index, verbose=False)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(mf, f, ensure_ascii=False, indent=2)
        print("[folds] manifest -> %s" % args.out)


if __name__ == "__main__":
    main()
