# -*- coding: utf-8 -*-
"""scoring.py — the sole shared implementation of "answer -> write-back -> statistics" for both paths.

Deliberately does not redefine the statistics protocol: per_circuit records use the same schema as run_llm_eval.py,
and RE.aggregate() is called directly to obtain stage1/stage2 macro averages, four-quadrant flips, wrong-flip rates, and per-stage timing.
Thus results from open-source models, commercial agents, and the old paper reproduction chain all fall on the same yardstick.
"""
import json
import os
from collections import defaultdict

import numpy as np

from llmVerification import run_llm_eval as RE
from llmVerification.core import metrics as MET
from llmVerification.result_analyzer import ResultAnalyzer
from . import config as C

KEYS = ("TPR", "Precision", "F1", "FPR", "GDR")


def load_state(tag):
    """Read the model-independent state written by prepare; collecting statistics does not require re-running Stage-1 and subgraph construction."""
    P = C.paths_for(tag)
    with open(os.path.join(P["state"], "manifest.json"), encoding="utf-8") as fh:
        manifest = json.load(fh)
    with open(os.path.join(P["state"], "items.json"), encoding="utf-8") as fh:
        detail = json.load(fh)
    preds = np.load(os.path.join(P["state"], "preds.npz"))
    return manifest, detail, preds


def elapsed_from(text):
    """Extract self-reported elapsed time; the commercial agent path has no ollama timing, only this line."""
    import re
    m = re.search(r"ELAPSED_SECONDS\s*:\s*([0-9.]+)", text or "")
    return float(m.group(1)) if m else None


class Scorer(object):
    def __init__(self, cfg, state):
        self.cfg = cfg
        self.manifest, self.detail, self.preds = state
        self.an = ResultAnalyzer(cfg)
        self.by_id = {int(m["id"]): m for m in self.manifest["items"]}

    def score(self, nid, answer_text, timing=None, model="local", sink=None):
        """Convert one answer into a per_circuit record.

        sink (optional dict): additionally persist **LLM-corrected node-level labels** under keys ``l%04d``.
        The unified report rebuilds the three-level "ground truth / Stage-1 label / LLM label" details from this,
        so every statistic can be checked node by node (author's 2026-11-14 requirement).
        """
        m = self.by_id[int(nid)]
        d = self.detail[str(int(nid))]
        gp = self.preds["p%04d" % int(nid)]
        y = self.preds["y%04d" % int(nid)]
        t = dict(t_stage1=0.0, t_subgraph=0.0, t_prompt=0.0,
                 t_llm_wall=0.0, t_llm_client=0.0, t_parse=0.0,
                 t_load=0.0, t_prompt_eval=0.0, t_eval=0.0,
                 n_in=0, n_out=0, cached=False, ok=True,
                 done_reason="", err="")
        t.update(timing or {})

        verdicts, pinfo = self.an.parse(answer_text or "")
        llm_pred, applied, _ = self.an.apply(gp, d["name_to_id"], verdicts)
        if sink is not None:
            sink["l%04d" % int(nid)] = np.asarray(llm_pred, dtype=np.int8)
        fs = self.an.flips(gp, llm_pred, y, d["cand_ids"], d["ctx_ids"])
        gm = MET.circuit_metrics(gp, y)
        lm = MET.circuit_metrics(llm_pred, y)
        rec = dict(
            id=int(nid), model=model, circuit=m["circuit"], family=m["family"],
            did=m["did"], dataset=m.get("dataset", ""),
            n_nodes=int(y.size), n_context=m["n_context"],
            n_candidates=m["n_candidates"], n_prompt_chars=m["n_prompt_chars"],
            gnn_metrics=gm, llm_metrics=lm,
            tn_gnn=int(((gp == 0) & (y == 0)).sum()),
            n_verdicts=len(verdicts or {}), n_applied=len(applied or {}),
            parse_mode=(pinfo or {}).get("parse_mode", ""), context_mode="full",
            timing=t)
        rec.update({k: int(v) for k, v in fs.items()})
        return rec


def _family_flips(records):
    fam = defaultdict(lambda: defaultdict(int))
    for r in records:
        f = fam[r["family"]]
        for k in ("n_flip", "n_pos2neg", "n_neg2pos", "correct_pos2neg",
                  "wrong_pos2neg", "correct_neg2pos", "wrong_neg2pos",
                  "n_flip_on_cand", "n_flip_on_added"):
            f[k] += int(r.get(k, 0))
    return {k: dict(v) for k, v in fam.items()}


def finalize(tag, model, records, mode, labels=None):
    """Write per_circuit.jsonl / summary.json / labels.npz / report.md, and refresh the unified report.

    **Mandatory convention**: the end of every experiment path calls report.build_unified(tag),
    ensuring "this and every subsequent experiment" produces the same set of structured report templates.
    """
    P = C.paths_for(tag)
    out = os.path.join(P["results"], mode, C.model_dir(model))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "per_circuit.jsonl"), "w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
    if labels:
        np.savez_compressed(os.path.join(out, "labels.npz"), **labels)
    summary = RE.aggregate(records) if records else {"n_circuits": 0}
    summary["tag"] = tag
    summary["model"] = model
    summary["mode"] = mode
    summary["family_flips"] = _family_flips(records)
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2, default=str)

    s1, s2 = summary.get("stage1_macro", {}), summary.get("stage2_macro", {})
    lines = ["# Verification report — tag `%s` / %s / %s" % (tag, mode, model), "",
             "Circuits: %d / %s  " % (summary["n_circuits"],
                                      summary.get("stage1_macro", {}).get("n_families", "--")),
             "", "| Metric | Stage-1 | Stage-2 | Delta (pp) |", "|---|---:|---:|---:|"]
    for k in KEYS:
        a, b = s1.get(k, float("nan")), s2.get(k, float("nan"))
        lines.append("| %s | %s | %s | %s |" %
                     (k, MET.pct(a), MET.pct(b), MET.delta(a, b)))
    lines += ["", "## Label flips", "",
              "| Family | pos->neg | wrong | neg->pos | wrong | on cand. | on added |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for f, v in sorted(summary["family_flips"].items()):
        lines.append("| %s | %d | %d | %d | %d | %d | %d |" %
                     (f, v["n_pos2neg"], v["wrong_pos2neg"], v["n_neg2pos"],
                      v["wrong_neg2pos"], v["n_flip_on_cand"], v["n_flip_on_added"]))
    lines += ["", "- total flips: %d (pos->neg %d / neg->pos %d)" %
              (summary.get("n_flip", 0), summary.get("n_pos2neg", 0),
               summary.get("n_neg2pos", 0)),
              "- wrong flips: %d / %d correct stage-1 labels (%.6f%%, %.3f per 1k nodes)" %
              (summary.get("wrong_flip", 0), summary.get("n_correct_stage1", 0),
               100.0 * summary.get("wrong_flip_rate_among_s1_correct", 0.0),
               summary.get("wrong_flip_per_1k_nodes", 0.0)),
              "- mean wall-clock per call: %.2f s" %
              summary.get("timing_mean_s", {}).get("t_llm_wall", 0.0), ""]
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    try:
        from . import report as R
        R.build_unified(tag)
    except Exception as exc:                      # report failure does not block the experiment itself
        print("[scoring][WARN] unified report refresh failed (run the report subcommand later): %s"
              % str(exc)[:200], flush=True)
    return summary, out
