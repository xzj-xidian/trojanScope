# -*- coding: utf-8 -*-
"""llmVerification.core — low-level shared capabilities of the LLM layer (imported by pipeline / the top-level chain).

Retained modules
----------------
config.py      paths / dataset ids / model registry / default hyperparameters / stage-1 backend switches
netlist.py     Verilog instance-statement parsing and disk cache (St / P0 taken from node features)
subgraph.py    suspicious-subgraph construction + anonymized context serialization
prompts.py     prompt assembly and variants (including A/B agg_shot / strict_shot)
templates/     paper prompt fragment JSON (English fragments are the sole source)
llm.py         ollama calls (caching / timing / retries / think switch)
parse.py       LLM output parsing (full JSON and diff JSON, three-level fallback)
fuse.py        verdict write-back + four-quadrant flip statistics
metrics.py     per-circuit / per-family / macro-average metrics

Legacy orchestration scripts (stage1 / rules / run_verify / report, etc.) have been removed;
the paper reproduction entry points are ``llmVerification/run_llm_eval.py`` and ``rule_post.py``,
and the Stage-2 pipeline entry point is ``llmVerification/pipeline/``. See README.md in this directory.
"""
__all__ = ["config", "netlist", "subgraph", "prompts", "llm", "parse", "fuse", "metrics"]
