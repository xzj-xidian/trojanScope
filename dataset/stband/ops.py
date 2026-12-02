# -*- coding: utf-8 -*-
"""ops.py -- netlist operators for St-band generation (verbatim consolidated from revision_scr/revision_exp/gen_rnt3.py).

Only operators relevant to this project's St-band transformation are kept:
  prepare_circuit        parse a host once and export the structures needed for pb1/pb0 / driver table / valid nets / path-independent pools
  collect_candidates_st  collect candidate trigger nets in St interval [lo,hi] (excluding constant nets)
  path_independent_pool  bitset greedy search for a path-independent trigger-node subset (back edges removed first for cyclic graphs)
  build_instance_table / build_payload_pool / gate_graph / output_gate_all / quiet

Dependencies are all in-project: util.parseNetlist_oop (OOP parser exposing pb1/pb0 for each net).
Function bodies have not been semantically modified, making byte-for-byte alignment with historical artifacts easy.
"""
import collections
import contextlib
import io
import math
import os
import random

import networkx as nx

from util import parseNetlist_oop as pn  # noqa: E402


def build_instance_table(gate_instance_info):
    """Render gate instance information into a dict of Verilog statements (instance name -> statement).

    Note: the original insert_trojan2 rewrote the port list in place; this version uses pure functional construction to avoid side effects.
    """
    table = {}
    for entry in gate_instance_info:
        module_type, instance_name, port, wire = entry[0], entry[2], entry[3], entry[4]
        ports = ",".join(".%s(%s)" % (p, w) for p, w in zip(port, wire))
        table[instance_name] = "%s %s(%s);\n" % (module_type, instance_name, ports)
    return table


def gate_graph(edge_index):
    """Build a NetworkX directed graph from edge indices for reachability checks."""
    g = nx.DiGraph()
    src, dst = edge_index[0], edge_index[1]
    g.add_nodes_from(range(max(max(src), max(dst)) + 1))
    g.add_edges_from(zip(src, dst))
    return g


# --------------------------------------------------------------------------
# Trigger node sampling
# --------------------------------------------------------------------------


def collect_candidates(pb1, pb0, lo, hi, valid_wires):
    """Collect candidate trigger nets falling in the interval (lo, hi].

    A net qualifies when either pb1 or pb0 falls in the interval, consistent with the criterion of the original sampleWithArrange.
    """
    out = []
    seen = set()
    for prob in (pb1, pb0):
        for wire, value in prob.items():
            if lo < value <= hi and wire in valid_wires and wire not in seen:
                seen.add(wire)
                out.append(wire)
    return out


def stealth(prob):
    """Stealthiness St of a single net = exp(-2p(1-p)), where p is the minority value probability."""
    p = min(prob, 1.0 - prob)
    return math.exp(-2.0 * p * (1.0 - p))


def collect_candidates_st(pb1, pb0, st_lo, st_hi, valid_wires):
    """Collect candidate trigger nets in the closed St interval [st_lo, st_hi].

    The paper describes the insertion band in terms of St rather than signal probability (R_imp = [0.85, 1.0));
    sampling directly in the same quantity avoids inconsistencies from converting between p and St. Constant nets with p=0
    (tie-off driven) satisfy St=1, but as trigger inputs they would make the activation condition constantly true, so they are excluded and counted separately.

    Returns:
        (list of candidate nets, number of excluded constant nets)
    """
    out = []
    seen = set()
    n_const = 0
    for prob_map in (pb1, pb0):
        for wire, value in prob_map.items():
            if wire not in valid_wires or wire in seen:
                continue
            p = min(value, 1.0 - value)
            if p <= 0.0:
                seen.add(wire)
                n_const += 1
                continue
            st = math.exp(-2.0 * p * (1.0 - p))
            if st_lo - 1e-12 <= st <= st_hi + 1e-12:
                seen.add(wire)
                out.append(wire)
    return out, n_const


