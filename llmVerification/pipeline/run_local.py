# -*- coding: utf-8 -*-
"""run_local.py — local direct-invocation path: read one prompt type -> ollama -> answers -> statistics.

Both prompt types can be invoked locally (selected by ``prompt_kind``):
  local : prompts/local/<model>/<tag>/<file> is a complete prompt, sent as-is;
  agent : prompts/agent/<model>/<tag>/00_TASK_BACKGROUND.txt is the shared background,
          and each per-circuit file is a local context; for local invocation the two are concatenated into **one complete input**,
          with an added note that "this run has only one circuit", so the batch-style wording does not keep the model from answering.

This round executes only local (experiment.EXEC_PROMPT_MODES); the agent path is retained as a directly reusable capability
for later experiments, with answers landing in answers/agent/<model>/<tag>/.

One prompt set and one answer directory per model, with no overwriting; resume is determined by "answer file already exists".
With --force the disk cache is forcibly disabled so that force cannot be undermined by a cache hit.
Besides per_circuit.jsonl / summary.json, statistics also write labels.npz (three-level labels),
and scoring.finalize mandatorily refreshes the unified structured report.
"""
import os
import time

from llmVerification import run_llm_eval as RE
from llmVerification.core import llm as CLLM
from . import config as C, scoring as S

# The agent shared background originally uses batch wording of "read the background once, then process circuit files one by one";
# local invocation sends only one circuit at a time, so it must be explicitly closed off, otherwise the model waits for the next file and outputs nothing.
SINGLE_CIRCUIT_NOTICE = (
    "\n\n--- BEGIN CIRCUIT FILE (this run contains exactly ONE circuit) ---\n"
    "Apply the shared background above to this single circuit and output the "
    "single diff JSON object now. Do not wait for further files.\n"
)


def _opt(opts, key, default=None):
    return getattr(opts, key, default) if not isinstance(opts, dict) else opts.get(key, default)


def build_prompt(kind, P, fn):
    """Assemble the input text for one call according to the prompt type."""
    if kind == "local":
        path = os.path.join(P["local_prompts"], fn)
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    if kind == "agent":
        bg_path = os.path.join(P["agent_prompts"], C.BACKGROUND_FILE)
        cir_path = os.path.join(P["agent_prompts"], fn)
        with open(bg_path, encoding="utf-8") as fh:
            bg = fh.read()
        with open(cir_path, encoding="utf-8") as fh:
            cir = fh.read()
        return bg + SINGLE_CIRCUIT_NOTICE + cir
    raise SystemExit("[local] unknown prompt_kind=%r (only local / agent)" % kind)


def run(cfg, opts):
    d = C.merge({k: _opt(opts, k) for k in C.DEFAULTS})
    tag = str(_opt(opts, "tag") or "en_verifier")
    model = str(_opt(opts, "llm_model") or d["llm_model"])
    kind = str(_opt(opts, "prompt_kind") or d["prompt_kind"] or "local")
    P = C.paths_for(tag, model=model, cfg=cfg)
    state = S.load_state(tag)
    scorer = S.Scorer(cfg, state)
    items = state[0]["items"]

    adir = P["local_answers"] if kind == "local" else P["agent_answers"]
    lim = int(_opt(opts, "limit", 0) or 0)
    todo = items[:lim] if lim > 0 else items
    force = bool(_opt(opts, "force", False))
    use_cache = bool(d["use_cache"]) and not force

    ov = C.MODEL_CALL_OVERRIDES.get(model, {})
    think = ov.get("think", RE.THINK_BY_MODEL.get(model))
    num_ctx = int(ov.get("num_ctx", d["num_ctx"]))
    num_predict = max(int(ov.get("num_predict", d["num_predict"])),
                      RE.NUM_PREDICT_BY_MODEL.get(model, 0))
    client = CLLM.OllamaClient(
        model, url=cfg["sota"]["stage2"]["ollama_url"],
        num_ctx=num_ctx, num_predict=num_predict,
        temperature=float(d["temperature"]), seed=int(d["seed_llm"]), think=think,
        timeout=int(d["timeout"]), retries=int(d["retries"]),
        cache_dir=os.path.join(P["llm_cache"], "llm", CLLM.slug(model)),
        use_cache=use_cache)
    ok, tags = client.healthy()
    if not ok:
        raise SystemExit("[local] model %s unavailable; ollama tags=%s" % (model, tags[:8]))
    print("[local] %s / %s  warmup=%.1fs  ctx=%d  num_predict=%d  think=%s  cache=%s"
          % (model, kind, client.warmup(), num_ctx, num_predict, think,
             use_cache), flush=True)

    records, labels, n_new = [], {}, 0
    for m in todo:
        apath = os.path.join(adir, m["file"])
        try:
            prompt = build_prompt(kind, P, m["file"])
        except FileNotFoundError as exc:
            print("[local][WARN] missing prompt, skipping: %s" % exc)
            continue
        if force or not os.path.isfile(apath):
            t0 = time.perf_counter()
            res = client.generate(prompt)
            t_client = time.perf_counter() - t0
            with open(apath, "w", encoding="utf-8") as fh:
                fh.write(res.get("text", ""))
            timing = dict(
                t_llm_wall=float(res.get("wall", 0.0)), t_llm_client=t_client,
                t_load=float(res.get("t_load", 0.0)),
                t_prompt_eval=float(res.get("t_prompt_eval", 0.0)),
                t_eval=float(res.get("t_eval", 0.0)),
                n_in=int(res.get("n_in", 0)), n_out=int(res.get("n_out", 0)),
                cached=bool(res.get("cached", False)), ok=bool(res.get("ok", False)),
                done_reason=str(res.get("done_reason", "")), err=str(res.get("err", "")))
            n_new += 1
        else:
            timing = dict(cached=True, ok=True)
        with open(apath, encoding="utf-8", errors="replace") as fh:
            answer = fh.read()
        records.append(scorer.score(m["id"], answer, timing=timing,
                                    model=model, sink=labels))
        if n_new and n_new % 50 == 0:
            print("  [local] %s/%s  %d new / %d todo"
                  % (model, kind, n_new, len(todo)), flush=True)
            # Full runs take tens of hours: refresh the unified report every 50 circuits, marking it
            # PARTIAL x/y, so the statistics protocol can be checked at any time instead of just watching the terminal counter.
            try:
                S.finalize(tag, model, records, kind, labels=labels)
            except Exception as exc:
                print("  [local][WARN] checkpoint report refresh failed: %s"
                      % str(exc)[:120], flush=True)

    summary, out = S.finalize(tag, model, records, kind, labels=labels)
    s1, s2 = summary.get("stage1_macro", {}), summary.get("stage2_macro", {})
    print("[local] DONE %s/%s new=%d / %d  F1 %.2f -> %.2f  flips=%d"
          % (model, kind, n_new, len(todo), 100 * s1.get("F1", 0),
             100 * s2.get("F1", 0), summary.get("n_flip", 0)), flush=True)
    print("[local] -> %s" % out)
    return summary
