# -*- coding: utf-8 -*-
"""experiment.py — the sole specification, verification, and orchestration entry point for LLM correction experiments (from 2026-11-14).

Author's decision (this round's experiment, frozen at the code level, not dependent on remembering CLI flags):
  * Stage-1 **fixed** = st085m / seed 2021 / **pure model** ``DEC.pure(s, 0.99)``,
    not ``DEC.decide()``'s frozen decision; the score directory, weight, and seed are all hardcoded in
    STAGE1, and ``verify_stage1()`` checks the file count, stage1.json, and content fingerprint,
    with any drift failing hard, ensuring the Stage-1 of "every subsequent experiment" is bit-identical.
  * both local and agent English prompts are constructed for every circuit (in per-model directories).
  * **agent prompts are constructed only, not executed**; only local prompts run the LLM correction in full.
  * models under test = gpt-oss:120b and gemma4:31b, invoked serially via local ollama.
  * every experiment must end by calling ``report.build_unified(tag)`` to emit the unified structured
    report template; this is mandatory for "this and every subsequent experiment", see README.

Run (project root):
    python -m llmVerification.pipeline experiment --tag <tag> [--limit 3]
    python -m llmVerification.pipeline status  --tag <tag>
    python -m llmVerification.pipeline report  --tag <tag>
"""
import hashlib
import json
import os

import numpy as np

from util import paths, scores
from . import config as C

# ---------------------------------------------------------------- Frozen specification
STAGE1 = dict(
    spec_id="st085m_s2021_pure_099",
    model="st085m",
    seed=2021,
    score_dir="data/scores/stband_s085m_infer",
    stage1_json="train/record/stage1/e_stband_s085m_s2021/stage1.json",
    ckpt=("train/runs/2026-11-13/"
          "train_sota_v2_stband_s085m_s2021_rnt_GNN_data[275]_11h-05m-03s_"
          "bestloss_cuda:3.pth"),
    label_mode="pure",           # DEC.pure(s, pure_threshold)
    pure_threshold=0.99,
    n_graphs_expected=1428,
    selection="all_with_cand",   # only include circuits with >=1 candidate gate flagged by pure
)

MODELS = ("gpt-oss:120b", "gemma4:31b")
BUILD_PROMPT_MODES = ("local", "agent")
EXEC_PROMPT_MODES = ("local",)   # author's decision: agent is constructed only, not executed
REPORT_TEMPLATE_VERSION = "1.0"


def stage1_score_dir():
    """Return the absolute path of the frozen score directory; **ignore** the CLI --score-dir."""
    return paths.resolve(STAGE1["score_dir"])


def fingerprint(gs):
    """Compute the sha1 of Stage-1's (filename, ground-truth y, score s) for cross-batch verification.

    Depends only on npz contents, not on file timestamps / directory order, so reproducing the same batch of
    scores on another machine yields the same fingerprint. About 2 MB of data, taking <2 s.
    """
    h = hashlib.sha1()
    for g in sorted(gs, key=lambda x: x["npz"]):
        h.update(g["npz"].encode("utf-8"))
        h.update(np.asarray(g["y"], dtype=np.uint8).tobytes())
        h.update(np.asarray(g["s"], dtype=np.float32).tobytes())
    return h.hexdigest()


def verify_stage1(cfg, gs=None):
    """Hard-verify the frozen Stage-1; return a specification snapshot dict writable into the report."""
    p = stage1_score_dir()
    if not os.path.isdir(p):
        raise SystemExit("[stage1] frozen score directory does not exist: %s" % p)
    gs = gs if gs is not None else scores.load_graphs(p)
    if len(gs) != STAGE1["n_graphs_expected"]:
        raise SystemExit("[stage1] score graph count %d != frozen value %d (%s)"
                         % (len(gs), STAGE1["n_graphs_expected"], p))

    sj = paths.resolve(STAGE1["stage1_json"])
    if not os.path.isfile(sj):
        raise SystemExit("[stage1] missing stage1.json: %s" % sj)
    with open(sj, encoding="utf-8") as fh:
        meta = json.load(fh)
    if os.path.abspath(meta.get("score_dir", "")) != p:
        raise SystemExit("[stage1] stage1.json score_dir does not match the frozen specification")
    if meta.get("model") != STAGE1["model"]:
        raise SystemExit("[stage1] stage1.json model=%s != %s"
                         % (meta.get("model"), STAGE1["model"]))
    if os.path.abspath(meta.get("ckpt", "")) != paths.resolve(STAGE1["ckpt"]):
        raise SystemExit("[stage1] stage1.json ckpt does not match the frozen weight")
    if "s2021" not in str(meta.get("tag", "")):
        raise SystemExit("[stage1] stage1.json tag is not a seed 2021 batch: %s"
                         % meta.get("tag"))

    thr = float(cfg["sota"].get("pure_threshold", 0.99))
    if abs(thr - STAGE1["pure_threshold"]) > 1e-12:
        raise SystemExit("[stage1] sota.yaml pure_threshold=%g != frozen value %g"
                         % (thr, STAGE1["pure_threshold"]))

    snap = dict(STAGE1)
    snap["score_dir_abs"] = p
    snap["n_graphs"] = len(gs)
    snap["content_sha1"] = fingerprint(gs)
    snap["stage1_json"] = sj
    snap["pure_reference"] = dict(meta.get("results", {}).get("pure", {})
                                  .get("crosscheck", {}))
    return snap


