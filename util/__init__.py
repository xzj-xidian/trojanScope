# -*- coding: utf-8 -*-
"""util - common foundation layer.

Responsibilities: path and configuration resolution, dataset construction,
frozen decision, score caching, metric statistics, model environment setup, and
model archiving.

Modules:
    config.py           sota / model / dataset YAML loading and environment assembly
    paths.py            project-root resolution and path helpers
    runner.py           subprocess launcher with a unified environment
    decision.py         frozen decision (M1/M2/rho/kmin/T) and pure-model threshold
    scores.py           npz node-score loading, caching, and manifests
    metrics.py          per-circuit / per-family / macro statistics and Markdown tables
    model.py            checkpoint discovery and score-cache paths
    dataset_builder.py  on-demand PyG rebuild through dataset/build_one_did.py
    parseNetlist.py     gate-level Verilog parsing (label heuristics, features)
    parseNetlist_oop.py object-oriented parser exposing pb1/pb0 per net (stband)
    archive.py          training-output archiving
"""
from . import paths  # noqa: F401

__all__ = ["paths", "config", "runner", "decision", "scores", "metrics",
           "model", "dataset_builder", "parseNetlist", "parseNetlist_oop",
           "archive"]