def _relation_masks(graph, cand_nodes):
    """Compute bitsets of "descendant candidates" and "ancestor candidates" for all nodes at once, for path-independence checks.

    Propagate once in reverse and once in forward topological order:
        desc[u] = bit(u) | OR_{v in succ(u)} desc[v]   -- which candidates are among u's descendants
        anc[u]  = bit(u) | OR_{v in pred(u)} anc[v]    -- which candidates are among u's ancestors
    A reachability relation in either direction between two candidates a and b is equivalent to
    bit[b] in desc[a] U anc[a] (also equivalent to bit[a] in desc[b] U anc[b]).

    Compared with calling nx.descendants per candidate (a BFS over the whole graph for each, with huge Python-level object
    overhead), each edge here needs only one big-integer bitwise OR, costing O((V+E)·k/64).

    Args:
        graph: directed graph (nx.DiGraph) whose nodes are integer indices.
        cand_nodes: list of candidate nodes; duplicates are removed automatically.

    Returns:
        (desc, anc, bit). The first two map node -> bitset; bit maps candidate -> its own bit.
        Cyclic graphs have back edges removed before propagation, so there is no degenerate case.
    """
    # Gate-level netlists commonly contain combinational feedback (especially ITC'99 sequential circuits; b14's largest strongly connected component alone covers
    # 75% of nodes). Checking reachability directly on a cyclic graph makes almost every pair inside an SCC mutually reachable, so the path-independent pool
    # degenerates to 1 (b17: only 1 selected out of 6058 candidates), which fits no template; moreover
    # nx.topological_sort raises an exception on a cyclic graph, making the bitset propagation below fail entirely and
    # silently fall back to per-node BFS (b17 thus spent 129 s extra). Here we follow the same strategy as parseNetlist:
    # delete back edges first, then perform the check on the DAG.
    G = graph
    try:
        order = list(nx.topological_sort(G))
    except nx.NetworkXUnfeasible:
        G = graph.copy()
        pn.break_cycles(G)
        order = list(nx.topological_sort(G))

    bit = {}
    for i, v in enumerate(sorted(set(cand_nodes))):
        bit[v] = 1 << i

    desc, anc = {}, {}
    succ, pred = G.succ, G.pred
    for u in reversed(order):
        m = bit.get(u, 0)
        for v in succ[u]:
            m |= desc.get(v, 0)
        desc[u] = m
    for u in order:
        m = bit.get(u, 0)
        for v in pred[u]:
            m |= anc.get(v, 0)
        anc[u] = m
    return desc, anc, bit


def path_independent_pool(candidates, graph, gate_index, output_gate, rng, cap=None,
                          restarts=8):
    """Greedily find a path-independent subset of trigger nodes.

    Hierarchical triggers require rare signals to be mutually independent (no upstream/downstream relation); otherwise the trigger
    condition degenerates to a single-point condition, weakening the regional property. The original implementation called nx.has_path
    pairwise (O(n^2) BFSs); later versions computed a descendant set once per candidate; here bitsets reduce the check to O(1):
    maintain an accumulated bitset rel |= desc[k] | anc[k], so a new candidate needs only one bitwise AND to determine whether it is
    reachable from/to an already selected node. Without this, pairwise comparison of O(selected x candidates) on large circuits can
    stretch a single survey to over ten minutes (223 s measured on b17).

    Greedy selection is sensitive to processing order, so multiple random restarts are used and the largest subset kept, avoiding an
    accidentally too-small candidate pool due to draw order (empirically the same circuit and interval can oscillate between 5 and 27).

    Args:
        candidates: list of candidate net names.
        graph: directed graph built from edge indices (nodes are integer indices).
        gate_index: gate instance name -> graph node index.
        output_gate: net name -> gate instance name driving it.
        restarts: number of random restarts.
    """
    # Net name -> graph node (the original implementation did the same mapping via output_gate followed by indexHashGate.index)
    pool = []
    for wire in candidates:
        gate = output_gate.get(wire)
        if gate in gate_index:
            pool.append((wire, gate_index[gate]))
    if cap is not None and len(pool) > cap:
        pool = rng.sample(pool, cap)
    if not pool:
        return []

    # Descendant/ancestor masks; falls back to per-node BFS when cycles are present
    desc, anc, bit = _relation_masks(graph, [n for _, n in pool])
    if desc is None:
        descs = {}
        for _, node in pool:
            if node not in descs:
                descs[node] = nx.descendants(graph, node)

    best = []
    for _ in range(restarts):
        order = pool[:]
        rng.shuffle(order)
        kept_wires = []
        if desc is None:
            kept_nodes = []
            for wire, node in order:
                if any((node in descs[k]) or (k in descs[node]) for k in kept_nodes):
                    continue
                kept_wires.append(wire)
                kept_nodes.append(node)
        else:
            rel = 0
            for wire, node in order:
                b = bit[node]
                if b & rel:            # Reachable from/to an already selected node in either direction
                    continue
                kept_wires.append(wire)
                rel |= desc[node] | anc[node]
        if len(kept_wires) > len(best):
            best = kept_wires
    return best


# --------------------------------------------------------------------------
# normal mixing sampling (PEND-21)
# --------------------------------------------------------------------------


