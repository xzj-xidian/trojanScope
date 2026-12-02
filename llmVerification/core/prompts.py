# -*- coding: utf-8 -*-
"""prompts.py — prompt assembly, bilingual templates, and ablation variants.

Templates:
  templates/paper_prompt_parts.json     template store behind the "zh" language key
  templates/paper_prompt_parts_en.json  template store behind the "en" language key
Both stores hold the same English fragments in this release and have exactly corresponding
fields; the "zh" key is kept only so that a `zh` language request still resolves to an existing
file. Serialized fields are uniformly Pred: RNT/Benign and SP_0/SP_1/St.

Variant definitions (corresponding to the ablation requirements of R1-3b / R4-3):
  full    : background + task + CoT (4 steps) + few-shot example + context + output format
  no_meta : drop the St definition in the background, CoT step (1), and inline Confidence/SP_0/SP_1/St in context lines (keep Pred)
  no_cot  : drop the four CoT steps, keep the few-shot example
  no_shot : drop the 3.2 few-shot example, keep the CoT
  simple  : minimal prompt (one task description + context + output format), for R4-3's "simplified vs full"
  strict  : conservative variant - keep the original decision by default + verifiable evidence conditions (B1-B4 / P1-P3) + diff output, no few-shot
  agg_shot    : Control group A - original criteria (stealthiness aggregation / functional independence) + original 46-gate real example (shot_agg), diff output
  strict_shot : Control group B - conservative evidence clauses + matching 9-gate example (shot_strict), diff output
                differs from agg_shot only in "example + decision clauses"; all other sections are byte-for-byte identical, for the A/B comparison
"""
import json
import os

_TEMPLATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")

LANG_FILES = {
    "zh": "paper_prompt_parts.json",
    "en": "paper_prompt_parts_en.json",
}

VARIANTS = ["full", "no_meta", "no_cot", "no_shot", "simple", "strict", "agg_shot", "strict_shot",
            "agg_shot_guard",
            # -- single-variable ablation arms of the canonical (agg_shot_guard), corresponding to R1-3b / R2-3 / R4-3 --
            "guard_no_meta", "guard_no_cot", "guard_no_shot", "guard_simple"]

_SUPPORTED_LANGS = tuple(LANG_FILES)

_CACHE = {}


def load(lang="zh"):
    """Load a template by language (cached); unknown languages raise an error directly, avoiding a silent fallback."""
    if lang not in LANG_FILES:
        raise ValueError("Unknown prompt language: %s (supported: %s)" % (lang, ", ".join(_SUPPORTED_LANGS)))
    if lang not in _CACHE:
        path = os.path.join(_TEMPLATE_DIR, LANG_FILES[lang])
        with open(path, encoding="utf-8") as f:
            _CACHE[lang] = json.load(f)
    return _CACHE[lang]


# Backward compatibility: module-level P points to the zh template (now an English copy)
P = load("zh")

