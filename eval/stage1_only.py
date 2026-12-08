#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""eval/stage1_only.py — "Stage 1 only" mode inference + per-circuit collection entry point.

Differences from the full pipeline
----------------------------------
* Does not need the fixed 1428-graph test set in sota.yaml, nor Stage-2 / LLM / prompt; only
  "weights + architecture + path to the circuit dataset under test" are needed to start.
* Test-set paths support three forms, which can be mixed, written into a manifest file, or given
  as ``name=path`` to specify a table name:
    1. PyG dataset directory ``data/pyg/DynamicHT_TC_c2670``
       (the directory must contain ``processed/VerilogDataSet.dataset``)
    2. Dataset DID ``233`` (equivalent to a dataset registered under ``data/pyg``)
    3. Node-score directory ``data/scores/stband_s075`` (contains *.npz; directly reuses
       already-exported node scores, no GPU or weights needed)
  Also supports ``--test-data manifest.json``; see ``_load_manifest`` for the format.
* Computes two decision rules per graph: frozen decision ``decide()`` and pure model
  ``score >= thr``, recording each one's TP/FP/FN and timing; all statistics and Markdown
  formatting are delegated to ``eval/stage1_report.py`` (completely independent of util/metrics.py).

Normally invoked by trojanScope.py --stage stage1_only via util/runner (the child process
inherits the clean environment from config/model/*.yaml::env_dump), but can also be run
standalone::

    python eval/stage1_only.py --ckpt model/st075/<...>/bestloss.pth \
        --out-dir train/record/stage1_only/rp_cls_s2031 \
        --name record_rp_cls_s2031 --hidden 96 --layer-num 8 --ffn 1024 \
        --test-data TC_c2670=data/pyg/DynamicHT_TC_c2670 --device cuda:2
"""
import argparse
import datetime
import glob
import json
import os
import sys
import time
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from eval import stage1_report as RPT            # noqa: E402
from util import decision as DEC                # noqa: E402
from util import scores as SC                   # noqa: E402


def build_parser():
    p = argparse.ArgumentParser("trojanScope eval/stage1_only.py")
    p.add_argument("--ckpt", default="", help="Weights path (may be omitted in --from-scores mode)")
    p.add_argument("--out-dir", required=True, help="Output directory for the two Markdown files")
    p.add_argument("--name", default="record_stage1", help="Filename prefix, e.g. record_rp_cls_s2031")
    p.add_argument("--tag", default="", help="Run identifier, written to the report header")
    p.add_argument("--model-name", default="",
                   help="Model name (this run's SOTA convention), written to both report headers and run_meta.json")
    p.add_argument("--hidden", type=int, default=96)
    p.add_argument("--layer-num", type=int, default=8)
    p.add_argument("--ffn", type=int, default=1024)
    p.add_argument("--force-beta", type=float, default=2.0)
    p.add_argument("--device", default="", help="cuda:2 / cpu; empty = auto")
    p.add_argument("--pure-threshold", type=float, default=0.99)
    p.add_argument("--decision-json", default="", help="Frozen decision parameters JSON")
    p.add_argument("--test-data", action="append", default=[],
                   help="Test set, repeatable or comma-separated; supports name=path / path / DID / manifest file")
    p.add_argument("--dids", default="", help="Built-in test-set DIDs, comma-separated (shorthand for --test-data)")
    p.add_argument("--from-scores", default="",
                   help="Directly give a *.npz score directory, skipping model forward (mutually exclusive with --test-data)")
    p.add_argument("--limit-graphs", type=int, default=0, help="Only take the first N graphs from each dataset (for self-check)")
    p.add_argument("--dataset-order", default="",
                   help="Dataset table order (comma-separated, from config/dataset/*.yaml::table2_order)")
    p.add_argument("--dry-run", action="store_true", help="Only print the parsing result; no inference and no disk writes")
    return p


# --------------------------------------------------------------------------
# Test-set manifest parsing
# --------------------------------------------------------------------------
def _load_manifest(path):
    """Three manifest formats (json / yaml / txt), all returning [(name, path), ...]."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".json":
        with open(path, "r", encoding="utf-8") as fh:
            doc = json.load(fh)
        if isinstance(doc, dict):
            return [(str(k), str(v)) for k, v in doc.items()]
        out = []
        for it in doc:
            if isinstance(it, dict):
                out.append((str(it.get("name", "")), str(it.get("path", ""))))
            else:
                out.append(("", str(it)))
        return out
    if ext in (".yaml", ".yml"):
        import yaml
        with open(path, "r", encoding="utf-8") as fh:
            doc = yaml.safe_load(fh) or {}
        if isinstance(doc, dict):
            doc = doc.get("datasets", doc)
        if isinstance(doc, dict):
            return [(str(k), str(v)) for k, v in doc.items()]
        return [("", str(x)) for x in doc]
    out = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            s = line.strip()
            if s and not s.startswith("#"):
                out.append(("", s))
    return out


def parse_specs(cli_specs, dids, from_scores):
    """Expand --test-data / --dids / --from-scores -> [(name, spec)]."""
    specs = []
    if from_scores:
        return [("", os.path.abspath(os.path.expanduser(from_scores)))]
    for raw in cli_specs:
        for one in str(raw).split(","):
            one = one.strip()
            if not one:
                continue
            if "=" in one:
                name, path = one.split("=", 1)
                specs.append((name.strip(), path.strip()))
            else:
                specs.append(("", one))
    for d in str(dids or "").split(","):
        d = d.strip()
        if d:
            specs.append(("", d))
    # Expand manifest files one more level (lines inside a manifest may still carry name=path)
    flat = []
    for name, path in specs:
        p = os.path.abspath(os.path.expanduser(path)) if not path.isdigit() else path
        if not path.isdigit() and os.path.isfile(p) and \
                os.path.splitext(p)[1].lower() in (".json", ".yaml", ".yml", ".txt"):
            for n2, p2 in _load_manifest(p):
                flat.append((name or n2, p2))
        else:
            flat.append((name, p))
    return flat


def _pyg_file(d):
    """Locate the PyG processed file; return (root, data_file)."""
    cand = os.path.join(d, "processed", "VerilogDataSet.dataset")
    if os.path.isfile(cand):
        return d, cand
    cand2 = os.path.join(d, "VerilogDataSet.dataset")
    if os.path.isfile(cand2):
        return d, cand2
    raise FileNotFoundError("Not a valid PyG dataset directory (VerilogDataSet.dataset not found): %s" % d)


def load_pyg(path_or_did, tmp_id):
    """Load gateNetlistDataset by DID or arbitrary directory, return (dataset, default name).

    For an arbitrary directory: temporarily register new_dataPath[tmp_id] and blank out
    tnd.path, reusing the official builder itself so that file / y / edge_index / num_features
    stay consistent with the full pipeline; restore immediately after construction so that
    other DIDs in the same process are not polluted.
    """
    from dataset import trojanNodeData_creator as tnd
    from eval.testset import NAME_OLD, NAME_NEW

    s = str(path_or_did)
    if s.isdigit():
        did = int(s)
        ds = tnd.gateNetlistDataset(did)
        name = NAME_OLD.get(did) or NAME_NEW.get(did) or ("DID_%d" % did)
        return (ds[0] if isinstance(ds, tuple) else ds), name

    d = os.path.abspath(os.path.expanduser(s))
    if os.path.isfile(d):
        d = os.path.dirname(os.path.dirname(d)) if os.path.basename(
            os.path.dirname(d)) == "processed" else os.path.dirname(d)
    root, _ = _pyg_file(d)
    saved = tnd.path
    tnd.path = ""
    tnd.new_dataPath[tmp_id] = root
    try:
        ds = tnd.gateNetlistDataset(tmp_id)
    finally:
        tnd.path = saved
        tnd.new_dataPath.pop(tmp_id, None)
    return (ds[0] if isinstance(ds, tuple) else ds), os.path.basename(root.rstrip("/"))


# --------------------------------------------------------------------------
# Forward pass and per-graph statistics
# --------------------------------------------------------------------------
def build_model(ckpt, ds, device, a):
    import torch
    import train.train_sota_v2 as S
    from eval.evaluate import build_model as _bm

    S.ACT_NAME = "leakyrelu"
    S.CLS_DROPOUT = 0.1
    S.FFN2_DROPOUT = 0.2
    model = _bm(ckpt, ds, device, hidden=a.hidden, layer=a.layer_num, ffn=a.ffn)
    with torch.no_grad():
        model.feature_expander.beta.fill_(float(a.force_beta))
    model.eval()
    print("[build] in=%d edge=%d cls=%d | H=%d L=%d FFN=%d | beta=%.2f | dev=%s"
          % (ds.num_features, len(ds[0].edge_attr[0]), ds.num_classes,
             a.hidden, a.layer_num, a.ffn,
             float(model.feature_expander.beta), device), flush=True)
    return model


def _pick_device(a):
    import torch
    if a.device:
        return torch.device(a.device)
    if torch.cuda.is_available():
        return torch.device("cuda:0")
    return torch.device("cpu")


def _stat(y, mask):
    import numpy as np
    y = np.asarray(y).ravel().astype(np.int8)
    m = np.asarray(mask, dtype=bool)
    tp = int((m & (y == 1)).sum())
    fp = int((m & (y == 0)).sum())
    fn = int((~m & (y == 1)).sum())
    tn = int((~m & (y == 0)).sum())
    pos = int((y == 1).sum())
    if pos == 0:                       # Benign circuit: R/P/F1/GDR undefined, write --
        r = p = f1 = hit = None
    else:
        r = 100.0 * tp / (tp + fn)
        p = 100.0 * tp / (tp + fp) if (tp + fp) else 0.0
        f1 = 2 * r * p / (r + p) if (r + p) else 0.0
        hit = int(tp > 0)
    fpr = 100.0 * fp / (fp + tn) if (fp + tn) else 0.0
    return dict(TP=tp, FP=fp, FN=fn, TN=tn, Recall=r, FPR=fpr,
                Precision=p, F1=f1, hit=hit)


def _warmup(decision):
    """Keep the first-import cost of numpy / scipy.sparse out of the per-circuit timing."""
    import numpy as np
    s = np.array([0.9, 0.5, 0.1], dtype=np.float64)
    ei = np.array([[0, 1], [1, 2]], dtype=np.int32)
    DEC.decide(s, ei, decision)
    DEC.pure(s, 0.99)


def _record(dataset, source, circuit_name, score, y, ei, a, decision, t_forward):
    """Produce both decide / pure metric sets and their respective timings for one circuit."""
    rec = dict(dataset=dataset, source=source, circuit_name=circuit_name,
               circuit_size=int(len(y)), HT_size=int((y == 1).sum()), modes={})
    for mode in RPT.MODES:
        t0 = time.perf_counter()
        if mode == "decide":
            mask, _, _ = DEC.decide(score, ei, decision)
        else:
            mask = DEC.pure(score, a.pure_threshold)
        st = _stat(y, mask)
        st["time_s"] = float(t_forward) + (time.perf_counter() - t0)
        rec["modes"][mode] = st
    return rec


def _order_key(name, order):
    """Sort datasets by the given order; unlisted ones go after in alphabetical order."""
    if name in order:
        return (0, order.index(name), name)
    return (1, 0, name)


def _npz_datasets(specs, a, decision, limit, order=None):
    """Directly reuse node-score npz files: group -> apply two decision rules per group, no GPU or weights needed."""
    order = list(order or [])
    out = []
    for name, path in specs:
        d = os.path.abspath(os.path.expanduser(path))
        if not os.path.isdir(d):
            raise FileNotFoundError("Score directory does not exist: %s" % d)
        files = sorted(glob.glob(os.path.join(d, "*.npz")))
        if not files:
            raise RuntimeError("No *.npz in the score directory: %s" % d)
        groups = OrderedDict()
        for f in files:
            import numpy as np
            t0 = time.perf_counter()
            z = np.load(f)
            y = z["y"].astype(np.int8)
            s = z["score"].astype(np.float64)
            n = min(s.size, y.size)
            ds_name = name or str(z["name"])
            groups.setdefault(ds_name, []).append(
                (SC.relpath(str(z["fname"])) or os.path.basename(f),
                 s[:n], y[:n], z["ei"], time.perf_counter() - t0))
        for items in groups.values():
            items.sort(key=lambda x: x[0])       # Sort by circuit relative path, not literal npz filename order
        for ds_name in sorted(groups, key=lambda n: _order_key(n, order)):
            items = groups[ds_name][:limit] if limit else groups[ds_name]
            for rel, s, y, ei, t_load in items:
                out.append(_record(ds_name, d, rel, s, y, ei, a, decision, t_load))
        print("[npz] %s -> %d datasets / %d graphs"
              % (d, len(groups), sum(len(v[:limit]) if limit else len(v) for v in groups.values())),
              flush=True)
    return out


def _pyg_datasets(specs, a, decision, limit, ckpt):
    """Load PyG datasets by directory/DID -> actually run the forward pass -> two decision rules per graph."""
    import numpy as np
    import torch
    from torch_geometric.loader import DataLoader

    datasets = []
    for i, (name, path) in enumerate(specs):
        ds, default_name = load_pyg(path, 990000 + i)
        datasets.append((name or default_name, path, ds))
    if not datasets:
        return []
    if not ckpt or not os.path.isfile(os.path.abspath(ckpt)):
        raise FileNotFoundError("PyG mode requires a valid --ckpt: %r" % ckpt)
    device = _pick_device(a)
    model = build_model(os.path.abspath(ckpt), datasets[0][2], device, a)

    out = []
    for ds_name, path, ds in datasets:
        t_ds = time.perf_counter()
        n = len(ds) if not limit else min(len(ds), limit)
        print("[pyg] %s <- %s  graphs=%d/%d" % (ds_name, path, n, len(ds)), flush=True)
        for i, g in enumerate(DataLoader(ds, batch_size=1, shuffle=False)):
            if limit and i >= limit:
                break
            t0 = time.perf_counter()
            gg = g.to(device)
            with torch.no_grad():
                o = model(gg)
                z = o[0] if isinstance(o, (tuple, list)) else o
                p = torch.softmax(z, dim=-1)[:, 1]
            s = p.detach().cpu().numpy().astype(np.float64)
            y = g.y.detach().cpu().numpy().ravel().astype(np.int8)
            ei = gg.edge_index.detach().cpu().numpy()
            t_forward = time.perf_counter() - t0
            f = getattr(g, "file", ["?"])
            full = str(f[0] if isinstance(f, (list, tuple)) else f)
            rel = SC.relpath(full) or os.path.basename(full)
            out.append(_record(ds_name, str(path), rel, s, y, ei, a, decision, t_forward))
        print("[pyg] %s done  %.1fs" % (ds_name, time.perf_counter() - t_ds), flush=True)
    return out


# --------------------------------------------------------------------------
# Main pipeline
# --------------------------------------------------------------------------
def main(argv=None):
    a = build_parser().parse_args(argv)
    decision = json.loads(a.decision_json) if a.decision_json else {}
    decision = DEC.normalize(decision)
    specs = parse_specs(a.test_data, a.dids, a.from_scores)
    if not specs:
        raise SystemExit("[stage1_only] No test set: provide --test-data / --dids / --from-scores")
    def _is_score_dir(p):
        p = os.path.abspath(os.path.expanduser(str(p)))
        return (not str(p).isdigit()) and os.path.isdir(p) and \
            bool(glob.glob(os.path.join(p, "*.npz")))

    score_specs = [(n, p) for n, p in specs if _is_score_dir(p)]
    pyg_specs = [(n, p) for n, p in specs if not _is_score_dir(p)]
    source_mode = ("npz-scores" if not pyg_specs else
                   "pyg-forward" if not score_specs else "mixed")

    print("=" * 78)
    print("stage1_only  specs=%d (npz=%d / pyg=%d)  mode=%s  limit=%d"
          % (len(specs), len(score_specs), len(pyg_specs), source_mode,
             a.limit_graphs))
    for n, p in specs:
        print("  - %-24s %s" % (n or "(auto)", p))
    print("  ckpt=%s  H/L/FFN=%d/%d/%d  beta=%.2f  pure_thr=%.4f"
          % (a.ckpt or "(unused)", a.hidden, a.layer_num, a.ffn,
             a.force_beta, a.pure_threshold))
    print("=" * 78, flush=True)
    if a.dry_run:
        print("[dry-run] No forward pass executed, nothing written to disk")
        return 0

    _warmup(decision)
    order = [x.strip() for x in (a.dataset_order or "").split(",") if x.strip()]
    records = []
    if score_specs:
        records += _npz_datasets(score_specs, a, decision, a.limit_graphs, order)
    if pyg_specs:
        records += _pyg_datasets(pyg_specs, a, decision, a.limit_graphs, a.ckpt)
    if not records:
        raise SystemExit("[stage1_only] No graphs were processed")

    dflt = DEC.FROZEN_DEFAULT
    meta = dict(
        tag=a.tag or os.path.basename(a.name),
        model_name=a.model_name,
        ckpt=a.ckpt or "(reusing node scores, no weights loaded)",
        arch=dict(hidden=a.hidden, layer_num=a.layer_num, ffn=a.ffn,
                  force_beta=a.force_beta),
        device=(a.device or ("cpu" if not pyg_specs else str(_pick_device(a)))),
        decision=dict(decision),
        decision_is_default=all(float(decision.get(k, -1)) == float(v)
                                for k, v in dflt.items()),
        pure_threshold=a.pure_threshold,
        source_mode=source_mode,
        datasets=[dict(name=n, path=str(p)) for n, p in specs],
        n_graphs=len(records),
        limit_graphs=a.limit_graphs,
        env={k: os.environ.get(k, "") for k in
             ("TS_ARCH", "EXP_CLS_GNN", "V2_BETA_INIT", "V2_FORCE_BETA",
              "V4_HIDDEN", "V4_LAYER_NUM", "V4_FFN")},
        generated_at=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )
    paths = RPT.write_reports(records, a.out_dir, a.name, meta, meta["tag"])
    with open(os.path.join(a.out_dir, "run_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)
    print("\n--- stage1_only overall (infected test sets / benign test sets separated, %d graphs total) ---"
          % len(records))
    for mode in RPT.MODES:
        sp = RPT.overall_split(records, mode)
        i, b = sp["infected"], sp["benign"]
        if i:
            print("  %-6s [infected %d sets] R=%s  FPR=%s  P=%s  F1=%s  GDR=%s"
                  % (mode, sp["n_inf_datasets"], RPT._num(i["Recall"]),
                     RPT._num(i["FPR"], 4), RPT._num(i["Precision"]),
                     RPT._num(i["F1"]), RPT._num(i["GDR"])))
        if b:
            print("  %-6s [benign %d sets] FP_abs=%d  macroFPR=%s  pooledFPR=%s"
                  % (mode, sp["n_ben_datasets"], b["FP_abs"],
                     RPT._num(b["FPR_macro"], 4), RPT._num(b["FPR_pool"], 4)))
    for mode, p in paths.items():
        print("  [%s] -> %s" % (mode, p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
