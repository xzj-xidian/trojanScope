#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""eval/infer.py — Stage-1 node classification export (1428 graphs -> npz node scores).

Consolidated version of the original ``util/infer.py``: the model definition (core/), test set
loading (eval/testset.py), and dataset builder (dataset/) are all inside the project, so
--legacy-root is no longer needed, nor is borrowing the external workspace's train/evaluate
modules via sys.path.

Parts verbatim identical to the original _dumpv2.py conventions:
  * test DIDs = old numbering 4-15, 17-23 (internally mapped 233-252, 1428 graphs in total);
  * beta is forced at runtime to force-beta (paper convention St = exp(-2*pb0*pb1), default 2.0);
  * npz fields score / y / ei / name / fname, filename <did>_<idx>.npz;
  * no buff_veto post-processing (that switch is off by default and does not change the paper convention).
The only difference is that the output directory is specified by --out (default data/scores/<tag>),
and nothing is written back to the old workspace.

Usage (normally called by trojanScope.py / train/trainer.py, but can also be run
standalone):
    python eval/infer.py --ckpt model/st075/<...>/bestloss.pth \
        --out data/scores/stband_s075 --device cuda:2
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def build_parser():
    p = argparse.ArgumentParser("trojanScope eval/infer.py")
    p.add_argument("--ckpt", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--device", default="")
    p.add_argument("--tag", default="stage1")
    p.add_argument("--layer-num", type=int, default=8)
    p.add_argument("--hidden", type=int, default=96)
    p.add_argument("--ffn", type=int, default=1024)
    p.add_argument("--force-beta", type=float, default=2.0)
    p.add_argument("--limit-dids", default="", help="Only export a subset of DIDs, comma-separated (for diagnosis)")
    p.add_argument("--smoke", action="store_true", help="Only run a single-graph forward self-check")
    return p


def pick_gpu():
    import subprocess
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=index,memory.used",
             "--format=csv,noheader,nounits"], timeout=20).decode().strip()
        cand = []
        for ln in out.splitlines():
            a = ln.split(",")
            if len(a) == 2:
                cand.append((int(a[1].strip()), int(a[0].strip())))
        cand.sort()
        return "cuda:%d" % cand[0][1] if cand else "cuda:0"
    except Exception:
        return "cuda:0"


def main(argv=None):
    import numpy as np
    import torch
    from torch_geometric.loader import DataLoader

    a = build_parser().parse_args(argv)
    sys.dont_write_bytecode = True
    ckpt_abs = os.path.abspath(a.ckpt)
    out_abs = os.path.abspath(a.out)
    os.chdir(ROOT)                     # Same working directory as training (relative paths are based on the project root)

    import train.train_sota_v2 as S    # The sole training/model entry point (TS_ARCH=exp -> core.rnt_gnn_exp)
    from eval import testset as E

    S.ACT_NAME = "leakyrelu"
    S.CLS_DROPOUT = 0.1
    S.FFN2_DROPOUT = 0.2

    _dev = str(a.device or os.environ.get("V4_GPU") or pick_gpu())
    dev = torch.device("cuda:%s" % _dev if _dev.isdigit() else _dev)
    print("[infer] device=%s ckpt=%s" % (dev, ckpt_abs), flush=True)
    print("[infer] beta=%.2f feat=%d vstruct=%d attn=%d head=%d score=%s"
          % (S.V2_BETA_INIT, S.V2_FEAT, S.V2_VSTRUCT, S.V2_ATTN, S.V2_HEAD,
             S.V2_SCORE), flush=True)

    ds0 = E.get_ds("new", 4)
    model = S.rnt_GNN(in_features=ds0.num_features,
                      hidden_features=a.hidden,
                      edge_channel=len(ds0[0].edge_attr[0]),
                      out_features=ds0.num_classes,
                      layer_num=a.layer_num,
                      res_layer=S.hyperparameter["encoder_layer"],
                      transformer_head=S.hyperparameter["transformer_head"],
                      dim_feedforward=a.ffn,
                      add_noise=True)
    state = torch.load(ckpt_abs, map_location=dev)
    model.load_state_dict(state, strict=True)
    with torch.no_grad():
        model.feature_expander.beta.fill_(float(a.force_beta))
    model = model.to(dev).eval()
    print("[infer] beta(runtime)=%.2f" % float(model.feature_expander.beta), flush=True)

    if a.smoke:
        g = next(iter(DataLoader(ds0, batch_size=1, shuffle=False))).to(dev)
        with torch.no_grad():
            o = model(g)
            z = o[0] if isinstance(o, (tuple, list)) else o
            p = torch.softmax(z, dim=-1)[:, 1]
        print("[SMOKE OK] logits=%s p_min=%.4f p_max=%.4f"
              % (tuple(z.shape), float(p.min()), float(p.max())), flush=True)
        return 0

    outdir = out_abs
    os.makedirs(outdir, exist_ok=True)
    dids = ([int(x) for x in a.limit_dids.split(",") if x.strip()]
            if a.limit_dids else E.TEST_DIDS)
    total = 0
    for did in dids:
        ds = E.get_ds("new", did)
        for i, g in enumerate(DataLoader(ds, batch_size=1, shuffle=False)):
            gg = g.to(dev)
            with torch.no_grad():
                o = model(gg)
                z = o[0] if isinstance(o, (tuple, list)) else o
                p = torch.softmax(z, dim=-1)[:, 1]
            nm = str(getattr(g, "file", ["?"])[0])
            np.savez_compressed(
                os.path.join(outdir, "%d_%d.npz" % (did, i)),
                score=p.cpu().numpy().astype(np.float32),
                y=g.y.cpu().numpy().ravel().astype(np.uint8),
                ei=gg.edge_index.cpu().numpy().astype(np.int32),
                name=E.NAME_NEW[did], fname=nm)
            total += 1
        print("[infer] did=%-3d %-14s done" % (did, E.NAME_NEW[did]), flush=True)
    print("[infer] DONE n=%d out=%s" % (total, outdir), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
