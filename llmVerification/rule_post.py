# -*- coding: utf-8 -*-
"""rule_post.py — rule-based post-processing baseline (R4-3: same expanded subgraphs, no LLM, no learning).

Mechanically executes the **explicitly stated decision clauses** in the canonical prompt with deterministic code:
  R1 (remove false positives, corresponds to P1∧P2): if a candidate gate has >= 2 benign gates among its 1-hop
     downstream and drives no other candidate gate => set to 0.
  R2 (recover missed detections, corresponds to B1∧B2∧B4): a benign gate u adjacent to an original candidate,
     whose entire downstream is RNT, and with st(u) >= the median st of the candidate set => set to 1
     (at most 3 per circuit, taking the ones with the largest st).
  R3 (per-circuit cap): total flips <= 10.
Single pass, no iteration, consistent with the "single answer" semantics of the prompt.

Purpose: provide a "simpler post-processing" control for R4-3 — what does the LLM add over this rule set.
The output schema is identical to run_llm_eval, so it can be summarized directly with
`run_llm_eval.py --summarize-only --models rule_post --tag llm_eval_st075_rulepost`.

Usage:
  python llmVerification/rule_post.py [--tag llm_eval_st075_rulepost]
"""
import argparse
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from util import config as CFG            # noqa: E402
from util import decision as DEC          # noqa: E402
from util import paths                    # noqa: E402
from util import scores                   # noqa: E402
import llmVerification.run_llm_eval as RLE                     # noqa: E402
from llmVerification.result_analyzer import ResultAnalyzer      # noqa: E402
from llmVerification.core import metrics as MET                 # noqa: E402

MAX_FLIP = 10
MAX_ADD = 3


def _edges_in(ei, keep):
    """Clip the edge set to the subgraph node set keep, returning a (u->v) list."""
    src = np.asarray(ei[0]).astype(np.int64)
    dst = np.asarray(ei[1]).astype(np.int64)
    arr = np.fromiter(sorted(int(x) for x in keep), dtype=np.int64)
    m = np.isin(src, arr) & np.isin(dst, arr)
    return list(zip(src[m].tolist(), dst[m].tolist()))


def rule_verdicts(cand_ids, ctx_ids, gnn_pred, st, ei):
    """Mechanically execute the canonical prompt clauses, returning {node_id: new_label}."""
    keep = set(int(x) for x in list(cand_ids) + list(ctx_ids))
    cand = set(int(x) for x in cand_ids)
    if not cand:
        return {}
    edges = _edges_in(ei, keep)
    succ = {v: [] for v in keep}
    for u, v in edges:
        succ.setdefault(u, []).append(v)

    def n_ben(v):
        return sum(1 for w in succ.get(v, []) if not gnn_pred[w])

    def n_rnt(v):
        return sum(1 for w in succ.get(v, []) if gnn_pred[w])

    out = {}
    # ---- R1: remove false positives (P1 ∧ P2) ----
    for v in sorted(cand):
        if n_ben(v) >= 2 and n_rnt(v) == 0:
            out[v] = 0

    # ---- R2: recover missed detections (B1 ∧ B2 ∧ B4), at most 3 per circuit ----
    med = float(np.median([float(st[v]) for v in cand])) if cand else 0.0
    nbr = set()
    for u, v in edges:
        if v in cand:
            nbr.add(u)
        if u in cand:
            nbr.add(v)
    add_pool = []
    for u in nbr:
        if u in cand or gnn_pred[u]:
            continue                       # only recover gates judged Benign by the GNN
        ss = succ.get(u, [])
        if not ss or len(ss) < 1:
            continue
        if not all(gnn_pred[w] for w in ss):   # B2: entire downstream is RNT
            continue
        if float(st[u]) < med:                 # B4: no weaker than the candidate set's median stealthiness
            continue
        add_pool.append((float(st[u]), u))
    add_pool.sort(reverse=True)
    for _, u in add_pool[:MAX_ADD]:
        out[int(u)] = 1

    # ---- R3: per-circuit flip cap ----
    if len(out) > MAX_FLIP:
        keep_items = sorted(out.items())[:MAX_FLIP]
        out = dict(keep_items)
    return {int(k): int(v) for k, v in out.items()}


