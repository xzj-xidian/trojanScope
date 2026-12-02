# -*- coding: utf-8 -*-
"""template.py — three-part separation of English prompts: "shared / context / output" sections.

The same text serves both paths (one copy per model, see config.paths_for):
  * open-source models (local): shared + context_header + context_text + output, one complete file per circuit;
  * commercial agents (agent): shared + output are written once to 00_TASK_BACKGROUND.txt (plain text),
    and each per-circuit file carries only context_text and a one-line task instruction.

Fragments are read directly from core/templates/paper_prompt_parts_en.json (no copying or rewriting),
so the local full prompt is byte-for-byte identical to core.prompts.build_prompt("agg_shot_guard", ..., "en");
self_check() asserts this to prevent the two paths from quietly drifting into two different protocols.
"""
from llmVerification.core import prompts as P
from . import config as C

LANG = "en"
VARIANT = "agg_shot_guard"

# canonical = section order of agg_shot_guard, must match core/prompts.py exactly
_SHARED_KEYS = (
    "sec1_title", "bg_rnt", "bg_st", "sec2_task", "default_action",
    "sec3_head", "cot_1", "cot_2", "cot_3", "cot_4_strict", "shot_agg",
)
_CONTEXT_KEY = "sec4_header"
_OUTPUT_KEY = "output_fmt_strict"

BATCH_HEADER = """\
BATCH VERIFICATION TASK  (plain text; read this file once, then process each circuit file)

You will be given ONE shared background (this file) followed by a series of
per-circuit files. This background defines the task, the chain of thought, the
burden-of-proof clauses, one worked example and the required output format.
Those rules apply unchanged to every circuit and are NOT repeated per file.

For EACH circuit file, in filename order:
  1. Read only the netlist fragment in its Context section.
  2. Apply the shared rules and decide which gates need their GNN label flipped.
  3. Write the answer back into THAT circuit file, after the <<<ANSWER-BELOW>>> marker:
     line 1 = ELAPSED_SECONDS: <integer wall-clock seconds>,
     line 2 = one JSON object mapping gate names to new labels, or {} for no change.
  4. Do not modify anything above the marker. Save before moving to the next file.
     Report an impossible case as a single line [[FAILED: reason]].

Keeping the GNN label is the default; a flip requires concrete evidence from the
netlist fragment. Gates outside the fragment are never mentioned.

--- BEGIN SHARED BACKGROUND ---
"""

BATCH_FOOTER = """\
--- END SHARED BACKGROUND ---

Each circuit file contains only: a one-line task restatement, the Context section
(the reconstructed netlist fragment, one gate instance per line with its inline
Pred / Confidence / SP_0 / SP_1 / St / Fanout annotation), and the answer area.
The output format above is authoritative: a single diff JSON object, {} if nothing
should be flipped, no prose and no per-gate walkthrough.
"""

TASK_ONELINE = """\
# Circuit {cid}: {name}
Apply the shared background rules to the reconstructed netlist fragment below.
Flip a gate label only when the fragment gives concrete evidence; otherwise keep
the GNN label. Output a single JSON object mapping gate names to new labels
(e.g. {{"G53": 0, "G88": 1}}); output {{}} when no gate should be flipped.
"""

ANSWER_BLOCK = """\
<<<PROMPT-END>>>
# ===== ANSWER AREA (write below this line; never edit anything above) =====
# Line 1: ELAPSED_SECONDS: <integer seconds from reading the prompt to answering>
# Line 2: one JSON object, e.g. {"G53": 0, "G88": 1}, or {} for no flips.
# On failure: a single line [[FAILED: reason]].
""" + C.MARK_ANSWER + "\n"


# ---------------------------------------------------------------- Three sections
def sections():
    """Return (shared, context_header, output_format), all in the original English."""
    T = P.load(LANG)
    shared = "\n".join(T[k] for k in _SHARED_KEYS)
    return shared, T[_CONTEXT_KEY], T[_OUTPUT_KEY]


def full_prompt(ctx_text):
    """Full prompt for open-source models; byte-for-byte identical to the English canonical in core.prompts."""
    shared, head, out = sections()
    return "\n".join([shared, head, (ctx_text or "").rstrip("\n"), out])


def split_full(text):
    """Recover (shared, head, ctx_text, out) from a full prompt, to generate agent local files."""
    shared, head, out = sections()
    i, j = text.rfind(head), text.rfind(out)
    if i < 0 or j < 0 or j <= i:
        raise ValueError("cannot split prompt by sec4_header / output_fmt_strict")
    ctx = text[i + len(head):j].strip("\n")
    return shared, head, ctx, out


def agent_background():
    """Shared task background for commercial agents: copy the whole section to the agent, input once."""
    shared, _, out = sections()
    return BATCH_HEADER + shared + "\n\n" + out + "\n" + BATCH_FOOTER


def agent_circuit(ctx_text, cid, name):
    """Per-circuit file for commercial agents: only the task instruction + local netlist context + answer area."""
    _, head, _ = sections()
    return (TASK_ONELINE.format(cid=cid, name=name) + "\n"
            + head + "\n" + (ctx_text or "").rstrip("\n") + "\n\n"
            + ANSWER_BLOCK)


def self_check():
    """Protocol self-check: assert the newly assembled prompt is byte-for-byte identical to the English canonical in core.prompts and can be split losslessly."""
    ctx = ("G0 : RNT // Pred: RNT, Confidence: 0.9912, SP_0: 0.9800, "
           "SP_1: 0.0200, St: 0.9615, Fanout: 1\n"
           "G1 : Benign // Pred: Benign, Confidence: 0.0031, SP_0: 0.5000, "
           "SP_1: 0.5000, St: 0.6065, Fanout: 2")
    canonical = P.build_prompt(VARIANT, ctx, lang=LANG)
    ours = full_prompt(ctx)
    assert canonical == ours, "pipeline's English canonical differs from core.prompts"
    _, _, back, _ = split_full(ours)
    assert back == ctx, "context split cannot be restored losslessly"
    assert C.MARK_ANSWER in agent_circuit(ctx, 1, "demo")
    return dict(shared_chars=len(sections()[0]),
                output_chars=len(sections()[2]),
                full_chars=len(ours),
                identical_to_core=True)


if __name__ == "__main__":
    import json
    print(json.dumps(self_check(), indent=2))