def pool_relation_masks(ctx, wires):
    """Cache descendant/ancestor bitsets of candidate pools per host for reuse in path-independence checks.

    Every infected graph of the same host shares the same graph and the same candidate pool, so masks need to be cached only once per host;
    recomputing per graph would amplify the verification cost of 1548 graphs into a full bitset propagation each time (seconds per large circuit).
    """
    key = tuple(sorted(set(wires)))
    cached = ctx.get("_masks")
    if cached is not None and cached[0] == key:
        return cached[1], cached[2], cached[3]
    nodes = []
    for wire in key:
        gate = ctx["parser"]._output_gate.get(wire)
        idx = ctx["gate_index"].get(gate) if gate is not None else None
        if idx is not None:
            nodes.append(idx)
    desc, anc, bit = _relation_masks(ctx["nxg"], nodes)
    ctx["_masks"] = (key, desc, anc, bit)
    return desc, anc, bit


def path_independent_check(ctx, wires, masks=None):
    """Check whether a set of trigger nets is pairwise free of upstream/downstream relations (also requiring nets to be distinct).

    Complements the greedy filtering of path_independent_pool: this only checks, for re-verification after mixing samples from
    the "main-band pool + normal pool", ensuring that mixing in normal signals does not break the independence of hierarchical triggers.
    If any candidate cannot be mapped to a graph node, return False (the caller then chooses another).
    """
    desc, anc, bit = masks if masks is not None else pool_relation_masks(ctx, wires)
    rel = 0
    seen = set()
    for wire in wires:
        gate = ctx["parser"]._output_gate.get(wire)
        idx = ctx["gate_index"].get(gate) if gate is not None else None
        if idx is None or idx not in bit or wire in seen:
            return False
        seen.add(wire)
        if bit[idx] & rel:
            return False
        rel |= desc[idx] | anc[idx]
    return True


class NormalRotator:
    """Host-level normal-net rotator (PEND-21).

    A single host produces dozens to hundreds of infected graphs. If each graph independently samples a random normal pool, a few
    nets that "happen not to conflict with main-band slots" get hit repeatedly -- empirically, for host des_area, 99 of the 132 normal
    slots across 134 graphs landed on the same net (75%), because that host's normal candidates are almost all upstream/downstream of
    main-band candidates, leaving only one or two satisfying path independence.

    The fix: shuffle the normal pool into a fixed order per host and consume it sequentially, reshuffling when exhausted.
    The seed comes from the host hash, so results are reproducible; sequential consumption guarantees even coverage within a host.
    """

    def __init__(self, order, seed):
        self.order = sorted(order)
        self.seed = seed
        self.round = 0
        self.i = 0
        random.Random("%s|0" % seed).shuffle(self.order)

    def pick(self, k, allowed):
        """Take k nets belonging to allowed from the shuffled order (sequential consumption, no rollback)."""
        out = []
        n = len(self.order)
        if n == 0 or k <= 0:
            return out
        scanned = 0
        while len(out) < k and scanned < n:
            wire = self.order[self.i % n]
            self.i += 1
            scanned += 1
            if wire in allowed and wire not in out:
                out.append(wire)
        if self.i >= 2 * n:                      # After one full round, reshuffle and continue
            self.round += 1
            self.i = 0
            random.Random("%s|%d" % (self.seed, self.round)).shuffle(self.order)
        return out


