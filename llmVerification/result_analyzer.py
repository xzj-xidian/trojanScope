# -*- coding: utf-8 -*-
"""result_analyzer.py — parses LLM verdicts, writes labels back, and recomputes final metrics.

Reuses core/parse.py (verdict parsing), core/fuse.py (write-back and four-quadrant flip),
and core/metrics.py (per-circuit / per-family / macro averages), consistent with the original HTDet/llmVerification.
"""
import json
import os
from collections import defaultdict

import numpy as np

from util import paths


class ResultAnalyzer(object):
    def __init__(self, cfg, out_dir=None):
        self.cfg = cfg
        self.out_dir = paths.ensure(out_dir or cfg["_paths"]["llm_results"])
        self._parse = None
        self._fuse = None
        self._met = None

    def _core(self):
        if self._parse is None:
            from .core import parse as P, fuse as F, metrics as M
            self._parse, self._fuse, self._met = P, F, M
        return self._parse, self._fuse, self._met

    def parse(self, text):
        """Raw LLM output -> {anonymous gate name: 0/1}."""
        P, _, _ = self._core()
        if not text:
            return {}, {"n_verdicts": 0, "parse_mode": "rule_only"}
        try:
            verdicts, info = P.parse_verdicts(text)
            info = dict(info) if isinstance(info, dict) else {"parse_mode": str(info)}
            # `{}` is a **valid empty diff** (the model explicitly indicates that no gate should be flipped); previously it
            # shared parse_mode=none with "parse failed", misreading "conservative no-flip" as "call failed". Handle empty separately here.
            if (not verdicts and info.get("parse_mode") in ("none", "rule_only")
                    and "{}" in (text or "").replace(" ", "").replace("\n", "")):
                info["parse_mode"] = "empty"
            return dict(verdicts or {}), info
        except Exception as exc:
            return {}, {"n_verdicts": 0, "parse_mode": "error", "error": str(exc)}

    def apply(self, gnn_pred, name_to_id, verdicts):
        """Write back LLM verdicts; gates absent from the context keep their original Stage-1 decision."""
        _, F, _ = self._core()
        pred, applied, stat = F.apply_verdicts(np.asarray(gnn_pred),
                                               name_to_id, verdicts)
        return np.asarray(pred), applied, stat

    def flips(self, gnn_pred, llm_pred, y, cand_ids, ctx_ids):
        _, F, _ = self._core()
        return F.flip_stats(gnn_pred, llm_pred, y, cand_ids, ctx_ids)

    def analyze(self, rows, tag=""):
        """rows: one dict per graph with (circuit, family, y, gnn_pred, llm_pred, ...)."""
        _, _, M = self._core()
        fam = defaultdict(lambda: {"gnn": [], "llm": []})
        per = []
        for r in rows:
            y = np.asarray(r["y"])
            gp = np.asarray(r["gnn_pred"])
            lp = np.asarray(r["llm_pred"])
            gm, lm = M.circuit_metrics(gp, y), M.circuit_metrics(lp, y)
            f = r.get("family", r["circuit"].split("_")[0])
            fam[f]["gnn"].append(gm)
            fam[f]["llm"].append(lm)
            per.append(dict(circuit=r["circuit"], family=f, n=int(y.size),
                            gnn=gm, llm=lm,
                            n_flip=int((gp != lp).sum()),
                            n_applied=r.get("n_applied", 0),
                            n_verdicts=r.get("n_verdicts", 0)))
        fam_agg = {k: dict(gnn=M.aggregate_family(v["gnn"]),
                           llm=M.aggregate_family(v["llm"])) for k, v in fam.items()}
        dids = sorted(fam_agg)
        keys = ("TPR", "Precision", "F1", "FPR", "GDR")

        def macro(phase):
            return M.macro_over({d: fam_agg[d][phase] for d in dids}, dids, keys=keys)

        summary = dict(
            tag=tag, n_graphs=len(rows),
            stage1_macro=macro("gnn"), stage2_macro=macro("llm"),
            families=fam_agg, per_circuit=per,
            delta={k: (macro("llm").get(k, float("nan")) -
                       macro("gnn").get(k, float("nan")))
                   for k in keys},
            note="Stage-1 = frozen decision node classification; Stage-2 = final statistics after LLM correction. "
                 "Under the no-llm baseline both are identical, used to verify the chain is wired through.",
        )
        return summary

    def write(self, summary, rows, tag="", extra=None):
        out = paths.ensure(os.path.join(self.out_dir, tag) if tag else self.out_dir)
        with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as fh:
            json.dump(summary, fh, ensure_ascii=False, indent=2, default=str)
        with open(os.path.join(out, "record.jsonl"), "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps({k: v for k, v in r.items()
                                    if k not in ("y", "gnn_pred", "llm_pred")},
                                   ensure_ascii=False, default=str) + "\n")
        lines = ["### Stage-2 Final Statistics (%s)" % (tag or "run"), "",
                 "| Metric | TPR(%) | Precision(%) | F1(%) | FPR(%) | GDR(%) |",
                 "|---|---|---|---|---|---|"]
        for label, key in (("Stage-1 frozen decision", "stage1_macro"),
                           ("Stage-2 LLM correction", "stage2_macro")):
            m = summary[key]
            lines.append("| %s | %.2f | %.2f | %.2f | %.4f | %.2f |"
                         % (label, 100 * float(m.get("TPR", 0)),
                            100 * float(m.get("Precision", 0)),
                            100 * float(m.get("F1", 0)),
                            100 * float(m.get("FPR", 0)),
                            100 * float(m.get("GDR", 0))))
        lines += ["", "> TPR/Precision/F1/FPR/GDR are equal-weight macro averages over the three families (core.metrics.macro_over).",
                  "> no-llm baseline: empty LLM verdict, Stage-2 = Stage-1, used as a pipeline self-check."]
        if extra:
            lines += ["", "```json", json.dumps(extra, ensure_ascii=False, indent=2), "```"]
        with open(os.path.join(out, "final_table.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        return out
