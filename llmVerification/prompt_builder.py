# -*- coding: utf-8 -*-
"""prompt_builder.py — builds Chinese/English prompts from Stage-1 classification results.

Migrated from HTDet/llmVerification/prompts.py (core/prompts.py); this project only:
  1) builds candidate-gate context text from Stage-1 node scores/verdicts;
  2) calls core.prompts.build_prompt to assemble bilingual prompts;
  3) writes out one prompt per circuit to prompt_zh/ and prompt_en/, returning the gate-name -> node-id mapping.

When --with-graphs is set, the full neighborhood subgraph from core.subgraph.SubgraphBuilder is preferred;
if PyG gate names/features are missing, it automatically falls back to the lightweight context and marks context_mode in the result.
"""
import json
import os

from util import paths

try:
    from . import core
except Exception:                       # allow importing this file standalone
    core = None


def _core_prompts():
    from .core import prompts as PB
    return PB


class PromptBuilder(object):
    def __init__(self, cfg, variant=None, langs=None, out_zh=None, out_en=None,
                 max_candidates=120, max_context=420, with_graphs=False):
        self.cfg = cfg
        self.variant = variant or cfg["sota"]["stage2"]["variant"]
        self.langs = tuple(langs or cfg["sota"]["stage2"]["langs"])
        self.out_zh = paths.ensure(out_zh or cfg["_paths"]["prompts_zh"])
        self.out_en = paths.ensure(out_en or cfg["_paths"]["prompts_en"])
        self.max_candidates = max_candidates
        self.max_context = max_context
        self.with_graphs = with_graphs
        self._PB = _core_prompts()

    # ---- Context ---------------------------------------------------------
    @staticmethod
    def _gate_name(i, idx_hash=None):
        if idx_hash is not None and i < len(idx_hash):
            return str(idx_hash[i])
        return "G%d" % i

    def build_context(self, g, pred, idx_hash=None, st_arr=None):
        """Returns (context_text, name_to_id, stat).

        Candidate gates = nodes flagged as trojans by Stage-1; context = candidate gates + one-hop neighbors (topped up by score).
        Each line follows the same serialization format as the paper prompt: anonymous gate name + Pred/Confidence/St annotation.
        """
        import numpy as np
        n = int(g["y"].size)
        s = np.asarray(g["s"], dtype=np.float64)
        pred = np.asarray(pred, dtype=bool)
        cand = set(np.flatnonzero(pred).tolist())
        ei = np.asarray(g["ei"])
        src, dst = ei[0], ei[1]
        ctx = set(cand)
        for a, b in zip(src.tolist(), dst.tolist()):
            if a in cand:
                ctx.add(b)
            if b in cand:
                ctx.add(a)
        # Context limit: keep candidates first, then top up neighbors by score
        rest = sorted(ctx - cand, key=lambda i: -s[i])
        keep = sorted(cand) + rest[:max(0, self.max_context - len(cand))]
        cand_limited = sorted(cand, key=lambda i: -s[i])[:self.max_candidates]
        keep = sorted(set(cand_limited) | set(keep[:self.max_context]))
        truncated = len(ctx) > self.max_context or len(cand) > self.max_candidates

        name_to_id, lines = {}, []
        for i in keep:
            gate = self._gate_name(i, idx_hash)
            name_to_id[gate] = int(i)
            st = float(st_arr[i]) if st_arr is not None else None
            label = "RNT" if pred[i] else "Benign"
            meta = "Confidence: %.4f" % float(s[i])
            if st is not None:
                meta += ", SP_0: --, SP_1: --, St: %.4f" % st
            lines.append("%s : %s // Pred: %s, %s" % (gate, label, label, meta))
        stat = dict(n_nodes=n, n_candidates=len(cand), n_context=len(keep),
                    truncated=bool(truncated), context_mode="light")
        return "\n".join(lines), name_to_id, stat

    def build_full_context(self, g, pred, graph_data):
        """Optional: build a full neighborhood subgraph context with core.subgraph.SubgraphBuilder.

        graph_data must provide idx_hash / x / edge_index; falls back to lightweight mode when fields are missing.
        """
        try:
            from .core import subgraph as SG
            idx_hash = list(graph_data.get("idx_hash") or [])
            nf = graph_data.get("x")
            if not idx_hash or nf is None:
                return self.build_context(g, pred)
            sb = SG.SubgraphBuilder()
            built = sb.build(idx_hash, None, pred, g["ei"], nf)
            text, name_to_id = built[0], built[1]
            stat = dict(context_mode="full", n_context=len(name_to_id))
            return text, name_to_id, stat
        except Exception as exc:             # do not abort the whole pipeline due to an optional capability failure
            print("[prompt_builder] Full subgraph unavailable, falling back to lightweight context: %s" % exc)
            return self.build_context(g, pred)

    # ---- Prompt persistence ----------------------------------------------
    def build(self, circuit_name, context_text, name_to_id, langs=None, tag=""):
        """Generate Chinese/English prompt files for a single circuit; returns {lang: path}."""
        out = {}
        safe = circuit_name.replace("/", "__").replace(" ", "_")
        # no_meta / guard_no_meta must first strip inline Confidence/SP_0/SP_1/St (keep Pred/Fanout),
        # otherwise the "no numeric metadata" arm actually removes nothing.
        ctx = self._PB.context_for_variant(self.variant, context_text)
        for lang in (langs or self.langs):
            text = self._PB.build_prompt(self.variant, ctx,
                                         circuit_name=circuit_name, lang=lang)
            folder = self.out_zh if lang == "zh" else self.out_en
            sub = os.path.join(folder, tag) if tag else folder
            paths.ensure(sub)
            p = os.path.join(sub, "%s.txt" % safe)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(text)
            mp = os.path.join(sub, "%s.map.json" % safe)
            with open(mp, "w", encoding="utf-8") as fh:
                json.dump(name_to_id, fh, ensure_ascii=False)
            out[lang] = p
        return out

    def supported(self):
        return dict(variants=list(self._PB.VARIANTS), langs=list(self._PB.LANG_FILES))
