# -*- coding: utf-8 -*-
"""Node score cache I/O: the only data exchange format between Stage-1 and Stage-2.

npz fields (verbatim identical to the export of the original workspace's _dumpv2.py):
    score (N,) float32 / y (N,) uint8 / ei (2,E) int32 / name / fname
File name <datasetIdx>_<graphIdx>.npz; fixed at 1428 graphs.
"""
import glob
import json
import os

import numpy as np

from . import paths


def relpath(fn):
    k = "trojan_netlist/"
    i = fn.find(k)
    return fn[i + len(k):] if i >= 0 else os.path.basename(fn)


def load_graphs(score_dir, limit=0, name_filter=None):
    """Read all npz files in a directory, stably sorted by (circuit name, netlist relative path)."""
    files = sorted(glob.glob(os.path.join(paths.resolve(score_dir), "*.npz")))
    if limit:
        files = files[:int(limit)]
    gs = []
    for f in files:
        z = np.load(f)
        y = z["y"].astype(np.int8)
        s = z["score"].astype(np.float64)
        n = min(s.size, y.size)
        name = str(z["name"])
        if name_filter and name not in name_filter:
            continue
        gs.append(dict(name=name, fn=str(z["fname"]), rel=relpath(str(z["fname"])),
                       y=y[:n], s=s[:n], ei=z["ei"], npz=os.path.basename(f),
                       path=os.path.abspath(f)))
    gs.sort(key=lambda g: (g["name"], g["rel"]))
    return gs


def save_graph(path, y, s, ei, name, fname):
    p = paths.ensure_file_dir(path)
    np.savez_compressed(p, score=np.asarray(s, dtype=np.float32),
                        y=np.asarray(y, dtype=np.uint8),
                        ei=np.asarray(ei, dtype=np.int32),
                        name=np.asarray(name), fname=np.asarray(fname))
    return p


def write_manifest(out_dir, score_dir, cfg, extra=None):
    """Stage-1 result manifest: records provenance, config, and graph count for traceability."""
    p = paths.ensure(out_dir)
    fs = glob.glob(os.path.join(paths.resolve(score_dir), "*.npz"))
    doc = {
        "score_dir": os.path.abspath(paths.resolve(score_dir)),
        "n_graphs": len(fs),
        "sota": cfg["sota"].get("sota"),
        "model": cfg["model"].get("name"),
        "ckpt": cfg.get("_ckpt", ""),
        "decision": cfg["sota"].get("decision"),
        "pure_threshold": cfg["sota"].get("pure_threshold", 0.99),
        "sota_yaml": cfg.get("_sota_path"),
        "model_yaml": cfg.get("_model_path"),
        "dataset_yaml": cfg.get("_dataset_path"),
    }
    if extra:
        doc.update(extra)
    with open(os.path.join(p, "stage1.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
    return os.path.join(p, "stage1.json")


def read_manifest(out_dir):
    p = os.path.join(paths.resolve(out_dir), "stage1.json")
    if not os.path.isfile(p):
        raise FileNotFoundError("Stage-1 manifest %s not found; please run --stage stage1 first" % p)
    with open(p, "r", encoding="utf-8") as fh:
        return json.load(fh)


def link_scores(score_dir, out_dir):
    """Create a scores symlink in the Stage-1 output directory to avoid copying 1428 npz files."""
    dst = os.path.join(paths.ensure(out_dir), "scores")
    src = os.path.abspath(paths.resolve(score_dir))
    if os.path.islink(dst):
        os.unlink(dst)
    elif os.path.isdir(dst):
        return dst
    os.symlink(src, dst)
    return dst
