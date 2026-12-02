# -*- coding: utf-8 -*-
"""eval - Stage-1 (CAG-Net) evaluation and score export.

    testset.py        Loading of the fixed 1428-graph test set (DID <-> circuit name), shared by
                      infer/evaluate (not named dataset.py: when running eval/*.py directly the
                      script directory is at the front of sys.path, which would shadow the project
                      root's dataset/ package of the same name)
    infer.py          Per-graph forward pass -> npz node scores (the sole data exchange format
                      between Stage-1/Stage-2)
    evaluate.py       Single-threshold node-level evaluation CLI (TPR/FPR/Prec/F1/GDR/AUPRC)
    stage1_only.py    Stage-1 only: weights + test datasets -> two per-circuit Markdown reports
    stage1_report.py  Table formatting and statistics for the two reports, with no table backfill

All modules import the project's core/ and dataset/ directly; the data root is
determined by TND_ROOT (default <project>/data/pyg).
"""
