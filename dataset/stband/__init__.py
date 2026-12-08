# -*- coding: utf-8 -*-
"""dataset/stband/ -- build paired training sets by St insertion band (self-contained within the project).

Two files:
    ops.py            netlist operators (parse host, collect candidates by St band, find path-independent pools)
    pair_transform.py per-graph St-band transformation of the main training pool (sole entry point; CLI in its docstring)

Relationship to historical artifacts (DID 268/269): the same transformation chain and the same per-file random seed
`stable_seed(pool, rel, tag)` mean that rerunning the same tag should be byte-for-byte identical to the existing dataset;
adding a band only changes the tag and [lo,hi), everything else stays the same.
"""
