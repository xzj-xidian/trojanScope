# -*- coding: utf-8 -*-
"""Project path resolution: all paths are based on the project root; no absolute paths are hard-coded in the code."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def bootstrap():
    """Add the project root to sys.path so that running a subdirectory script directly in PyCharm can still import util."""
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    return ROOT


def resolve(path, root=None):
    """Relative path -> absolute path under the project root; absolute paths are returned unchanged."""
    if not path:
        return ""
    if os.path.isabs(path):
        return os.path.abspath(path)
    return os.path.abspath(os.path.join(root or ROOT, path))


def rel(path):
    """Absolute path -> path relative to the project root (for logging and traceability)."""
    try:
        return os.path.relpath(os.path.abspath(path), ROOT)
    except ValueError:
        return str(path)


def ensure(path):
    """Ensure the directory exists and return its absolute path."""
    p = resolve(path)
    os.makedirs(p, exist_ok=True)
    return p


def ensure_file_dir(path):
    p = resolve(path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def exists(path):
    return os.path.exists(resolve(path))


PROJECT_DIRS = [
    "model", "config/dataset", "config/model",
    # Code directories after consolidation: model definitions / dataset construction / evaluation and export / training
    "core", "dataset", "eval", "train",
    # All data resides in real in-project directories (moved in, not symlinks)
    "data", "data/pyg", "data/merge", "data/netlists", "data/scores",
    "data/models", "data/cache",
    "train/runs", "train/record",
    "llmVerification/results/_pipe_prompts/zh", "llmVerification/results/_pipe_prompts/en",
    "llmVerification/results", "llmVerification/cache",
    "ablation/model_ablation", "ablation/llm_ablation",
]


def ensure_project_dirs():
    for d in PROJECT_DIRS:
        ensure(d)
