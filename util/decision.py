# -*- coding: utf-8 -*-
"""Frozen-decision layer decide(): verbatim replica of _curve15.py:68 / _band_summary.py:69.

M1=18 M2=300 rho=0.6 kmin=4 T=3 is the only publishable convention in the paper's Preliminary.
Any change amounts to choosing hyperparameters on the test set: diagnostic use only, not publishable (trojanScope.py flags this automatically).
"""
from collections import OrderedDict

FROZEN_DEFAULT = OrderedDict([("M1", 18), ("M2", 300), ("rho", 0.6),
                              ("kmin", 4), ("T", 3)])


def normalize(params):
    """Accept the decision section of sota.yaml or a CLI argument dict -> a standard dict."""
    p = dict(FROZEN_DEFAULT)
    if params:
        for k in p:
            if k in params:
                p[k] = params[k]
    p["M1"] = int(p["M1"])
    p["M2"] = int(p["M2"])
    p["kmin"] = int(p["kmin"])
    p["T"] = int(p["T"])
    p["rho"] = float(p["rho"])
    return p


def is_default(params):
    p = normalize(params)
    return all(float(p[k]) == float(v) for k, v in FROZEN_DEFAULT.items())


def gap_b(s, M, np):
    k = int(min(M, s.size - 1))
    if k < 2:
        return 1
    sv = np.sort(s)[::-1][:k + 1]
    return int(np.argmax(sv[:-1] - sv[1:])) + 1


def comps(idx, ei, n, np, sp, connected_components):
    remap = -np.ones(n, dtype=np.int64)
    remap[idx] = np.arange(idx.size)
    aa, bb = remap[ei[0]], remap[ei[1]]
    ok = (aa >= 0) & (bb >= 0)
    mat = sp.coo_matrix((np.ones(int(ok.sum()), dtype=np.int8), (aa[ok], bb[ok])),
                        shape=(idx.size, idx.size))
    _, lab = connected_components(mat, directed=False)
    return lab, np.bincount(lab)


def decide(s, ei, params=None):
    """Return (mask, b1, b). mask=True means the node is judged to be a Trojan node."""
    import numpy as np
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components

    p = normalize(params)
    s = np.asarray(s, dtype=np.float64)
    order = np.argsort(-s, kind="stable")
    b1 = max(1, gap_b(s, p["M1"], np))
    _, sz = comps(order[:b1], ei, s.size, np, sp, connected_components)
    if sz.size and sz.max() >= p["rho"] * b1:
        b = max(1, gap_b(s, p["M2"], np))
    else:
        b = b1
    idx = order[:b]
    lab, cnt = comps(idx, ei, s.size, np, sp, connected_components)
    keep = cnt[lab] >= p["kmin"]
    if not keep.any():
        return np.zeros(s.size, dtype=bool), b1, b
    lids = np.unique(lab[keep])
    sc = [(float(np.min(s[idx[(lab == L) & keep]])), int(L)) for L in lids]
    sc.sort(reverse=True)
    keepL = set(x[1] for x in sc[:p["T"]])
    out = np.zeros(s.size, dtype=bool)
    out[idx[keep & np.isin(lab, list(keepL))]] = True
    return out, b1, b


def pure(s, thr=0.99):
    import numpy as np
    return np.asarray(s, dtype=np.float64) >= float(thr)
