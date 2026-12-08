# -*- coding: utf-8 -*-
"""Standalone debug entry: python -m llmVerification.pipeline <action> [options]

Official runs always go through the project-root trojanScope.py --stage ...; this entry is only for re-running a single step on its own.

Model-name notes (do not confuse the three):
  --model          Stage-1 sota weight (st075 / st085 ...)
  --prompt-models  names of models for which one per-circuit prompt set is generated each, comma-separated
                   (open-source model names for the local path, commercial agent labels for the agent path)
  --llm-model      ollama model actually called on the local path
  --answer-model   which model directory to collect answers from on the agent/list path
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from util import config as CFG                       # noqa: E402
from llmVerification.pipeline import config as C    # noqa: E402
from llmVerification.pipeline import prepare, run_local, collect_agent  # noqa: E402


def build():
    ap = argparse.ArgumentParser("llmVerification.pipeline")
    ap.add_argument("action", choices=["experiment", "status", "report",
                                       "prepare", "local", "agent", "list"])
    ap.add_argument("--sota", default=None)
    ap.add_argument("--model", default=None, help="Stage-1 model name st075/...")
    ap.add_argument("--tag", default="en_verifier")
    ap.add_argument("--score-dir", default="")
    ap.add_argument("--prompt-mode", choices=["both", "local", "agent"], default="both")
    ap.add_argument("--prompt-models", default=None,
                    help="comma-separated; each model has its own set under prompts/{local,agent}/<model>/")
    ap.add_argument("--selection", choices=["all_with_cand", "sample"], default=None)
    ap.add_argument("--n-per-family", type=int, default=None)
    ap.add_argument("--sample-seed", type=int, default=None)
    ap.add_argument("--limit", type=int, default=None, help=">0 for pipeline self-check only")
    ap.add_argument("--llm-model", default=None, help="open-source model name (local)")
    ap.add_argument("--answer-model", default=None, help="agent label (agent/list)")
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--force", action="store_true")
    return ap


def main(argv=None):
    a = build().parse_args(argv)
    cfg = CFG.load_sota(a.sota)
    # Keep --model consistent with the main entry point
    from trojanScope import use_model
    use_model(cfg, a.model or "st075")
    models = C.model_list(a.prompt_models) or C.model_list(C.DEFAULTS["prompt_models"])
    opts = dict(tag=a.tag, score_dir=a.score_dir, prompt_mode=a.prompt_mode,
                prompt_models=models,
                selection=a.selection, n_per_family=a.n_per_family,
                sample_seed=a.sample_seed, limit=a.limit, llm_model=a.llm_model,
                answer_model=a.answer_model, force=a.force)
    if a.no_cache:
        opts["use_cache"] = False
    if a.action == "prepare":
        prepare.run(cfg, opts)
    elif a.action == "local":
        opts["llm_model"] = a.llm_model or models[0]
        run_local.run(cfg, opts)
    elif a.action == "agent":
        opts["answer_model"] = a.answer_model or models[0]
        collect_agent.run(cfg, opts)
    elif a.action == "list":
        opts["answer_model"] = a.answer_model or models[0]
        opts["list_only"] = True
        collect_agent.run(cfg, opts)
    elif a.action == "experiment":
        from llmVerification.pipeline import experiment as E
        from trojanScope import use_model
        use_model(cfg, E.STAGE1["model"])       # manifest records the correct frozen model
        o = E.build_opts(dict(tag=a.tag, limit=a.limit, force=a.force,
                              use_cache=not a.no_cache))
        E.run(cfg, o)
    elif a.action == "status":
        from llmVerification.pipeline import experiment as E
        for r in E.status(a.tag, cfg):
            print("  %-16s %-8s %-32s  final=%5d  answers=%5d" %
                  (r["model"], r["prompt_mode"], r["status"],
                   r["n_circuits"], r["n_answers"]))
    elif a.action == "report":
        from llmVerification.pipeline import report as R
        out = R.build_unified(a.tag)
        R.assert_template(a.tag)
        print("[report] unified structured report -> %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
