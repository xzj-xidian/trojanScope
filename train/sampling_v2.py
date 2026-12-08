#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""st085m training sampling algorithm v2 (opt-in, disabled by default).

Goal: without changing the model, beta, thresholds, or decision rules, reduce the drift in training-sample
composition caused by "only changing TS_SPLIT_SEED". The baseline algorithm (train_sota_v2.py's
split_by_circuit / subsample_train) has three degrees of freedom:

  1. The infected side is split in whole groups by host circuit, but only the top 18% is taken by host count,
     with no control over the validation-set node count for each seed (measured 261~383 graphs, 47% variation);
  2. Within each host circuit, a single RandomState(seed+7919) is used for a sequential shuffle, so the RNG
     consumption of one host circuit depends on the graph count of the previous one => sampling is not independent across hosts;
  3. Only the graph count is used for 80% + host_cap=60, with no control over the mix of variant kinds
     (TjIn1/TjIn2/TjFree) and node-count tiers, so batch node counts vary by 20%~50% across seeds.

Changes in v2 (effective only when TS_SAMPLING_V2=1; with the default 0 it is bit-for-bit identical to the original):
  A. The infected side is stratified by family (TC/TS/Att) x host circuit; the number of validation host circuits is
     fixed per family, and a fixed candidate permutation within the family selects the host-circuit combination whose
     "node count is closest to the target share", making validation node counts nearly identical across seeds.
  B. The benign side is stratified by source (EPFL / IWLS) and sampled by a fixed number of graphs, keeping the
     validation benign composition stable.
  C. On the training side each host circuit uses an independent RNG (derived from seed + host name), decoupling
     sampling across host circuits; within a host circuit, sampling is stratified by
     "variant kind x node-count tertile" with quotas assigned by the largest remainder method,
     preserving the proportion and scale distribution.
  D. A manifest is emitted so that train/val graph counts, node counts, and family ratios can be checked for each seed.

Note: this module does not change the initialization seed (--seed remains fixed at 1234567); historical rechecks showed
that changing the initialization seed makes P swing by about 29 points, so data sampling and initialization must be handled separately.
"""
import hashlib
import json
import os
import re
from collections import defaultdict

import numpy as np


def base_name(f):
    """Verbatim identical to base() in train_sota_v2.split_by_circuit / subsample_train."""
    nm = f[0] if isinstance(f, (list, tuple)) else f
    nm = str(nm).split("/")[-1]
    nm = re.sub(r"_TjIn\d+.*$", "", nm)
    nm = re.sub(r"_TjFree.*$", "", nm, flags=re.I)
    nm = re.sub(r"_tjfree.*$", "", nm)
    nm = re.sub(r"\.v$", "", nm)
    return nm


def family_of(f):
    """The training pool's "family" is actually encoded in the data DID directories (232__newRareHT / 263__oc_aug_s2 /
    266__oc_aug_s3 / 253__oc_new ...), not in the netlist filenames. Stratifying by DID therefore
    guarantees a consistent family ratio across seeds."""
    p = str(f[0] if isinstance(f, (list, tuple)) else f)
    m = re.search(r"(\d+__[A-Za-z0-9_]+)", p)
    return m.group(1) if m else "OTHER"


def benign_source(f):
    p = str(f[0] if isinstance(f, (list, tuple)) else f).lower()
    if "iwls" in p or "iscas" in p:
        return "IWLS"
    if "epfl" in p or "efpl" in p:
        return "EPFL"
    return "OTHER"


def variant_kind(f):
    nm = str(f[0] if isinstance(f, (list, tuple)) else f)
    m = re.search(r"_(TjIn\d+|TjFree)", nm, flags=re.I)
    if not m:
        return "other"
    s = m.group(1).lower()
    return "tjin" if s.startswith("tjin") else "tjfree"


def n_nodes(d):
    try:
        return int(d.num_nodes)
    except Exception:
        return int(d.x.size(0))


def is_benign(d):
    try:
        return int(np.asarray(d.y).reshape(-1).sum()) == 0
    except Exception:
        return False


def _rng(seed, tag):
    """An independent random stream derived from (seed, tag), unaffected by other hosts' graph counts."""
    h = hashlib.blake2b(("%d|%s" % (int(seed), tag)).encode("utf-8"),
                        digest_size=8).digest()
    return np.random.RandomState(int.from_bytes(h, "little") % (2 ** 32))