def main(argv=None):
    ap = argparse.ArgumentParser("rule-based post-processing baseline (no LLM)")
    ap.add_argument("--tag", default="llm_eval_st075_rulepost")
    ap.add_argument("--n-per-family", type=int, default=20)
    ap.add_argument("--seed", type=int, default=2031)
    ap.add_argument("--context", choices=["full", "light"], default="full")
    ap.add_argument("--lang", default="zh")
    args = ap.parse_args(argv)

    cfg = CFG.load_sota()
    score_dir = os.path.join(cfg["_paths"]["scores"], cfg["model"]["tag"])
    d = DEC.normalize(cfg["sota"]["decision"])
    out_dir = paths.ensure(os.path.join(cfg["_paths"]["llm_results"], args.tag))

    gs = scores.load_graphs(score_dir)
    picked, sample_info = RLE.sample_graphs(
        gs, args.n_per_family, args.seed, benign_all_detected=True,
        dparams=d, only_with_cand=True)
    with open(os.path.join(out_dir, "sample.json"), "w", encoding="utf-8") as fh:
        json.dump(sample_info, fh, ensure_ascii=False, indent=2)
    print("[rule] %d circuits (seed=%d, benign_all_detected, only_with_cand)"
          % (len(picked), args.seed), flush=True)

    from llmVerification.core import subgraph as SG
    from llmVerification.core import netlist as NL
    sb = SG.SubgraphBuilder()
    mapping = RLE.did_to_pyg(cfg)
    cache = {}
    an = ResultAnalyzer(cfg, out_dir=out_dir)
    recs = []
    t_start = time.time()
    for i, g in enumerate(picked):
        t0 = time.perf_counter()
        gnn_pred = DEC.decide(g["s"], g["ei"], d)[0].astype(np.int8)
        gd = RLE.pyg_graph(cfg, RLE.did_of(g), RLE.idx_of(g), mapping, cache)
        nf = NL.NetlistInfo(gd["file"])
        p0 = gd["x"][:, -3].astype(np.float64)
        p1 = gd["x"][:, -2].astype(np.float64)
        st = np.exp(-2.0 * p0 * p1)
        built = sb.build(gd["idx_hash"], g["s"], gnn_pred.astype(int), gd["ei"],
                         nf, st_arr=st, p0_arr=p0, lang=args.lang)
        name_to_id = built["name_to_id"]
        vid = {v: k for k, v in name_to_id.items()}

        vmap = rule_verdicts(built["cand_ids"], built["ctx_ids"], gnn_pred, st, gd["ei"])
        verdicts = {vid[v]: lab for v, lab in vmap.items() if v in vid}
        llm_pred, applied, _ = an.apply(gnn_pred, name_to_id, verdicts)
        fs = an.flips(gnn_pred, llm_pred, g["y"], list(built["cand_ids"]),
                      list(built["ctx_ids"]))
        t1 = time.perf_counter()

        cname = g["name"] + "__" + g["npz"].replace(".npz", "")
        y = np.asarray(g["y"])
        gp = np.asarray(gnn_pred)
        rec = dict(
            model="rule_post", circuit=cname, family=RLE.FAMILY.get(RLE.did_of(g), "OTHER"),
            did=RLE.did_of(g), n_nodes=int(y.size),
            n_context=int(built["n_ctx"]), n_candidates=int(built["n_cand"]),
            n_prompt_chars=0,
            gnn_metrics=MET.circuit_metrics(gnn_pred, g["y"]),
            llm_metrics=MET.circuit_metrics(llm_pred, g["y"]),
            tn_gnn=int(((gp == 0) & (y == 0)).sum()),
            n_verdicts=len(verdicts), n_applied=len(applied),
            parse_mode="rule", context_mode="full",
            timing=dict(t_stage1=0.0, t_subgraph=t1 - t0, t_prompt=0.0,
                        t_llm_wall=0.0, t_llm_client=0.0, t_parse=0.0, t_load=0.0,
                        t_prompt_eval=0.0, t_eval=0.0, n_in=0, n_out=0,
                        cached=False, ok=True, done_reason="rule", err=""),
        )
        rec.update({k: int(v) for k, v in fs.items()})
        recs.append(rec)
        if (i + 1) % 10 == 0:
            print("  [rule] %d/%d  flips=%d" % (i + 1, len(picked), rec["n_flip"]),
                  flush=True)

    p = os.path.join(out_dir, "per_circuit__rule_post.jsonl")
    with open(p, "w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
    print("[rule] DONE %d records -> %s  (%.1fs)"
          % (len(recs), p, time.time() - t_start), flush=True)
    print("[rule] Summarize with: run_llm_eval.py --summarize-only --tag %s --models rule_post"
          % args.tag, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
