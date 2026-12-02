# -*- coding: utf-8 -*-
"""llmVerification · Stage-2 LLM correction.

Facade (the project's public interface):
    prompt_builder.PromptBuilder    builds Chinese/English prompts from Stage-1 classification results
    local_llm.LocalLLM              local ollama calls (with on-disk cache)
    result_analyzer.ResultAnalyzer  parses verdicts, writes labels back, and recomputes metrics

core/ only keeps the low-level shared implementations still used by the current chain
(prompts / llm / parse / fuse / metrics / subgraph / netlist / config),
with the original relative imports retained and no duplicate implementations; legacy orchestration scripts have been removed.
"""
from . import prompt_builder, local_llm, result_analyzer  # noqa: F401

__all__ = ["prompt_builder", "local_llm", "result_analyzer"]