def _largest_remainder(sizes, total):
    """Allocate total slots in proportion to sizes, returning integer quotas (summing to total)."""
    total = int(total)
    s = float(sum(sizes.values()))
    if total <= 0 or s <= 0:
        return {k: 0 for k in sizes}
    raw = {k: total * v / s for k, v in sizes.items()}
    out = {k: int(np.floor(v)) for k, v in raw.items()}
    left = total - sum(out.values())
    order = sorted(raw, key=lambda k: (-(raw[k] - out[k]), k))
    for k in order[:left]:
        out[k] += 1
    return out


def split_by_circuit_v2(ds, val_frac=0.18, ben_val_frac=0.40, seed=2031,
                        val_node_tol=0.06, n_perm=64):
    """Stratified, node-count-aligned, host-disjoint split. Returns (tr_idx, va_idx, manifest)."""
    n = len(ds)
    infected = defaultdict(lambda: defaultdict(list))   # family -> host -> [idx]
    benign_by_src = defaultdict(list)
    syns = []
    for i in range(n):
        if is_benign(ds[i]):
            b = base_name(ds[i].file)
            if b.startswith("syn_"):
                syns.append(i)
            else:
                benign_by_src[benign_source(ds[i].file)].append(i)
        else:
            infected[family_of(ds[i].file)][base_name(ds[i].file)].append(i)

    rng_global = _rng(seed, "host_split")
    va, tr = [], []
    fam_stat = {}
    for fam in sorted(infected):
        hosts = infected[fam]
        keys = sorted(hosts)
        k = int(round(len(keys) * val_frac)) if len(keys) >= 3 else (1 if len(keys) >= 2 else 0)
        k = max(1, min(k, len(keys) - 1)) if len(keys) >= 2 else 0
        total_nodes = sum(sum(n_nodes(ds[i]) for i in hosts[h]) for h in keys)
        total_graphs = sum(len(hosts[h]) for h in keys)
        target_nodes = total_nodes * val_frac
        target_graphs = total_graphs * val_frac
        # With a fixed number of hosts, choose the combination whose "node count + graph count" are both closest to the target share.
        # Random restarts are used only to search combinations, never to select by test metrics.
        best, best_err = None, None
        for _ in range(n_perm if len(keys) > k else 1):
            perm = list(keys)
            rng_global.shuffle(perm)
            cand = sorted(perm[:k])
            mass = sum(sum(n_nodes(ds[i]) for i in hosts[h]) for h in cand)
            ng = sum(len(hosts[h]) for h in cand)
            err = 0.5 * abs(mass - target_nodes) / max(target_nodes, 1.0) + \
                  0.5 * abs(ng - target_graphs) / max(target_graphs, 1.0)
            if best is None or err < best_err - 1e-12 or (abs(err - best_err) <= 1e-12 and cand < best):
                best, best_err = cand, err
        va_hosts = best or []
        va_mass = sum(sum(n_nodes(ds[i]) for i in hosts[h]) for h in va_hosts)
        if k > 0 and va_mass / max(total_nodes, 1) > val_frac * (1 + 0.35):
            print("[sampling-v2] WARN family=%s val node share %.3f > target %.3f"
                  % (fam, va_mass / max(total_nodes, 1), val_frac), flush=True)
        for h in keys:
            (va if h in va_hosts else tr).extend(hosts[h])
        fam_stat[fam] = {
            "n_host": len(keys), "val_host": list(va_hosts), "k_val": len(va_hosts),
            "val_graphs": sum(len(hosts[h]) for h in va_hosts),
            "train_graphs": sum(len(hosts[h]) for h in keys if h not in va_hosts),
            "val_nodes": va_mass, "total_nodes": total_nodes,
            "val_node_share": round(va_mass / max(total_nodes, 1), 4),
        }

    ben_stat = {}
    for src in sorted(benign_by_src):
        idx = list(benign_by_src[src])
        rng = _rng(seed, "benign|" + src)
        rng.shuffle(idx)
        nb = int(round(len(idx) * ben_val_frac))
        va.extend(idx[:nb])
        tr.extend(idx[nb:])
        ben_stat[src] = {"val": nb, "train": len(idx) - nb}
    tr.extend(syns)
    assert not (set(tr) & set(va)), "split overlap"
    manifest = {"seed": int(seed), "val_frac": val_frac, "ben_val_frac": ben_val_frac,
                "family": fam_stat, "benign": ben_stat, "syn_train": len(syns),
                "train_total": len(tr), "val_total": len(va)}
    print("[sampling-v2] split seed=%d train=%d val=%d | %s"
          % (seed, len(tr), len(va),
             " ".join("%s %d/%d(val/tr)" % (f, v["val_graphs"], v["train_graphs"])
                      for f, v in sorted(fam_stat.items()))), flush=True)
    return tr, va, manifest


