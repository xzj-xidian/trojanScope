# -*- coding: utf-8 -*-
"""core — CAG-Net model definitions (self-contained within the project).

    rnt_gnn_clean.py   Final paper backbone (FeatureExpander / EdgeFeatureUpdater /
                       EdgeGuidedAttention / rnt_GNN), the baseline implementation with all switches off
    rnt_gnn_exp.py     Experimental derivative (for single-variable tuning), with defaults bit-for-bit equivalent to clean;
                       SOTA (exp_clsgnn_H96, EXP_CLS_GNN=1) follows this branch

    Both files were migrated verbatim from the original HT_Detection root directory; the only change was converting
    ``from rnt_gnn_clean import ...`` into a relative import within the package, leaving the algorithm body untouched.
    The training entry point train/train_sota_v2.py and the export entry point eval/infer.py both take models from here,
    and no longer point sys.path at an external workspace.
"""