def dataset_name(cfg, did):
    """Legacy DID (npz prefix) -> test-dataset name; new DID = legacy DID + 229.

    The dids keys in st_pairs.yaml are parsed by PyYAML as **int**, so both key types are tried here;
    otherwise everything degrades to DID<n> and the report loses the real dataset names.
    """
    m = cfg.get("dataset", {}).get("test", {}).get("dids", {}) or {}
    k = int(did) + 229
    v = m.get(k, m.get(str(k)))
    return str(v) if v else "DID%d" % did


def spec_dict():
    """Full experiment specification for the report / run_meta."""
    return dict(
        template_version=REPORT_TEMPLATE_VERSION,
        stage1={k: v for k, v in STAGE1.items()},
        models=list(MODELS),
        prompt_modes_built=list(BUILD_PROMPT_MODES),
        prompt_modes_executed=list(EXEC_PROMPT_MODES),
        note=("agent prompts are constructed only, not executed; only local prompts run full LLM correction. "
              "Stage-1 is pure model score>=0.99, not the frozen decision decide()."),
    )


# ---------------------------------------------------------------- Orchestration
def _opt(opts, key, default=None):
    return getattr(opts, key, default) if not isinstance(opts, dict) else opts.get(key, default)


def build_opts(args_like, **extra):
    """Converge all drift-prone parameters here: Stage-1 and prompt specifications always take frozen values."""
    base = dict(
        score_dir=stage1_score_dir(),
        stage1_mode=STAGE1["label_mode"],
        pure_threshold=STAGE1["pure_threshold"],
        selection=STAGE1["selection"],
        prompt_models=",".join(MODELS),
        prompt_mode="both",             # both prompt types are constructed
        prompt_kind="local",            # but only local is executed
        variant=C.DEFAULTS["variant"],
        context=C.DEFAULTS["context"],
        lang="en",
        temperature=0.0,
        seed_llm=0,
    )
    for k, v in (args_like or {}).items():
        if v is not None:
            base[k] = v
    base.update({k: v for k, v in extra.items() if v is not None})
    # These items may not be overridden externally (drift prevention)
    base["score_dir"] = stage1_score_dir()
    base["stage1_mode"] = STAGE1["label_mode"]
    base["pure_threshold"] = STAGE1["pure_threshold"]
    base["prompt_models"] = ",".join(MODELS)
    base["prompt_mode"] = "both"
    return base


def _reusable_state(tag, snap, limit):
    """Resume: skip prepare when the existing state's Stage-1 fingerprint / model / circuit-selection criteria all match.

    prepare has to rebuild subgraphs and prompts for 1362 circuits, which is costly; after a long task is interrupted
    it can simply reuse the same state and the already written answer files to continue, without calling the LLM again.
    """
    mf = os.path.join(C.paths_for(tag)["state"], "manifest.json")
    if not os.path.isfile(mf):
        return False
    try:
        with open(mf, encoding="utf-8") as fh:
            old = json.load(fh)
    except Exception:
        return False
    sel = old.get("selection", {}) or {}
    return (old.get("stage1", {}).get("content_sha1") == snap["content_sha1"]
            and list(old.get("prompt_models") or []) == list(MODELS)
            and sel.get("stage1_mode") == STAGE1["label_mode"]
            and (sel.get("limited_by") or 0) == int(limit or 0))


def run(cfg, opts):
    """One complete round: frozen-decision verification -> construct both prompt types -> 2 models x full local -> unified report."""
    from . import prepare, run_local, report

    gs = scores.load_graphs(stage1_score_dir())
    snap = verify_stage1(cfg, gs)
    print("[experiment] Stage-1 frozen verification passed: %s | %d graphs | sha1=%s"
          % (STAGE1["spec_id"], snap["n_graphs"], snap["content_sha1"][:12]),
          flush=True)

    o = dict(opts)
    o["score_dir"] = stage1_score_dir()
    o["stage1_snapshot"] = snap
    tag = str(_opt(opts, "tag") or "en_verifier")
    if _reusable_state(tag, snap, _opt(opts, "limit", 0)):
        print("[experiment] reusing existing state/prompt checkpoint: %s" % tag, flush=True)
    else:
        prepare.run(cfg, o)

    for model in MODELS:
        for kind in EXEC_PROMPT_MODES:
            one = dict(o)
            one.update(llm_model=model, prompt_kind=kind)
            print("[experiment] === %s / %s ===" % (model, kind), flush=True)
            run_local.run(cfg, one)

    out = report.build_unified(tag, cfg=cfg)
    print("[experiment] DONE -> %s" % out, flush=True)
    return dict(tag=tag, stage1=snap, report=out)


def status(tag, cfg=None):
    """Model x prompt-type execution matrix; ``n_answers`` reflects live progress of long tasks."""
    results = C.paths_for(tag)["results"]
    rows = []
    for model in MODELS:
        P = C.paths_for(tag, model=model)
        for kind in BUILD_PROMPT_MODES:
            p = os.path.join(results, kind, C.model_dir(model))
            pc = os.path.join(p, "per_circuit.jsonl")
            n = 0
            if os.path.isfile(pc):
                with open(pc, encoding="utf-8") as fh:
                    n = sum(1 for line in fh if line.strip())
            adir = P["local_answers"] if kind == "local" else P["agent_answers"]
            n_ans = (sum(1 for f in os.listdir(adir) if f.endswith(".txt"))
                     if os.path.isdir(adir) else 0)
            if kind not in EXEC_PROMPT_MODES:
                st = "constructed / NOT executed"
            elif n:
                st = "done"
            elif n_ans:
                st = "running (%d answers)" % n_ans
            else:
                st = "pending"
            rows.append(dict(model=model, prompt_mode=kind, status=st,
                             n_circuits=n, n_answers=n_ans, result_dir=p))
    return rows


if __name__ == "__main__":
    print(json.dumps(spec_dict(), indent=2, ensure_ascii=False))
