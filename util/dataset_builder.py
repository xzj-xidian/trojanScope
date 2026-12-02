# -*- coding: utf-8 -*-
"""PyG dataset common entry point (consolidated version).

Since 2026-11-12 all data is placed inside the project via **move**, no longer via symlinks:
    data/pyg/<name>        PyG InMemoryDataset (TND_ROOT)
    data/merge/<name>      training-pool merge cache (TND_MERGE_ROOT)
    data/netlists/<name>   original Verilog netlists of the two St bands (TND_NETLIST_ROOT)
    data/scores/<tag>      per-graph node-score npz files
This module only locates, checks, and rebuilds on demand; it no longer creates symlinks.
"""
import glob
import os

from . import paths
from . import runner


def pyg_root(cfg):
    return paths.resolve((cfg.get("dataset") or {}).get("pyg_root", "data/pyg"))


def dataset_dir(cfg, name):
    return os.path.join(pyg_root(cfg), name)


def netlist_root(cfg):
    return paths.resolve((cfg.get("dataset") or {}).get("netlist_root", "data/netlists"))


def merge_root(cfg):
    return paths.resolve((cfg.get("dataset") or {}).get("merge_root", "data/merge"))


def scores_root(cfg):
    return paths.resolve((cfg.get("_paths") or {}).get("scores", "data/scores"))


def status(path):
    """Directory health check: real / symlink / missing."""
    if os.path.islink(path):
        return "symlink"
    if os.path.isdir(path):
        return "real"
    return "missing"


def check_all(cfg):
    """Check the two training bands + fixed test set + netlists + score cache item by item; return per-item results."""
    ds = cfg["dataset"]
    out = []

    def add(role, name, path):
        out.append(dict(role=role, name=name, path=paths.rel(path), state=status(path)))

    for _, v in sorted(ds.get("train", {}).items()):
        add("train", v["name"], dataset_dir(cfg, v["name"]))
        add("netlist", v["name"], os.path.join(netlist_root(cfg), v["name"]))
    for _, name in sorted(ds.get("test", {}).get("dids", {}).items()):
        add("test", name, dataset_dir(cfg, name))
    for tag in ("stband_s065", "stband_s075", "stband_s085"):
        add("scores", tag, os.path.join(scores_root(cfg), tag))
    merge_name = (ds.get("main_pool") or {}).get("merge_name", "")
    if merge_name:
        add("merge", merge_name, os.path.join(merge_root(cfg), merge_name))
    return out


def count_npz(cfg, tag):
    return len(glob.glob(os.path.join(scores_root(cfg), tag, "*.npz")))


def build_one_did(cfg, did, excl="0", dry_run=True, extra_env=None):
    """Rebuild a single DID's PyG dataset on demand (in-project dataset/build_one_did.py).

    Dry-run by default: rebuilding writes data/pyg/<name>, so confirm before overwriting an existing dataset.
    """
    return runner.run("dataset/build_one_did.py", [did, excl], cfg=cfg,
                      phase="train", extra_env=extra_env, dry_run=dry_run)


def describe(cfg):
    return dict(pyg=paths.rel(pyg_root(cfg)),
                merge=paths.rel(merge_root(cfg)),
                netlists=paths.rel(netlist_root(cfg)),
                scores=paths.rel(scores_root(cfg)))