_SIMPLE_HEAD = {
    "zh": (
        "You are a senior circuit-design and hardware-security expert. The text below is a "
        "gate-level netlist fragment; each line is the instantiation statement of one logic-gate "
        "instance, and the trailing comment gives the GNN decision and signal statistics "
        "(Pred: RNT means the GNN classifies the gate as a Trojan node, Pred: Benign as benign). "
        "Lines beginning with \"Normal signal\" are input/output ports or wires, not logic gates.\n"
        "St in the comment is the Stealthiness Score, St = exp(-2*SP_0*SP_1) (Definition 1 of the paper); the closer to 1, the "
        "rarer and stealthier the gate.\n"
        "Verify every logic-gate instance in the fragment one by one: using the logic and "
        "stealthiness of its fan-in and fan-out neighbours, decide whether the GNN label is "
        "correct and correct two kinds of error - false positives (a functionally normal "
        "low-probability node flagged as Trojan) and false negatives (a well-camouflaged Trojan "
        "gate that was missed). If the evidence is insufficient, keep the original GNN decision.\n"
    ),
    "en": (
        "You are a senior circuit-design and hardware-security expert. The text below is a "
        "gate-level netlist fragment; each line is the instantiation statement of one logic-gate "
        "instance, and the trailing comment gives the GNN decision and signal statistics "
        "(Pred: RNT means the GNN classifies the gate as a Trojan node, Pred: Benign as benign). "
        "Lines beginning with \"Normal signal\" are input/output ports or wires, not logic gates.\n"
        "St in the comment is the Stealthiness Score, St = exp(-2*SP_0*SP_1) (Definition 1 of the paper); the closer to 1, the "
        "rarer and stealthier the gate.\n"
        "Verify every logic-gate instance in the fragment one by one: using the logic and "
        "stealthiness of its fan-in and fan-out neighbours, decide whether the GNN label is "
        "correct and correct two kinds of error - false positives (a functionally normal "
        "low-probability node flagged as Trojan) and false negatives (a well-camouflaged Trojan "
        "gate that was missed). If the evidence is insufficient, keep the original GNN decision.\n"
    ),
}

_SIMPLE_CTX_HEAD = {
    "zh": "# Context of the subcircuit under verification\n",
    "en": "# Context of the subcircuit under verification\n",
}


