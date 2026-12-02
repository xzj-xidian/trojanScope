# -*- coding: utf-8 -*-
"""eval/evaluate.py — single-threshold node-level evaluation (diagnostic entry point, not the paper convention).

Conventions
-----------
* node-level TP/FP/FN; graph-level GDR = "any node in the graph judged as Trojan";
* outputs two metric sets per dataset: "graph-equal-weight macro" and "node-level micro";
* additionally outputs 1000-bin histograms of positive/negative node scores, so arbitrary
  thresholds and AUPRC can be computed offline.

Relation to the paper's main results: the paper tables use ``util/metrics.py`` + frozen decision
``util/decision.py`` (macro/pooled dual convention + absolute FP count). This script is only for a
quick "single threshold, look at each circuit" diagnosis and must not be used for threshold /
hyperparameter selection.

The original implementation borrowed hyperparameter constants from the old workspace via
``from train import train_sota as S`` in eval/evaluate.py; after consolidation the model is built
directly from the project's ``train/train_sota_v2``, with H/L/FFN given explicitly on the command
line (default 96/8/1024, consistent with SOTA), no longer depending on any external workspace.

Usage:
    python eval/evaluate.py --ckpt model/st075/<...>/bestloss.pth --gpu 2 \
        --datasets 4,5,...,23 --csv /tmp/eval.csv
"""
import argparse
import csv
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from eval.testset import NAME_NEW, NAME_OLD, get_ds  # noqa: E402


def build_model(ckpt, ds, device, hidden=96, layer=8, ffn=1024):
    """Rebuild rnt_GNN the same way as train/train_sota_v2 (architecture given explicitly on the command line)."""
    import torch

    import train.train_sota_v2 as S
    S.ACT_NAME = "leakyrelu"
    S.CLS_DROPOUT = 0.1
    S.FFN2_DROPOUT = 0.2
    print("[BUILD] layer=%s hidden=%s ffn=%s in=%s edge=%s cls=%s"
          % (layer, hidden, ffn, ds.num_features, len(ds[0].edge_attr[0]), ds.num_classes))
    model = S.rnt_GNN(in_features=ds.num_features,
                      hidden_features=hidden,
                      edge_channel=len(ds[0].edge_attr[0]),
                      out_features=ds.num_classes,
                      layer_num=layer,
                      res_layer=S.hyperparameter["encoder_layer"],
                      transformer_head=S.hyperparameter["transformer_head"],
                      dim_feedforward=ffn,
                      add_noise=True)
    state = torch.load(ckpt, map_location=device)
    model.load_state_dict(state, strict=True)
    model = model.to(device).eval()
    return model


def extract_node_out(out):
    if isinstance(out, (tuple, list)):
        return out[0]
    return out


def auprc_from_hist(h_tro, h_ben, P):
    tp = fp = 0
    prev = 0.0
    ap = 0.0
    for i in range(999, -1, -1):
        tp += h_tro[i]
        fp += h_ben[i]
        rec = tp / P if P else 0.0
        prec = tp / (tp + fp) if (tp + fp) else 1.0
        ap += (rec - prev) * prec
        prev = rec
    return ap


def run(model, ds, device, thr=0.5):
    import torch
    from torch_geometric.loader import DataLoader

    rows = []
    h_tro = torch.zeros(1000, dtype=torch.float64)
    h_ben = torch.zeros(1000, dtype=torch.float64)
    for g in DataLoader(ds, batch_size=1, shuffle=False):
        g = g.to(device)
        with torch.no_grad():
            out = model(g)
        logits = extract_node_out(out)
        if logits.dim() == 1:
            logits = logits.unsqueeze(0)
        prob1 = torch.softmax(logits, dim=-1)[:, 1]
        pred = (prob1 > thr).long()
        y = g.y
        p1c = prob1.detach().float().cpu()
        yc = y.detach().cpu()
        if int((yc == 1).sum()) > 0:
            h_tro += torch.histc(p1c[yc == 1], bins=1000, min=0.0, max=1.0).double()
        if int((yc == 0).sum()) > 0:
            h_ben += torch.histc(p1c[yc == 0], bins=1000, min=0.0, max=1.0).double()
        tp = int(((pred == 1) & (y == 1)).sum())
        fp = int(((pred == 1) & (y == 0)).sum())
        fn = int(((pred == 0) & (y == 1)).sum())
        n = int(y.numel())
        pos = int(y.sum())
        rows.append(dict(nodes=n, pos=pos, tp=tp, fp=fp, fn=fn,
                         tpr=tp / pos if pos else float("nan"),
                         fpr=fp / (n - pos) if n > pos else float("nan"),
                         prec=tp / (tp + fp) if tp + fp else 0.0,
                         f1=2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0,
                         gdr=1 if (pos > 0 and tp > 0) else (0 if pos > 0 else int(fp > 0))))
    return rows, (h_tro, h_ben)


