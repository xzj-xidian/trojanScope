# -*- coding: utf-8 -*-
"""fuse.py — LLM verdict write-back and four-quadrant flip statistics.

Write-back rule (consistent with the paper): start from the stage-1 node-level predictions and overwrite them with the
verified_label given by the LLM for **gates that appeared in the context**; gates absent from the context or not parsed keep their original stage-1 decision.

Four quadrants of flips (relative to ground truth):
  Correct correction  FP->TN  (pos->neg, ground truth 0)  -- false positive removed
  Correct correction  FN->TP  (neg->pos, ground truth 1)  -- missed detection recovered
  Wrong correction    TP->FN  (pos->neg, ground truth 1)  -- true positive deleted (R4-3's removal of true positives)
  Wrong correction    TN->FP  (neg->pos, ground truth 0)  -- newly introduced false positive (R4-3's newly introduced FPs)
"""
import numpy as np


def apply_verdicts(gnn_pred, name_to_id, verdicts):
    """Apply {anon_gate: 0/1} to the nodes.

    Returns (llm_pred, applied, stat):
        applied: {node_id: label} the nodes actually rewritten
        stat:    mapping statistics (to answer R1-3e's "how verdicts land on newly added nodes")
    """
    llm_pred = np.array(gnn_pred, copy=True)
    applied = {}
    unmatched = []
    for gate, lab in (verdicts or {}).items():
        nid = name_to_id.get(gate)
        if nid is None:
            unmatched.append(gate)
            continue
        applied[int(nid)] = int(lab)
        llm_pred[int(nid)] = int(lab)
    stat = {"n_verdicts": len(verdicts or {}), "n_applied": len(applied),
            "n_unmatched": len(unmatched)}
    return llm_pred, applied, stat


def flip_stats(gnn_pred, llm_pred, y, cand_ids, ctx_ids):
    """Compute the confusion and four-quadrant flips for a single circuit."""
    g = np.asarray(gnn_pred)
    l = np.asarray(llm_pred)
    y = np.asarray(y)

    def conf(p):
        tp = int(((p == 1) & (y == 1)).sum())
        fp = int(((p == 1) & (y == 0)).sum())
        fn = int(((p == 0) & (y == 1)).sum())
        return tp, fp, fn

    tp0, fp0, fn0 = conf(g)
    tp1, fp1, fn1 = conf(l)

    changed = np.where(g != l)[0]
    cset = set(int(x) for x in cand_ids)
    xset = set(int(x) for x in ctx_ids)

    p2n = [int(i) for i in changed if g[i] == 1 and l[i] == 0]
    n2p = [int(i) for i in changed if g[i] == 0 and l[i] == 1]

    correct_p2n = sum(1 for i in p2n if y[i] == 0)   # FP removed
    wrong_p2n = sum(1 for i in p2n if y[i] == 1)     # TP deleted
    correct_n2p = sum(1 for i in n2p if y[i] == 1)   # FN recovered
    wrong_n2p = sum(1 for i in n2p if y[i] == 0)     # new FP

    return dict(
        tp_gnn=tp0, fp_gnn=fp0, fn_gnn=fn0, tp_llm=tp1, fp_llm=fp1, fn_llm=fn1,
        n_flip=len(changed), n_pos2neg=len(p2n), n_neg2pos=len(n2p),
        correct_pos2neg=correct_p2n, wrong_pos2neg=wrong_p2n,
        correct_neg2pos=correct_n2p, wrong_neg2pos=wrong_n2p,
        n_flip_on_cand=sum(1 for i in changed if int(i) in cset),
        n_flip_on_added=sum(1 for i in changed if int(i) in xset and int(i) not in cset),
    )