def build_prompt(variant, context_text, circuit_name="", ctx_has_meta=True, lang="zh"):
    """Assemble a complete prompt.

    variant:       full / no_meta / no_cot / no_shot / simple
    context_text:  serialized subgraph text (one gate instance per line)
    circuit_name:  used only for logging/records, not written into the prompt (consistent with the original paper prompt)
    lang:          zh / en
    """
    if variant not in VARIANTS:
        raise ValueError("Unknown prompt variant: %s" % variant)
    T = load(lang)

    if variant == "simple":
        body = _SIMPLE_HEAD[lang]
        body += _SIMPLE_CTX_HEAD[lang]
        body += context_text + "\n"
        body += T["output_fmt"]
        return body

    if variant == "strict":
        # Conservative correction variant: keep the original decision by default + verifiable evidence conditions + diff output.
        # No few-shot: used to answer "does removing the example affect conservativeness".
        parts = [T["sec1_title"], T["bg_rnt"], T["bg_st"], T["sec2_task"],
                 T["default_action"], T["sec3_head"],
                 T["cot_1"], T["cot_2"], T["cot_3"], T["cot_4_strict"],
                 T["sec4_header"], context_text, T["output_fmt_strict"]]
        return "\n".join(parts)

    if variant == "agg_shot":
        # Control group A: original criteria (stealthiness aggregation / functional independence, cot_1-cot_4) +
        # the original 46-gate real example (shot_agg). Both groups use diff output so format is not a confound.
        parts = [T["sec1_title"], T["bg_rnt"], T["bg_st"], T["sec2_task"], T["sec3_head"],
                 T["cot_1"], T["cot_2"], T["cot_3"], T["cot_4"],
                 T["shot_agg"], T["sec4_header"], context_text, T["output_fmt_strict"]]
        return "\n".join(parts)

    if variant == "agg_shot_guard":
        # Criterion-isolation arm: only swap the example for the original 46 gates (shot_agg), keeping the
        # conservative evidence clauses (default_action + cot_4_strict). Its only difference from strict_shot is the example,
        # and its only difference from agg_shot is the decision clauses => pairwise comparisons separate the two factors.
        # Since 2026-11-13 it has been the paper canonical (best of the three arms with two models, and the clauses are the main cause).
        parts = [T["sec1_title"], T["bg_rnt"], T["bg_st"], T["sec2_task"],
                 T["default_action"], T["sec3_head"],
                 T["cot_1"], T["cot_2"], T["cot_3"], T["cot_4_strict"],
                 T["shot_agg"], T["sec4_header"], context_text, T["output_fmt_strict"]]
        return "\n".join(parts)

    # -- The following four arms all use agg_shot_guard as baseline, cutting only one component (R1-3b / R2-3 / R4-3) --
    if variant == "guard_no_meta":
        # Remove numeric metadata: drop the St definition section (bg_st), drop CoT step (1) which depends on St (cot_1),
        # replace the task description with a version that does not describe Confidence/SP_0/SP_1/St, and strip inline metadata from
        # context lines via context_for_variant() (keep Pred and Fanout). The evidence clauses are left byte-for-byte unchanged
        # (therefore P3 "St below the cluster median" is not verifiable in this arm and effectively degrades to P1-P2).
        parts = [T["sec1_title"], T["bg_rnt"], T["sec2_task_no_meta"],
                 T["default_action"], T["sec3_head"],
                 T["cot_2"], T["cot_3"], T["cot_4_strict"],
                 T["shot_agg"], T["sec4_header"], context_text, T["output_fmt_strict"]]
        return "\n".join(parts)

    if variant == "guard_no_cot":
        # Remove CoT step-by-step guidance: keep only cot_4_strict (the evidence threshold itself), drop cot_1-cot_3;
        # the subsection heading changes from "3.1 Chain of Thought" to "3.1 Decision Rules", and the clauses use the
        # unnumbered version cot_4_strict_nocot (both are heading rewrites, no content added or removed).
        parts = [T["sec1_title"], T["bg_rnt"], T["bg_st"], T["sec2_task"],
                 T["default_action"], T["sec3_head_nocot"],
                 T["cot_4_strict_nocot"],
                 T["shot_agg"], T["sec4_header"], context_text, T["output_fmt_strict"]]
        return "\n".join(parts)

    if variant == "guard_no_shot":
        # Remove few-shot: only drop shot_agg (the original 46-gate example); all other sections are byte-for-byte identical to the canonical.
        parts = [T["sec1_title"], T["bg_rnt"], T["bg_st"], T["sec2_task"],
                 T["default_action"], T["sec3_head"],
                 T["cot_1"], T["cot_2"], T["cot_3"], T["cot_4_strict"],
                 T["sec4_header"], context_text, T["output_fmt_strict"]]
        return "\n".join(parts)

    if variant == "guard_simple":
        # Minimal version (the lower end of R4-3 "simplified vs full"): keep only the task description + context + the same
        # diff output format, with no background, no default action, no CoT, no example, and no evidence clauses.
        parts = [T["sec2_task"], T["sec4_header"], context_text, T["output_fmt_strict"]]
        return "\n".join(parts)

    if variant == "strict_shot":
        # Only two differences from agg_shot: the example and the cot_4/default_action set of decision clauses;
        # background, task, cot_1-cot_3, context, and output format are identical.
        parts = [T["sec1_title"], T["bg_rnt"], T["bg_st"], T["sec2_task"],
                 T["default_action"], T["sec3_head"],
                 T["cot_1"], T["cot_2"], T["cot_3"], T["cot_4_strict"],
                 T["shot_strict"], T["sec4_header"], context_text, T["output_fmt_strict"]]
        return "\n".join(parts)

    parts = [T["sec1_title"], T["bg_rnt"]]
    if variant != "no_meta":
        parts.append(T["bg_st"])
    parts.append(T["sec2_task_no_meta"] if variant == "no_meta" else T["sec2_task"])

    if variant != "no_cot":
        parts.append(T["sec3_head"])
        if variant != "no_meta":
            parts.append(T["cot_1"])
        parts.append(T["cot_2"])
        parts.append(T["cot_3"])
        parts.append(T["cot_4"])

    if variant != "no_shot":
        parts.append(T["shot"])

    parts.append(T["sec4_header"])
    parts.append(context_text)
    parts.append(T["output_fmt"])
    return "\n".join(parts)


def context_for_variant(variant, ctx_text):
    """no_meta / guard_no_meta variants need inline metadata removed from context lines."""
    if variant not in ("no_meta", "guard_no_meta"):
        return ctx_text
    from .subgraph import strip_metadata
    return strip_metadata(ctx_text)
