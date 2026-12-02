#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_llm_eval.py — LLM correction evaluation based on the st075 frozen decision.

Complements trojanScope.py --stage all: this script handles the "complete comparison statistics under publishable criteria",
reusing the same Stage-1 scores, frozen decision decide(), prompt templates, and verdict parsing/write-back implementation.

Statistics
----------
1. Four-family sampling: randomly sample N circuits from each of TRIT-TC / TRIT-TS / Attrition / IWLS&EPFL (20 by default),
   with a fixed seed; the three models share the same circuits and the same prompts to ensure comparability.
2. Four-quadrant flips: how many pos->neg / neg->pos, with correct (remove FP / recover FN) and
   wrong (delete TP / add FP) counts respectively; reports two frequency measures for "flipping a correct label into a wrong one".
3. Per-stage timing: mean time for Stage-1 classification, template building, LLM solving, and verdict parsing/write-back,
   also recording the ollama prompt_eval/eval split, token counts, and done_reason (length truncation).
4. Five metrics for Stage-1 / Stage-2 (equal-weight macro average over the three families).

Usage
-----
P=/home/xzj/anaconda3/envs/GNN/bin/python3
cd /home/xzj/TrojanScope/paper_src/trojanScope_code
$P llmVerification/run_llm_eval.py --n-per-family 1 --models qwen3.8:27b --tag smoke   # pipeline smoke test
$P llmVerification/run_llm_eval.py                                                      # full 80 graphs x 3 models
$P llmVerification/run_llm_eval.py --tag llm_eval_st075 --models gpt-oss:120b,qwen3.8:27b,deepseek-r1:70b