def sample_trigger_mix(main_pool, normal_pool, need, rng, ctx=None,
                       mode="quota", share=0.10, n_normal=5, tries=24,
                       rotator=None, min_normal=1, k_override=None):
    """Sample trigger nets for one infected graph over the "main-band pool + normal pool" (PEND-21).

    Historical recipe: `HT_Detection/netlist/oc_parser.py:insert_trojan2` took, for each Trojan,
    `sample_with_arrange(main band, 200) + sample_with_arrange(normal band, 5)` and then
    `random.sample(combined pool, need)` -- normal was a soft mixing at the [pool] level, with the ratio decided by
    5/(main pool + 5) (~2.4%), and did not guarantee that every Trojan carried a normal net. The St-band chain
    (gen_rnt3 -> ops/pair_transform) originally had no such step at all.

    This function restores it and makes **every graph carry normal**: `k = max(min_normal, round(need*share))`. This both
    guarantees "a normal signal is always among the injected signals" and avoids rounding small `need` down to zero mixing
    (under the old convention, 085/075 had 102/126 zero-mixing graphs).

    Two other differences from the old version:
      1. Normal nets are no longer required to be pairwise path-independent from main-band slots. The main-band pool is itself
         path-independent; if a normal net is upstream/downstream of a main-band slot, the trigger logic still holds (just no longer
         independent), and the historical recipe did not check this either. Forcing it would shrink the feasible set to one or two nets
         (see NormalRotator's description), creating a false signal of "single-net monopoly".
      2. Normal nets are consumed sequentially via a host-level rotator, guaranteeing even coverage within a host;
         without a rotator, fall back to random sampling (for self-testing only).

    Args:
        main_pool: path-independent pool of the main band (caller has excluded payload detours and original trigger nets).
        normal_pool: pool of the normal band (also pre-filtered).
        need: number of trigger nets required by this graph (= number of input ports of the Trojan line).
        ctx: return value of prepare_circuit; used only for counting n_related (does not alter selection).
        rotator: NormalRotator, reused per host.
        min_normal: minimum number of normal nets mixed into each graph (default 1).

    Returns:
        (wires, info). wires=None means even the two pools together cannot satisfy need, so the caller discards the graph.
        info contains n_normal / n_main / share / mode / degraded / n_normal_short /
        normal_wires / n_related (number of normal nets with path relations to main-band slots).
    """
    main_ok = list(main_pool)
    main_set = set(main_ok)
    norm_ok = [w for w in normal_pool if w not in main_set]
    empty = dict(n_normal=0, n_main=0, share=0.0, mode=mode, degraded=False,
                 tries=0, normal_wires=[], n_normal_short=0, n_related=None)
    if need <= 0:
        return [], dict(empty)
    if not main_ok and not norm_ok:
        return None, dict(empty)

    if k_override is not None:
        # Pilot arm: k is decided by an independent RNG supplied by the caller, so the main rng is not consumed; this keeps the random stream
        # identical to the quota control arm (the only difference is k itself, not an advanced sampling state).
        k = int(k_override)
    elif mode == "randhalf":
        # Random normal slots, capped at floor(need/2) (author's instruction of 2026-11-14).
        kmax = max(0, need // 2)
        k = rng.randint(0, kmax) if kmax else 0
    elif mode == "quota":
        # Use round-half-up (+0.5) rather than int(): Python 3's round is banker's rounding,
        # so with need=5, round(0.5)=0 would erase "1 in every 10" mixing entirely.
        k = int(need * share + 0.5)
        k = max(k, min_normal)                   # At least one normal net is mandatory
    else:                                        # hist: replicate the 5/205 soft mixing
        k = n_normal
    k = min(k, max(0, need - 1), len(norm_ok))   # Reserve at least one slot for the main band
    if len(main_ok) < need - k:                  # If the main band is insufficient, let normal fill more slots
        k = min(len(norm_ok), need - len(main_ok))
    if len(main_ok) + k < need:
        return None, dict(empty)

    picks_m = rng.sample(main_ok, need - k)
    allowed = set(norm_ok)
    picks_n = []
    if k:
        if rotator is not None:
            picks_n = rotator.pick(k, allowed)
        rest = [w for w in norm_ok if w not in picks_n]
        if len(picks_n) < k and rest:            # If rotation cannot find enough, fill randomly
            take = min(k - len(picks_n), len(rest))
            picks_n += rng.sample(rest, take)

    n_rel = None
    if ctx is not None and picks_m and picks_n:
        try:
            masks = pool_relation_masks(ctx, picks_m + picks_n)
            rel = 0
            for w in picks_m:
                gate = ctx["parser"]._output_gate.get(w)
                idx = ctx["gate_index"].get(gate) if gate is not None else None
                if idx is not None and idx in masks[2]:
                    rel |= masks[2][idx] | masks[0][idx] | masks[1][idx]
            n_rel = 0
            for w in picks_n:
                gate = ctx["parser"]._output_gate.get(w)
                idx = ctx["gate_index"].get(gate) if gate is not None else None
                if idx is not None and idx in masks[2] and (masks[2][idx] & rel):
                    n_rel += 1
        except Exception:                        # A failure in statistics does not affect sampling correctness
            n_rel = None

    picks = picks_m + picks_n
    return picks, dict(n_normal=len(picks_n), n_main=len(picks_m),
                       share=len(picks_n) / float(need), mode=mode,
                       degraded=len(picks_n) < min_normal,
                       n_normal_short=max(0, min_normal - len(picks_n)),
                       tries=1, normal_wires=list(picks_n), n_related=n_rel)


# --------------------------------------------------------------------------
# Single-file injection
# --------------------------------------------------------------------------


def build_payload_pool(parser, instance_table):
    """Nets driven by a gate that can carry a payload.

    Constraints (the original implementation took wireList directly, which could select primary inputs and nets not driven by any gate,
    causing output_gate to map a primary input to itself and raising KeyError on rename):
      - the net must be driven by some gate;
      - the driving gate must be in the instance table;
      - the net must actually appear in that gate's instance statement so the rename can hit;
      - primary inputs / primary outputs are excluded.
    """
    forbidden = set(parser._primInput) | set(parser._primOutput)
    pool = []
    for wire, gate in parser._output_gate.items():
        if wire in forbidden or "temp" in wire:
            continue
        stmt = instance_table.get(gate)
        if stmt is None or ("(%s)" % wire) not in stmt:
            continue
        pool.append(wire)
    return pool


def quiet(fn, *a, **kw):
    """Suppress the parser's debug prints."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        return fn(*a, **kw)



# ==================== TS_POOL_PROB_BACKEND patch (2026-11-18) ====================
# Probability-convention switch during pool construction. Empty/"S" behaves verbatim like the historical version (single pass + depth 30).
# "I" switches to Gauss-Seidel sweeps to a fixed point, matching prob_extract.run_backend('I').
_POOL_BACKEND = os.environ.get("TS_POOL_PROB_BACKEND", "")
_POOL_TOL = float(os.environ.get("TS_POOL_TOL", "1e-9"))
_POOL_MAXSWEEP = int(os.environ.get("TS_POOL_MAXSWEEP", "400"))


def apply_pool_prob_backend(parser):
    """Rewrite the parser's _pb1_edge / _pb0_edge according to TS_POOL_PROB_BACKEND (in place)."""
    mode = os.environ.get("TS_POOL_PROB_BACKEND", "")
    if mode in ("", "S", "S30"):
        return
    if mode != "I":
        raise ValueError("unknown TS_POOL_PROB_BACKEND=%r" % mode)
    nii = parser._nodeInstanceInfo
    pb1, pb0 = parser._pb1_edge, parser._pb0_edge
    # As in prob_extract: reset all gate outputs to 0.5, keeping constant terms at their truth values
    for name, val in nii.items():
        for o in val[2]:
            pb1[o] = 0.5
            pb0[o] = 0.5
    for k, v0, v1 in (("0", 1.0, 0.0), ("1", 0.0, 1.0), ("1x", 0.5, 0.5)):
        pb0[k] = v0
        pb1[k] = v1
    d = 0.0
    for sw in range(_POOL_MAXSWEEP):
        prev = dict(pb1)
        for name, val in nii.items():
            pn.calculateProbabilityOfEachGate(pb1, pb0, val[0], val[1], val[2],
                                              nii, parser._output_gate, {}, 0)
        d = max((abs(pb1.get(k, 0.5) - prev.get(k, 0.5)) for k in pb1), default=0.0)
        if d < _POOL_TOL:
            break
    if os.environ.get("TS_POOL_VERBOSE") == "1":
        print("[pool] I sweeps=%d delta=%.3e" % (sw + 1, d))


def prepare_circuit(path):
    """Parse a host once and export all intermediate structures needed for subsequent batch injection.

    Single-module (process_circuit) and multi-module (process_circuit_multi) flows share this function,
    avoiding divergent parsing/candidate-collection logic in the two pipelines.
    """
    parser = pn.NetlistParser(path)
    graph = quiet(parser.parse)

    gate_index = {g: i for i, g in enumerate(graph.index_hash_gate)}
    nxg = gate_graph(graph.edge_index)
    table = build_instance_table(parser._gateInstanceInfo)

    apply_pool_prob_backend(parser)

    pb1 = collections.OrderedDict(sorted(parser._pb1_edge.items(), key=lambda x: x[1]))
    pb0 = collections.OrderedDict(sorted(parser._pb0_edge.items(), key=lambda x: x[1]))
    for d in (pb1, pb0):
        for k in ("0", "1", "1x"):
            d.pop(k, None)

    inputs = set(parser._primInput)
    outputs = set(parser._primOutput)
    valid = set(w for w in output_gate_all(parser)
                if w not in inputs and w not in outputs)
    return dict(parser=parser, graph=graph, gate_index=gate_index, nxg=nxg,
                table=table, pb1=pb1, pb0=pb0, valid=valid,
                payload_pool=build_payload_pool(parser, table))


def output_gate_all(parser):
    """All nets driven by a gate."""
    return list(parser._output_gate.keys())