def subsample_train_v2(ds, tr_idx, seed, frac, host_cap, manifest=None,
                       host_node_budget=0):
    """Independent RNG per host circuit + stratified sampling by (variant kind x node-count tertile). All benign graphs are kept."""
    if frac >= 1.0 and host_cap <= 0 and host_node_budget <= 0:
        return list(tr_idx)

    ben, groups = [], defaultdict(list)
    for i in tr_idx:
        (ben if is_benign(ds[i]) else groups[base_name(ds[i].file)]).append(i)

    out = list(ben)
    host_stat = {}
    for host in sorted(groups):
        idx = list(groups[host])
        rng = _rng(seed, "sub|" + host)
        kinds = [variant_kind(ds[i].file) for i in idx]
        sizes = np.array([n_nodes(ds[i]) for i in idx], dtype=np.int64)
        # Node-count tertiles (degenerate to a single tier for hosts with very few graphs)
        order = np.argsort(sizes, kind="stable")
        tert = np.zeros(len(idx), dtype=int)
        for j, part in enumerate(np.array_split(order, min(3, len(idx)))):
            tert[part] = j
        strata = defaultdict(list)
        for j in range(len(idx)):
            strata[(kinds[j], int(tert[j]))].append(j)

        target = min(len(idx), max(1, int(round(len(idx) * frac))))
        if host_cap > 0:
            target = min(target, host_cap)
        quota = _largest_remainder({k: len(v) for k, v in strata.items()}, target)
        picked = []
        for k in sorted(strata):
            pool = list(strata[k])
            rng.shuffle(pool)
            picked.extend(pool[:min(len(pool), quota[k])])
        # If rounding of strata quotas still falls short (extremely small host), top up from the remainder in the original random order
        if len(picked) < target:
            rest = [j for j in range(len(idx)) if j not in set(picked)]
            rng.shuffle(rest)
            picked.extend(rest[:target - len(picked)])
        picked = sorted(picked)
        out.extend(idx[j] for j in picked)
        host_stat[host] = {
            "n_all": len(idx), "n_pick": len(picked),
            "nodes_all": int(sizes.sum()), "nodes_pick": int(sizes[picked].sum()),
            "kinds": {k: sum(1 for j in picked if kinds[j] == k) for k in sorted(set(kinds))},
        }

    if manifest is not None:
        manifest["train_subsample"] = host_stat
        manifest["sampled_infected"] = len(out) - len(ben)
        manifest["kept_benign"] = len(ben)
    print("[sampling-v2] sub seed=%d frac=%.3f cap=%d -> infected %d, benign %d, hosts %d"
          % (seed, frac, host_cap, len(out) - len(ben), len(ben), len(groups)), flush=True)
    return out


def write_manifest(manifest, path):
    if not path:
        return
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("[sampling-v2] manifest -> %s" % path, flush=True)


if __name__ == "__main__":
    print(__doc__)
