# -*- coding: utf-8 -*-
"""dataset -- PyG dataset construction (self-contained within the project).

    trojanNodeData_creator.py   the sole dataset builder (gateNetlistDataset / MergedDataset)
    build_one_did.py            single-DID rebuild entry point (called per DID during parallel builds)
    stband/                     St-band pool construction and implant/verification transforms
                                (ops.py, pair_transform.py, reimplant_trit_oob.py, verify_band.py)

Data roots are always determined by environment variables, defaulting to in-project directories:
    TND_ROOT           <project>/data/pyg       root for storing/loading PyG datasets
    TND_MERGE_ROOT     <project>/data/merge     root for the training-pool merge cache
    TND_NETLIST_ROOT   <project>/data/netlists  root for original netlists of the two training bands
    TS_LLM_MODEL_DIR   <project>/data/models/minilm  gateText embedding model (MiniLM)
All are injected uniformly by util/config.py::build_env; no manual setup is needed from the command line or PyCharm.
"""