def summarize(rows, tag):
    tro = [r for r in rows if r["pos"] > 0]
    ben = [r for r in rows if r["pos"] == 0]
    m = lambda v: sum(v) / len(v) if v else float("nan")   # noqa: E731
    tp = sum(r["tp"] for r in rows)
    fp = sum(r["fp"] for r in rows)
    fn = sum(r["fn"] for r in rows)
    pos = sum(r["pos"] for r in rows)
    neg = sum(r["nodes"] - r["pos"] for r in rows)
    micro = dict(tpr=tp / pos if pos else float("nan"),
                 fpr=fp / neg if neg else float("nan"),
                 prec=tp / (tp + fp) if (tp + fp) else 0.0,
                 f1=2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0)
    return dict(tag=tag, n=len(rows), n_tro=len(tro), n_ben=len(ben),
                tpr=m([r["tpr"] for r in tro]),
                fpr=m([r["fpr"] for r in ben]) if ben else m([r["fpr"] for r in rows if r["nodes"] > r["pos"]]),
                prec=m([r["prec"] for r in tro]),
                f1=m([r["f1"] for r in tro]),
                gdr=m([r["gdr"] for r in tro]),
                micro_tpr=micro["tpr"], micro_fpr=micro["fpr"],
                micro_prec=micro["prec"], micro_f1=micro["f1"])


def main():
    import torch

    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--loader", default="new", choices=["old", "new"])
    ap.add_argument("--datasets", default="4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23")
    ap.add_argument("--gpu", type=int, default=3)
    ap.add_argument("--threshold", type=float, default=0.5)
    ap.add_argument("--hidden", type=int, default=96)
    ap.add_argument("--layer-num", type=int, default=8)
    ap.add_argument("--ffn", type=int, default=1024)
    ap.add_argument("--csv", default="")
    ap.add_argument("--hist-out", default="")
    args = ap.parse_args()

    device = torch.device("cuda:%d" % args.gpu)
    ids = [int(x) for x in args.datasets.split(",") if x.strip()]
    names = NAME_OLD if args.loader == "old" else NAME_NEW
    print("loader=%s  ckpt=%s  threshold=%.2f"
          % (args.loader, os.path.basename(args.ckpt), args.threshold))

    model = None
    hist_dump = {}
    all_rows = []
    print("\n%-6s %-14s %7s %7s %9s %7s %7s %7s %8s"
          % ("id", "name", "TPR", "FPR", "Prec", "F1", "GDR", "AUPRC", "microF1"))
    for did in ids:
        t0 = time.time()
        ds = get_ds(args.loader, did)
        if model is None:
            model = build_model(args.ckpt, ds, device,
                                hidden=args.hidden, layer=args.layer_num, ffn=args.ffn)
        rows, (h_tro, h_ben) = run(model, ds, device, thr=args.threshold)
        s = summarize(rows, names.get(did, str(did)))
        P = sum(r["pos"] for r in rows)
        aprc = auprc_from_hist(h_tro.tolist(), h_ben.tolist(), P) if P else float("nan")
        if args.hist_out:
            hist_dump[str(did)] = dict(pos=P,
                                       neg=sum(r["nodes"] - r["pos"] for r in rows),
                                       h_tro=h_tro.tolist(), h_ben=h_ben.tolist())
        for r in rows:
            r["dataset"] = s["tag"]
            r["did"] = did
        all_rows.extend(rows)
        print("%-6d %-14s %7.4f %7.2e %9.4f %7.4f %7.4f %7.4f %8.4f  (%.0fs)"
              % (did, s["tag"], s["tpr"], s["fpr"], s["prec"], s["f1"], s["gdr"], aprc,
                 s["micro_f1"], time.time() - t0))

    tro = [s for s in [summarize([r for r in all_rows if r["did"] == d], str(d)) for d in ids]
           if s["n_tro"] > 0]
    m = lambda k: sum(x[k] for x in tro) / len(tro)   # noqa: E731
    print("\nTrojan-set mean (n=%d, graph-equal-weight macro): TPR=%.4f  FPR=%.2e  Prec=%.4f  F1=%.4f  GDR=%.4f"
          % (len(tro), m("tpr"), m("fpr"), m("prec"), m("f1"), m("gdr")))
    print("Trojan-set mean (node-level micro): TPR=%.4f  FPR=%.2e  Prec=%.4f  F1=%.4f"
          % (m("micro_tpr"), m("micro_fpr"), m("micro_prec"), m("micro_f1")))

    if args.csv:
        os.makedirs(os.path.dirname(args.csv) or ".", exist_ok=True)
        with open(args.csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["dataset", "did", "nodes", "pos", "tp", "fp",
                                              "fn", "tpr", "fpr", "prec", "f1", "gdr"])
            w.writeheader()
            for r in all_rows:
                w.writerow({k: r.get(k, "") for k in w.fieldnames})
        print("-> %s" % args.csv)
    if args.hist_out:
        os.makedirs(os.path.dirname(args.hist_out) or ".", exist_ok=True)
        with open(args.hist_out, "w") as f:
            json.dump(hist_dump, f)
        print("-> %s" % args.hist_out)


if __name__ == "__main__":
    main()
