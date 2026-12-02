# -*- coding: utf-8 -*-
"""llmVerification.pipeline — refactored main LLM verification flow (English prompts only).

**Recommended entry point (from 2026-11-14)**: ``experiment.run()`` completes frozen-decision verification,
both prompt types, local direct invocation, and the unified structured report in one pass:

    python -m llmVerification.pipeline experiment --tag <tag>
    python -m llmVerification.pipeline status    --tag <tag>
    python -m llmVerification.pipeline report    --tag <tag>

Two reusable paths:
  Local direct call  prepare.run()  ->  run_local.run(prompt_kind=local|agent)
                     Stage-1 results -> prompts/<kind>/<model>/<tag>/ -> ollama -> statistics
  Commercial agent   prepare.run() -> [human answers file by file] -> collect_agent.run()
                     prompts/agent/<model>/<tag>/00_TASK_BACKGROUND.txt + per-circuit local files

Stage-1 is **frozen at the code level** by experiment.STAGE1: st085m / seed 2021 /
pure model score>=0.99 (not decide()). Every model under test has its own complete set of
local and agent prompts; answers are written back to their own directories without overwriting each other. Both paths share
the template (the same English text) and scoring (the same statistical yardstick), and in
scoring.finalize() they **mandatorily** refresh the unified report template from report.build_unified().
The old run_llm_eval.py is kept frozen as the paper-reproduction protocol, with its default path byte-for-byte unchanged.
"""
from . import (config, template, experiment, report, prepare,
               scoring, run_local, collect_agent)

__all__ = ["config", "template", "experiment", "report", "prepare",
           "scoring", "run_local", "collect_agent"]
