# -*- coding: utf-8 -*-
"""config.py — the sole default-value and path table for the new verification flow.

Design points:
  * all paths are relative to the project root (via util.paths.resolve), with no absolute paths hardcoded in any module;
  * **prompts are separated by "model name"**: every model under test has a complete per-circuit prompt set,
    and answers are written back to their own directories so different models never overwrite each other (author's 2026-11-13 instruction);
  * prompts / answers are tied to models, while state / results are tied only to tag (Stage-1 and subgraph information
    is identical for all models, so there is no need to store a copy per model).
"""
import os

from util import paths

# This flow issues English prompts only (save tokens, avoid two sets of results in Chinese and English).
# The paper's Chinese-language protocol is still handled by run_llm_eval.py + core/templates/paper_prompt_parts.json;
# the two sets of **results must not be mixed**, and tag prefixes are separate too (starting with en_ = this flow).
DEFAULTS = dict(
    lang="en",
    variant="agg_shot_guard",      # canonical, byte-for-byte identical to the English version in core.prompts
    selection="all_with_cand",     # default full set: all circuits with candidate gates flagged by Stage-1
    n_per_family=20,               # only effective when selection=sample (paper's 62-circuit protocol)
    sample_seed=2031,
    context="full",                # must be full: evidence clauses require the complete neighborhood netlist
    # 2026-11-14: Stage-1 protocol and which prompt type to execute. See experiment.STAGE1 for the concrete frozen values;
    # only keys accepted by merge() are placed here, so CLI/dict overrides with unknown keys are not silently discarded.
    stage1_mode="pure",            # pure = DEC.pure(s, thr); frozen = DEC.decide()
    pure_threshold=0.99,
    prompt_kind="local",           # prompt type actually calling the LLM in this run (local / agent)
    prompt_models="gpt-oss:120b,gemma4:31b",
    llm_model="gpt-oss:120b",      # model actually called on the local path (must be in prompt_models)
    num_ctx=65536,
    num_predict=8192,
    timeout=1800,
    retries=2,
    temperature=0.0,
    seed_llm=0,
    use_cache=True,
    limit=0,                       # 0 = all; >0 for pipeline self-check only
)

# Keep consistent with business/export_prompts.py; the parser recognizes only these two markers
MARK_ANSWER = "<<<ANSWER-BELOW>>>"
MARK_ELAPSED = "ELAPSED_SECONDS:"

# Agent shared-background filename (author's requirement: plain txt, no markdown needed)
BACKGROUND_FILE = "00_TASK_BACKGROUND.txt"

# Per-model invocation parameter overrides (measured 2026-11-14).
# gemma4:31b enables thinking by default: if DEFAULTS' num_ctx=65536 /
# num_predict=8192 / think=None are kept, a single call takes >8 min and delays writing an answer;
# with explicit think=False + ctx 32768 + 2048 budget, measured 44.8s, 46 tokens,
# done_reason=stop, and valid diff JSON output. gpt-oss:120b ignores think:false
# (see run_llm_eval.NUM_PREDICT_BY_MODEL), so its 16384 generation budget must be kept.
MODEL_CALL_OVERRIDES = {
    "gemma4:31b": dict(think=False, num_ctx=32768, num_predict=2048),
}


def model_dir(name):
    """Convert a model name into a folder-safe string; keep dots/underscores/hyphens, replace illegal characters such as : and /."""
    s = str(name).strip()
    return "".join(ch if (ch.isalnum() or ch in "-_.") else "_" for ch in s)


def model_list(spec):
    """Normalize 'a,b' / ['a','b'] / a single string into a deduplicated list of model names."""
    if spec is None:
        return []
    if isinstance(spec, (list, tuple)):
        xs = [str(x).strip() for x in spec]
    else:
        xs = [x.strip() for x in str(spec).split(",")]
    out = []
    for x in xs:
        if x and x not in out:
            out.append(x)
    return out


def paths_for(tag, model=None, cfg=None):
    """Return all directories for this round's tag (absolute paths).

    With model=None, only the model-independent state / results paths are given (used by scoring);
    when model is passed, additionally give prompts/{local,agent}/<model_dir>/<tag>/ and
    answers/local/<model_dir>/<tag>/. tag serves as a second-level directory so different batches of the same model
    (different score_dir / decision / circuit-selection criteria) do not overwrite each other.
    """
    base = "llmVerification"
    q = lambda *parts: paths.resolve(os.path.join(base, *parts))
    out = dict(
        state=q("state", tag),
        results=q("results", tag),
    )
    if cfg is not None:
        out["llm_cache"] = paths.resolve(cfg["_paths"]["llm_cache"])
        out["scores"] = paths.resolve(cfg["_paths"]["scores"])
    if model:
        m = model_dir(model)
        out["local_prompts"] = q("prompts/local", m, tag)
        out["agent_prompts"] = q("prompts/agent", m, tag)
        out["local_answers"] = q("answers/local", m, tag)
        # if agent-type prompts are also invoked locally in the future, answers will go here (this round only constructs them, does not execute)
        out["agent_answers"] = q("answers/agent", m, tag)
    for k in ("state", "results", "local_prompts", "agent_prompts",
              "local_answers", "agent_answers"):
        if k in out:
            paths.ensure(out[k])
    return out


def merge(overrides=None):
    """Merge CLI overrides into the defaults; only keys already present in DEFAULTS are accepted."""
    d = dict(DEFAULTS)
    for k, v in (overrides or {}).items():
        if k in d and v is not None:
            d[k] = v
    return d