Resume: each model has its own per_circuit__<slug>.jsonl, and completed circuits are skipped automatically;
ollama responses are also cached on disk (core/llm.py), so repeated runs incur no extra cost or time.
"""
import argparse
import datetime
import json
import os
import random
import sys
import time
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from util import config as CFG            # noqa: E402
from util import decision as DEC          # noqa: E402
from util import paths                    # noqa: E402
from util import scores                   # noqa: E402
from llmVerification.prompt_builder import PromptBuilder       # noqa: E402
from llmVerification.result_analyzer import ResultAnalyzer    # noqa: E402
from llmVerification.core import llm as CLLM                  # noqa: E402
from llmVerification.core import metrics as MET               # noqa: E402

# Legacy DID (npz filename prefix) -> four families. Consistent with CATEGORY in core/config.py,
# except IWLS(22) and EPFL(23) are merged into one sub-dataset (both are purely benign graphs).
FAMILY = {}
for _i in range(4, 12):
    FAMILY[_i] = "TRIT-TC"
for _i in range(12, 16):
    FAMILY[_i] = "TRIT-TS"
for _i in range(17, 22):
    FAMILY[_i] = "Attrition"
FAMILY[22] = "IWLS&EPFL"
FAMILY[23] = "IWLS&EPFL"
FAMILIES = ["TRIT-TC", "TRIT-TS", "Attrition", "IWLS&EPFL"]
DEFAULT_MODELS = ["gpt-oss:120b", "qwen3.8:27b", "deepseek-r1:70b"]
KEYS = ("TPR", "Precision", "F1", "FPR", "GDR")

# Important: if thinking is enabled for qwen / gpt-oss, the CoT consumes the entire num_predict budget and the answer
# comes back empty (done_reason=length, text=""), which is an invalid call rather than a "conservative no-flip".
# deepseek-r1 is a reasoning model with forced thinking, so a larger budget is the only option;
# its output is about 1.1k tokens at the median, so 8192 is enough.
#
# [2026-11-12 empirical correction] ollama 0.40.14 does **not honor `think:false`** for gpt-oss:120b
# (empirically, both think=false and the <think></think> prompt workaround still produce thinking;
#   with the real prompt, thinking is 23k-26k characters / ~7.5k tokens).
#   => gpt-oss must run with thinking enabled, so num_predict must be raised to 16384
#   (empirically the truncation point is near 8192; 23% of calls had done_reason=length with empty text => 23% invalid calls).
NUM_PREDICT_BY_MODEL = {
    "gpt-oss:120b": 16384,       # thinking cannot be disabled => give enough budget to avoid length truncation
    "deepseek-r1:70b": 8192,     # R1 forces thinking
}
THINK_BY_MODEL = {
    "gpt-oss:120b": False,
    "qwen3.8:27b": False,
    "deepseek-r1:70b": None,
}


def did_of(g):
    return int(os.path.basename(g["npz"]).split("_")[0])


def idx_of(g):
    return int(os.path.basename(g["npz"]).split("_")[1].split(".")[0])


def did_to_pyg(cfg):
    """Legacy DID (npz filename prefix) -> PyG dataset directory name. htdet did = legacy did + 229."""
    return {int(k) - 229: v
            for k, v in cfg["dataset"]["test"]["dids"].items()}


def pyg_graph(cfg, did, idx, mapping, cache):
    """Fetch one graph by (did, idx) from the collated file of the PyG InMemoryDataset.

    Verified: the fname / node count of npz <did>_<idx>.npz matches PyG dataset[idx] exactly.
    Only columns 10/11 (pb0/pb1), edge_index, indexHashGate, and file are loaded;
    gateText/edge_attr are untouched to avoid expanding the full 200 MB dataset.
    """
    import torch
    name = mapping[did]
    if name not in cache:
        p = os.path.join(paths.resolve(cfg["_paths"]["pyg"]), name,
                         "processed", "VerilogDataSet.dataset")
        col, sl = torch.load(p, map_location="cpu", weights_only=False)
        cache[name] = (col, sl)
    col, sl = cache[name]
    i = int(idx)
    xa, xb = int(sl["x"][i]), int(sl["x"][i + 1])
    ea, eb = int(sl["edge_index"][i]), int(sl["edge_index"][i + 1])
    idx_hash = col.indexHashGate[i]
    if idx_hash and isinstance(idx_hash[0], (list, tuple)):
        idx_hash = idx_hash[0]
    f = col.file[i]
    if isinstance(f, (list, tuple)):
        f = f[0]
    return dict(x=np.asarray(col.x[xa:xb].numpy(), dtype=np.float64),
                ei=np.asarray(col.edge_index[:, ea:eb].numpy(), dtype=np.int64),
                idx_hash=[str(v) for v in idx_hash], file=str(f))


def sample_graphs(gs, n_per_family, seed, benign_all_detected=False, dparams=None,
                  only_with_cand=False):
    """Four-family sampling.

    With benign_all_detected=True, subsets whose **entire family has y all zeros (purely benign)** are not sampled;
    instead, all graphs in that family with >0 nodes flagged as trojans by Stage-1 (GNN + frozen decision) are included.
    Rationale: prompts for benign graphs rely entirely on candidate gates selected by decide(); if a graph has 0 candidates,
    the prompt has no verification context and nothing to review (empirically flips are always 0),
    making it an invalid "negative control" sample that just wastes 20 runs.

    With only_with_cand=True, the same is done for **all families**: first sample with the original seed (to stay comparable
    with existing results), then drop graphs with 0 `decide()` candidates. These graphs have nothing to review in the prompt
    (empty context / only a "not detected" hint), so generating a prompt is meaningless.
    Note: this is **filtering**, not re-sampling; the seed is unchanged => the retained circuits are identical one-by-one to before.
    """
    by = defaultdict(list)
    for g in gs:
        by[FAMILY.get(did_of(g), "OTHER")].append(g)
    rnd = random.Random(seed)
    picked = []
    info = {}
    for fam in FAMILIES:
        pool = sorted(by.get(fam, []), key=lambda g: (g["name"], g["rel"]))
        all_benign = bool(pool) and all(int(np.asarray(g["y"]).sum()) == 0 for g in pool)
        if benign_all_detected and all_benign:
            det = []
            for g in pool:
                if int(DEC.decide(g["s"], g["ei"], dparams)[0].sum()) > 0:
                    det.append(g)
            pick = det
            print("[sample] %-12s pool=%4d all benign => no sampling, "
                  "include all %d graphs flagged as trojans by Stage-1" % (fam, len(pool), len(pick)),
                  flush=True)
            info[fam] = dict(pool=len(pool), picked=len(pick), mode="all_detected",
                             n_detected=len(pick),
                             dids=sorted(set(did_of(g) for g in pick)),
                             circuits=[g["npz"] for g in pick])
            picked.extend(pick)
            continue
        pick = rnd.sample(pool, min(n_per_family, len(pool)))
        if only_with_cand:
            keep = []
            for g in pick:
                if int(DEC.decide(g["s"], g["ei"], dparams)[0].sum()) > 0:
                    keep.append(g)
            ndrop = len(pick) - len(keep)
            pick = keep
        else:
            ndrop = 0
        picked.extend(pick)
        info[fam] = dict(pool=len(pool), picked=len(pick),
                         mode="random" if not only_with_cand else "random_with_cand",
                         n_dropped_no_cand=ndrop,
                         dids=sorted(set(did_of(g) for g in pick)),
                         circuits=[g["npz"] for g in pick])
        print("[sample] %-12s pool=%4d picked=%d%s dids=%s"
              % (fam, len(pool), len(pick),
                 (" (%d graphs with 0 candidates dropped)" % ndrop) if ndrop else "",
                 info[fam]["dids"]), flush=True)
    return picked, info


def prepare(cfg, picked, variant, lang, tag, context="full", pred_override=None):
    """Stage-1 frozen decision + context/subgraph construction + prompt persistence.

    Done once; all three models share the same prompts. With context=full, the nbhd neighborhood subgraph from core.subgraph is reused
    (gate types, connections, SP0/SP1/St, Fanout), which is a prerequisite for the strict_shot evidence clauses to take effect;
    light has only gate names + Pred + Confidence, so the LLM cannot provide evidence.

    pred_override (added 2026-11-14, **default None = byte-for-byte equivalent**):
      {npz filename: node-level 0/1 label array}. Only passed by the new experiment chain llmVerification.pipeline
      under the "stage1 = pure model score>=0.99" criterion; the paper reproduction chain does not pass it and still uses
      DEC.decide() frozen decisions, with behavior exactly as before this parameter was added.
      The injection covers four places — subgraph seeds, context, cand_ids, and items["gnn_pred"] —
      ensuring the prompt and the subsequent statistics read the same set of Stage-1 labels.
    """
    d = DEC.normalize(cfg["sota"]["decision"])
    pb = PromptBuilder(
        cfg, variant=variant, langs=[lang],
        out_zh=os.path.join(cfg["_paths"]["prompts_zh"], tag, lang),
        out_en=os.path.join(cfg["_paths"]["prompts_en"], tag, lang))
    mapping = did_to_pyg(cfg) if context == "full" else {}
    cache, sb = {}, None
    if context == "full":
        from llmVerification.core import subgraph as SG
        sb = SG.SubgraphBuilder()
    n_fallback = 0
    items = []
    for g in picked:
        t0 = time.perf_counter()
        if pred_override is not None:
            import numpy as _np
            gnn_pred = _np.asarray(pred_override[g["npz"]], dtype=_np.int8)
        else:
            gnn_pred = DEC.decide(g["s"], g["ei"], d)[0].astype(np.int8)
        t1 = time.perf_counter()

        ctx_text, name_to_id, cstat = "", {}, {}
        cand_ids, ctx_ids = [], []
        if context == "full":
            try:
                from llmVerification.core import netlist as NL
                gd = pyg_graph(cfg, did_of(g), idx_of(g), mapping, cache)
                nf = NL.NetlistInfo(gd["file"])
                p0 = gd["x"][:, -3].astype(np.float64)
                p1 = gd["x"][:, -2].astype(np.float64)
                st = np.exp(-2.0 * p0 * p1)        # paper's St definition
                built = sb.build(gd["idx_hash"], g["s"], gnn_pred.astype(int),
                                 gd["ei"], nf, st_arr=st, p0_arr=p0, lang=lang)
                ctx_text = built["text"]
                name_to_id = built["name_to_id"]
                cand_ids = list(built["cand_ids"])
                ctx_ids = list(built["ctx_ids"])
                cstat = dict(context_mode="full",
                             n_context=int(built["n_ctx"]),
                             n_candidates=int(built["n_cand"]),
                             truncated=bool(built["truncated_cand"] or
                                            built["truncated_ctx"]))
                # When the frozen decision selects no candidate (e.g., the purely benign IWLS&EPFL family), the subgraph
                # context is empty. With no gate to cite, "per-gate evidence" has no target and the model can spin
                # indefinitely (deepseek-r1 was observed running a single item for a full 8 hours).
                # Provide an explicit exit line: if there are no candidates, output {}.
                if int(built["n_cand"]) == 0:
                    note = ("# Note: after Stage-1 (GNN + frozen decision) pruning, this circuit has no "
                            "candidate gate flagged as RNT, and the verification context is empty. "
                            "If you also cannot point to missed-detection evidence from an empty context, "
                            "please output {} directly.")
                    ctx_text = (ctx_text.rstrip("\n") + "\n\n" + note).strip()
                    cstat["empty_candidates"] = True
            except Exception as exc:
                n_fallback += 1
                print("[prepare][WARN] %s full subgraph failed (%s), falling back to lightweight context"
                      % (g["npz"], str(exc)[:120]), flush=True)
        if not cstat:                              # light, or full failed
            ctx_text, name_to_id, cstat = pb.build_context(g, gnn_pred)
            cand_ids = np.flatnonzero(gnn_pred).tolist()
            ctx_ids = list(name_to_id.values())
        t2 = time.perf_counter()

        cname = g["name"] + "__" + g["npz"].replace(".npz", "")
        files = pb.build(cname, ctx_text, name_to_id, langs=[lang], tag="")
        with open(files[lang], "r", encoding="utf-8") as fh:
            text = fh.read()
        t3 = time.perf_counter()
        items.append(dict(
            g=g, gnn_pred=gnn_pred, name_to_id=name_to_id, text=text,
            ctx_ids=ctx_ids, cand_ids=cand_ids,
            cstat=cstat, circuit=cname, did=did_of(g),
            family=FAMILY.get(did_of(g), "OTHER"),
            t_stage1=t1 - t0, t_subgraph=t2 - t1, t_prompt=t3 - t2,
            n_context=int(cstat.get("n_context", 0)),
            n_candidates=int(cstat.get("n_candidates", 0)),
            n_prompt_chars=len(text)))
    if n_fallback:
        print("[prepare][WARN] full subgraph fallback on %d/%d graphs" % (n_fallback, len(picked)),
              flush=True)
    return items


def run_model(model, items, cfg, out_dir, args):
    think = THINK_BY_MODEL.get(model, None)
    if args.think == "on":
        think = True
    elif args.think == "off":
        think = False
    num_predict = args.num_predict
    num_predict = max(num_predict, NUM_PREDICT_BY_MODEL.get(model, 0))
    client = CLLM.OllamaClient(
        model, url=cfg["sota"]["stage2"]["ollama_url"],
        num_ctx=args.num_ctx, num_predict=num_predict,
        temperature=0.0, seed=args.seed_llm, think=think,
        timeout=args.timeout, retries=args.retries,
        cache_dir=os.path.join(cfg["_paths"]["llm_cache"], "llm", CLLM.slug(model)),
        use_cache=True)
    print("[llm] %-22s think=%s  num_predict=%d"
          % (model, think, num_predict), flush=True)
    healthy, tags = client.healthy()
    print("[llm] %-22s healthy=%s" % (model, healthy), flush=True)
    if not healthy:
        raise RuntimeError("Model %s unavailable; ollama tags=%s" % (model, tags[:8]))
    t_warm = client.warmup()
    print("[llm] %-22s warmup=%.1fs  num_ctx=%d  num_predict=%d"
          % (model, t_warm, args.num_ctx, num_predict), flush=True)

    an = ResultAnalyzer(cfg, out_dir=out_dir)
    rec_path = os.path.join(out_dir, "per_circuit__%s.jsonl" % CLLM.slug(model))
    redo = set(getattr(args, "redo_families", None) or [])
    if redo and os.path.isfile(rec_path):
        # jsonl is append-written; old records for the specified families must be removed before re-running,
        # otherwise aggregate will double-count.
        keep, n_drop = [], 0
        with open(rec_path, "r", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                if r.get("family") in redo:
                    n_drop += 1
                else:
                    keep.append(line.rstrip("\n"))
        with open(rec_path, "w", encoding="utf-8") as fh:
            if keep:
                fh.write("\n".join(keep) + "\n")
        print("[llm] %-22s purge %d old records (families=%s)"
              % (model, n_drop, ",".join(sorted(redo))), flush=True)
    done = set()
    if not args.no_resume and os.path.isfile(rec_path):
        with open(rec_path, "r", encoding="utf-8") as fh:
            for line in fh:
                try:
                    done.add(json.loads(line)["circuit"])
                except Exception:
                    pass
    print("[llm] %-22s resume: %d/%d already done"
          % (model, len(done), len(items)), flush=True)

    fout = open(rec_path, "a", encoding="utf-8")
    t_start = time.time()
    n_new = 0
    for i, it in enumerate(items):
        if it["circuit"] in done:
            continue
        t0 = time.perf_counter()
        res = client.generate(it["text"])
        t1 = time.perf_counter()
        verdicts, pinfo = an.parse(res.get("text", ""))
        llm_pred, applied, fstat = an.apply(it["gnn_pred"], it["name_to_id"], verdicts)
        t2 = time.perf_counter()
        fs = an.flips(it["gnn_pred"], llm_pred, it["g"]["y"],
                      it["cand_ids"], it["ctx_ids"])
        gm = MET.circuit_metrics(it["gnn_pred"], it["g"]["y"])
        lm = MET.circuit_metrics(llm_pred, it["g"]["y"])
        y = np.asarray(it["g"]["y"])
        gp = np.asarray(it["gnn_pred"])
        rec = dict(
            model=model, circuit=it["circuit"], family=it["family"], did=it["did"],
            n_nodes=int(y.size), n_context=it["n_context"],
            n_candidates=it["n_candidates"], n_prompt_chars=it["n_prompt_chars"],
            gnn_metrics=gm, llm_metrics=lm,
            tn_gnn=int(((gp == 0) & (y == 0)).sum()),
            n_verdicts=len(verdicts or {}), n_applied=len(applied or {}),
            parse_mode=(pinfo or {}).get("parse_mode", ""),
            context_mode=(it["cstat"] or {}).get("context_mode", ""),
            timing=dict(
                t_stage1=it["t_stage1"], t_subgraph=it["t_subgraph"],
                t_prompt=it["t_prompt"],
                t_llm_wall=float(res.get("wall", 0.0)),
                t_llm_client=t1 - t0, t_parse=t2 - t1,
                t_load=float(res.get("t_load", 0.0)),
                t_prompt_eval=float(res.get("t_prompt_eval", 0.0)),
                t_eval=float(res.get("t_eval", 0.0)),
                n_in=int(res.get("n_in", 0)), n_out=int(res.get("n_out", 0)),
                cached=bool(res.get("cached", False)),
                ok=bool(res.get("ok", False)),
                done_reason=str(res.get("done_reason", "")),
                err=str(res.get("err", ""))),
        )
        rec.update({k: int(v) for k, v in fs.items()})
        fout.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
        fout.flush()
        n_new += 1
        if n_new % 5 == 0 or n_new == 1:
            el = time.time() - t_start
            # Denominator = the number of items actually to be run this round (with --only-families, done may contain other families)
            n_todo = len([it for it in items if it["circuit"] not in done])
            print("  [%s] %d/%d new  elapsed=%.0fs  last_wall=%.1fs  flips=%d"
                  % (model, n_new, n_todo, el,
                     rec["timing"]["t_llm_wall"], rec["n_flip"]), flush=True)
    fout.close()
    print("[llm] %-22s DONE new=%d total_elapsed=%.0fs"
          % (model, n_new, time.time() - t_start), flush=True)
    return rec_path


# ---------------------------------------------------------------- Summary
def _sum(rs, k):
    return sum(int(r.get(k, 0) or 0) for r in rs)


def _mean(rs, k):
    v = [float(r.get("timing", {}).get(k, 0.0) or 0.0) for r in rs]
    return float(np.mean(v)) if v else 0.0


def aggregate(rs):
    n_flip = _sum(rs, "n_flip")
    p2n = _sum(rs, "n_pos2neg")
    n2p = _sum(rs, "n_neg2pos")
    cp2n = _sum(rs, "correct_pos2neg")     # remove FP (correct)
    wp2n = _sum(rs, "wrong_pos2neg")       # delete TP (wrong)
    cn2p = _sum(rs, "correct_neg2pos")     # recover FN (correct)
    wn2p = _sum(rs, "wrong_neg2pos")       # add FP (wrong)
    correct, wrong = cp2n + cn2p, wp2n + wn2p
    n_correct_s1 = _sum(rs, "tp_gnn") + _sum(rs, "tn_gnn")
    n_nodes = _sum(rs, "n_nodes")

    fam = defaultdict(lambda: {"gnn": [], "llm": []})
    for r in rs:
        fam[r["family"]]["gnn"].append(r["gnn_metrics"])
        fam[r["family"]]["llm"].append(r["llm_metrics"])
    fa = {k: dict(gnn=MET.aggregate_family(v["gnn"]),
                  llm=MET.aggregate_family(v["llm"])) for k, v in fam.items()}
    dids = sorted(fa)

    def macro(ph):
        return MET.macro_over({d: fa[d][ph] for d in dids}, dids, keys=KEYS)

    s1, s2 = macro("gnn"), macro("llm")
    out = dict(
        n_circuits=len(rs), n_nodes=n_nodes,
        n_flip=n_flip, n_pos2neg=p2n, n_neg2pos=n2p,
        correct_pos2neg=cp2n, wrong_pos2neg=wp2n,
        correct_neg2pos=cn2p, wrong_neg2pos=wn2p,
        correct_flip=correct, wrong_flip=wrong, net_benefit=correct - wrong,
        wrong_flip_rate_among_flips=(wrong / n_flip if n_flip else 0.0),
        correct_flip_rate_among_flips=(correct / n_flip if n_flip else 0.0),
        wrong_flip_rate_among_s1_correct=(wrong / n_correct_s1 if n_correct_s1 else 0.0),
        wrong_flip_per_1k_nodes=(1000.0 * wrong / n_nodes if n_nodes else 0.0),
        wrong_rate_pos2neg=(wp2n / p2n if p2n else 0.0),
        wrong_rate_neg2pos=(wn2p / n2p if n2p else 0.0),
        n_correct_stage1=n_correct_s1,
        stage1_macro=s1, stage2_macro=s2,
        delta={k: float(s2.get(k, float("nan"))) - float(s1.get(k, float("nan")))
               for k in KEYS},
        timing_mean_s=dict(
            t_stage1=_mean(rs, "t_stage1"), t_subgraph=_mean(rs, "t_subgraph"),
            t_prompt=_mean(rs, "t_prompt"),
            t_llm_wall=_mean(rs, "t_llm_wall"), t_llm_client=_mean(rs, "t_llm_client"),
            t_parse=_mean(rs, "t_parse"), t_load=_mean(rs, "t_load"),
            t_prompt_eval=_mean(rs, "t_prompt_eval"), t_eval=_mean(rs, "t_eval")),
        tokens_mean=dict(n_in=float(np.mean([int(r["timing"]["n_in"]) for r in rs])) if rs else 0.0,
                         n_out=float(np.mean([int(r["timing"]["n_out"]) for r in rs])) if rs else 0.0),
        n_cached=sum(1 for r in rs if r["timing"].get("cached")),
        n_llm_fail=sum(1 for r in rs if not r["timing"].get("ok")),
        n_length_trunc=sum(1 for r in rs if r["timing"].get("done_reason") == "length"),
        n_empty_verdict=sum(1 for r in rs if r.get("n_verdicts", 0) == 0),
        families=sorted(set(r["family"] for r in rs)),
    )
    return out


def load_records(out_dir, models):
    recs = []
    for m in models:
        p = os.path.join(out_dir, "per_circuit__%s.jsonl" % CLLM.slug(m))
        if not os.path.isfile(p):
            continue
        with open(p, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        recs.append(json.loads(line))
                    except Exception:
                        pass
    return recs


def fmt_pct(x):
    return "%.2f%%" % (100.0 * float(x))


def write_report(out_dir, summary, models, args, sample_info, cfg):
    lines = ["# st075 Frozen Decision -> LLM Correction Evaluation (%s)" % summary["tag"], "",
             "> Stage-1 = frozen decision from `trojanScope_code/config/sota.yaml` "
             "`M1=18 M2=300 rho=0.6 kmin=4 T=3`; Stage-2 = LLM overwrites labels for gates in the context, "
             "all others keep their original decision. All three models share the same sampled circuits and the same prompts.", "",
             "- Sampling: randomly sample %d circuits per sub-dataset, seed=%d; prompt variant `%s` / language `%s` / context `%s`"
             % (args.n_per_family, args.seed, args.variant, args.lang, args.context),
             "- ollama: `num_ctx=%d`, `num_predict=%d`, `temperature=0`"
             % (args.num_ctx, args.num_predict),
             "- Models: %s" % ", ".join(models), "",
             "## 1. Flip statistics (core: a \"conservative correction\" should mean few wrong flips and correct flips dominating)", "",
             "| Model | Family | Circuits | Total flips | Pos->Neg | Neg->Pos | Correct flips | Wrong flips | "
             "Wrong share among flips | Wrong flips / S1 correct nodes | Net benefit |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]

    by = summary["by_model_family"]
    for m in models:
        if (m + "|ALL") not in by:
            continue
        for fam in FAMILIES + ["ALL"]:
            k = m + "|" + fam
            if k not in by:
                continue
            a = by[k]
            label = "**Total**" if fam == "ALL" else fam
            lines.append("| %s | %s | %d | %d | %d | %d | %d | %d | %s | %s | %+d |"
                         % (m, label, a["n_circuits"], a["n_flip"],
                            a["n_pos2neg"], a["n_neg2pos"], a["correct_flip"],
                            a["wrong_flip"], fmt_pct(a["wrong_flip_rate_among_flips"]),
                            fmt_pct(a["wrong_flip_rate_among_s1_correct"]),
                            a["net_benefit"]))
    lines += ["",
              "> Metric notes: `correct flips` = remove FP (correct_pos2neg) + recover FN (correct_neg2pos); "
              "`wrong flips` = delete TP (wrong_pos2neg) + add FP (wrong_neg2pos), "
              "i.e. the absolute count of \"LLM changing an originally correct label into a wrong one\". "
              "`Wrong share among flips` = wrong flips / total flips; `Wrong flips / S1 correct nodes` = "
              "wrong flips / number of nodes Stage-1 got right (TP+TN); `Net benefit` = correct flips - wrong flips.", ""]
    n_trunc = sum(by[m + "|ALL"]["n_length_trunc"]
                  for m in models if (m + "|ALL") in by)
    if n_trunc:
        lines += ["> **Invalid-call warning**: a total of %d calls had `done_reason=length`, i.e. thinking "
                  "consumed the entire generation budget and the answer was truncated (`text` empty). "
                  "Such circuits are not \"conservative no-flip\" but failed calls; they should be excluded or re-run "
                  "in the statistics (this run disabled thinking for qwen/gpt-oss to avoid the issue)." % n_trunc, ""]
    lines += ["## 2. Four-quadrant breakdown (totals)", "",
              "| Model | Remove FP | Delete TP | Recover FN | Add FP | Pos->Neg error rate | Neg->Pos error rate |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for m in models:
        if (m + "|ALL") not in by:
            continue
        a = by[m + "|ALL"]
        lines.append("| %s | %d | %d | %d | %d | %s | %s |"
                     % (m, a["correct_pos2neg"], a["wrong_pos2neg"],
                        a["correct_neg2pos"], a["wrong_neg2pos"],
                        fmt_pct(a["wrong_rate_pos2neg"]),
                        fmt_pct(a["wrong_rate_neg2pos"])))
    lines += ["", "## 3. Mean per-stage time (seconds / circuit)", "",
              "| Model | Stage-1 classification | Subgraph/context | Template building | LLM solve (wall) | LLM client | "
              "Parse & write-back | prefill | decode | Mean input/output tokens | Cache hits | Failures | length truncation |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for m in models:
        if (m + "|ALL") not in by:
            continue
        a = by[m + "|ALL"]
        t, tk = a["timing_mean_s"], a["tokens_mean"]
        lines.append("| %s | %.3f | %.3f | %.3f | %.2f | %.2f | %.4f | %.2f | %.2f | %.0f / %.0f | %d | %d | %d |"
                     % (m, t["t_stage1"], t["t_subgraph"], t["t_prompt"],
                        t["t_llm_wall"], t["t_llm_client"], t["t_parse"],
                        t["t_prompt_eval"], t["t_eval"], tk["n_in"], tk["n_out"],
                        a["n_cached"], a["n_llm_fail"], a["n_length_trunc"]))
    lines += ["",
              "> `Stage-1 classification` = read npz scores + frozen decision `decide()` "
              "(reuse the one forward pass for this weight, no re-forward); `Subgraph/context` = fetch gate names/features "
              "from PyG and build the nbhd neighborhood subgraph; `Template building` = bilingual template assembly + "
              "persistence (shared by all three models, counted once); `LLM solve` uses the real wall time returned by "
              "ollama, `client` includes cache reads and HTTP overhead. Models were warmed up first, so initial loading "
              "time does not pollute the timing.", "",
              "## 4. Stage-1 / Stage-2 metrics (three-family equal-weight macro average)", "",
              "| Model | Metric set | TPR | Precision | F1 | FPR | GDR |",
              "|---|---|---:|---:|---:|---:|---:|"]
    for m in models:
        if (m + "|ALL") not in by:
            continue
        a = by[m + "|ALL"]
        for label, key in (("Stage-1", "stage1_macro"), ("Stage-2", "stage2_macro")):
            v = a[key]
            lines.append("| %s | %s | %s | %s | %s | %s | %s |"
                         % (m, label, fmt_pct(v.get("TPR", 0)),
                            fmt_pct(v.get("Precision", 0)), fmt_pct(v.get("F1", 0)),
                            fmt_pct(v.get("FPR", 0)), fmt_pct(v.get("GDR", 0))))
    lines += ["", "## 5. Sampling list", "", "```json",
              json.dumps(sample_info, ensure_ascii=False, indent=2), "```", "",
              "## 6. Run metadata", "", "```json",
              json.dumps(dict(sota=cfg["sota"].get("sota"),
                              ckpt=cfg.get("_ckpt", ""),
                              decision=cfg["sota"]["decision"],
                              score_dir=summary["score_dir"],
                              generated=summary["generated"]),
                         ensure_ascii=False, indent=2), "```", ""]
    p = os.path.join(out_dir, "report.md")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return p


def main(argv=None):
    ap = argparse.ArgumentParser("st075 LLM correction evaluation")
    ap.add_argument("--sota", default=None)
    ap.add_argument("--tag", default="")
    ap.add_argument("--score-dir", default="")
    ap.add_argument("--n-per-family", type=int, default=20)
    ap.add_argument("--seed", type=int, default=2031)
    ap.add_argument("--seed-llm", type=int, default=0)
    ap.add_argument("--models", default=",".join(DEFAULT_MODELS))
    ap.add_argument("--lang", default="zh")
    ap.add_argument("--variant", default="strict_shot")
    ap.add_argument("--context", choices=["full", "light"], default="full",
                    help="full=PyG nbhd neighborhood subgraph (with gate types/connections/St/Fanout); light=gate names + confidence only")
    ap.add_argument("--num-ctx", type=int, default=65536)
    ap.add_argument("--num-predict", type=int, default=8192)
    ap.add_argument("--think", choices=["auto", "on", "off"], default="auto",
                    help="auto=per-model dispatch (qwen/gpt-oss off, deepseek-r1 keeps it)")
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--no-resume", action="store_true")
    ap.add_argument("--summarize-only", action="store_true")
    ap.add_argument("--only-families", default="",
                    help="only run specified families (comma-separated, e.g. 'IWLS&EPFL'); empty=all four families")
    ap.add_argument("--redo-families", default="",
                    help="purge old records for these families and re-run (required after changing the prompt)")
    ap.add_argument("--benign-all-detected", action="store_true",
                    help="do not sample purely benign families: only build prompts for graphs where the Stage-1 frozen decision flags trojan nodes")
    ap.add_argument("--only-with-cand", action="store_true",
                    help="drop graphs with 0 `decide()` candidates in all families (no trojan detected => no prompt generated)")
    args = ap.parse_args(argv)
    args.only_families = [x.strip() for x in args.only_families.split(",") if x.strip()]
    args.redo_families = [x.strip() for x in args.redo_families.split(",") if x.strip()]

    cfg = CFG.load_sota(args.sota)
    tag = args.tag or ("llm_eval_st075_%s" % datetime.date.today().strftime("%Y%m%d"))
    out_dir = paths.ensure(os.path.join(cfg["_paths"]["llm_results"], tag))
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    score_dir = args.score_dir or os.path.join(cfg["_paths"]["scores"], cfg["model"]["tag"])

    print("=" * 78, flush=True)
    print("st075 LLM correction evaluation  tag=%s  model=%s  variant=%s/%s  context=%s"
          % (tag, cfg["model"]["name"], args.variant, args.lang, args.context),
          flush=True)
    print("  score_dir  %s" % paths.resolve(score_dir), flush=True)
    print("  decision   %s" % cfg["sota"]["decision"], flush=True)
    print("  models     %s" % models, flush=True)
    print("=" * 78, flush=True)

    if not args.summarize_only:
        gs = scores.load_graphs(score_dir)
        picked, sample_info = sample_graphs(
            gs, args.n_per_family, args.seed,
            benign_all_detected=getattr(args, "benign_all_detected", False),
            dparams=DEC.normalize(cfg["sota"]["decision"]),
            only_with_cand=getattr(args, "only_with_cand", False))
        with open(os.path.join(out_dir, "sample.json"), "w", encoding="utf-8") as fh:
            json.dump(sample_info, fh, ensure_ascii=False, indent=2)
        items = prepare(cfg, picked, args.variant, args.lang, tag, args.context)
        if args.only_families:
            items = [it for it in items if it["family"] in args.only_families]
            print("[prepare] --only-families=%s => %d items"
                  % (",".join(args.only_families), len(items)), flush=True)
        print("[prepare] %d prompts built, mean |prompt|=%d chars, "
              "mean t_stage1=%.3fs, mean t_subgraph=%.3fs, mean t_prompt=%.3fs, "
              "mean n_context=%.1f"
              % (len(items),
                 int(np.mean([i["n_prompt_chars"] for i in items])),
                 float(np.mean([i["t_stage1"] for i in items])),
                 float(np.mean([i["t_subgraph"] for i in items])),
                 float(np.mean([i["t_prompt"] for i in items])),
                 float(np.mean([i["n_context"] for i in items]))), flush=True)
        for m in models:
            run_model(m, items, cfg, out_dir, args)
    else:
        sample_path = os.path.join(out_dir, "sample.json")
        sample_info = (json.load(open(sample_path, encoding="utf-8"))
                       if os.path.isfile(sample_path) else {})

    recs = load_records(out_dir, models)
    print("[summary] %d records" % len(recs), flush=True)
    by = {}
    for m in models:
        rm = [r for r in recs if r["model"] == m]
        if not rm:
            continue
        by[m + "|ALL"] = aggregate(rm)
        for fam in FAMILIES:
            rf = [r for r in rm if r["family"] == fam]
            if rf:
                by[m + "|" + fam] = aggregate(rf)
    summary = dict(tag=tag, generated=datetime.datetime.now().isoformat(),
                   score_dir=paths.resolve(score_dir), n_records=len(recs),
                   models=models, by_model_family=by,
                   config=dict(n_per_family=args.n_per_family, seed=args.seed,
                               variant=args.variant, lang=args.lang,
                               context=args.context, think=args.think,
                               benign_all_detected=bool(
                                   getattr(args, "benign_all_detected", False)),
                               only_with_cand=bool(
                                   getattr(args, "only_with_cand", False)),
                               num_ctx=args.num_ctx, num_predict=args.num_predict))
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2, default=str)
    rp = write_report(out_dir, summary, models, args, sample_info, cfg)
    print("[summary] DONE -> %s" % out_dir, flush=True)
    print("[summary] report -> %s" % rp, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
