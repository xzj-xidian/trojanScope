# -*- coding: utf-8 -*-
"""subgraph.py — build suspicious subgraphs from stage-1 classification results and serialize them into netlist context text.

Two construction modes (SubgraphBuilder.mode):

  nbhd (default)  multi-source BFS neighborhood expansion seeded by **all RNT nodes with pred==1**:
                  * St participates only in "ordering during budget allocation", no longer as a hard threshold during expansion,
                    so expansion does not break halfway due to a low-St intermediate node and lose deeper nodes;
                  * directed edges are traversable in both directions (predecessors + successors), ensuring both Trojan trigger logic
                    and controlled loads can be included;
                  * subgraphs are grouped by connected component (one suspicious cluster per section), with nodes within a cluster output in topological order;
                  * each line gives the Fanout within the subgraph, letting the LLM read the topology directly instead of seeing a pile of isolated gate statements;
                  * the budget (max_context) is distributed fairly "by the number of seeds per cluster", avoiding one large cluster consuming the whole quota.

  legacy         the old implementation (converging subgraph + per-hop hard St filtering), only for reproducing historical results.

Flow (nbhd):
  1. Seeds = all pred==1 nodes (no confidence truncation; fallback truncation only if max_context is exceeded);
  2. multi-source BFS, hop=1..max_hops, neighbors = predecessors ∪ successors;
  3. compute internal in-degree (convergence) and St/probability/distance-weighted scores;
  4. when max_context is exceeded, trim by cluster quota + score (seeds are never trimmed);
  5. group by connected component -> topological sort within cluster -> serialization (Pred / Confidence / SP_0 / SP_1 / St / Fanout).

Differences from the reference implementation (intentional):
  * anonymization is numbered "by output order", not dependent on set iteration order (ensures temperature-0 reproducibility);
  * name replacement uses word-boundary regexes to avoid signal_1 being wrongly replaced as signal_10;
  * added candidate/context caps with explicit truncated flags;
  * scan control signal filtering changed to "exact signal-name match", no longer using "se"/"en" substrings that wrongly kill instance names.
"""
import re
from collections import Counter, defaultdict

import networkx as nx
import numpy as np

from . import config as C


def find_converging_subgraph(edges_src, edges_dst, candidate_nodes, max_distance=3):
    """Find a "converging" structure: >=2 candidates reach the same successor within max_distance."""
    if candidate_nodes is None or len(candidate_nodes) < 2:
        return []
    G = nx.DiGraph()
    G.add_edges_from(zip(edges_src, edges_dst))
    node_to_sources = defaultdict(set)
    cand = set(int(x) for x in candidate_nodes)
    for s in cand:
        if s not in G:
            continue
        for t in nx.single_source_shortest_path_length(G, s, cutoff=max_distance):
            node_to_sources[t].add(s)
    targets = [t for t, srcs in node_to_sources.items() if len(srcs) >= 2]
    if not targets:
        return []
    out = set()
    for t in targets:
        out.add(t)
        for s in node_to_sources[t]:
            out.add(s)
            if s == t:
                continue
            try:
                for path in nx.all_simple_paths(G, source=s, target=t, cutoff=max_distance):
                    out.update(path)
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                continue
    return sorted(out)


# Strict matching of scan / test control signals: only recognize signals that are exactly a control name,
# leaving normal names such as sender/encoder untouched
_SCAN_SIG_EXACT = {
    "se", "sen", "scan_en", "scan_enable", "scan_mode", "test", "test_mode",
    "test_se", "test_en", "tm", "dfx_en", "shift_en", "capture_en",
}
_SCAN_SIG_RE = re.compile(r"^(se|sen|scan|test|tm|dfx)[_\-]?(en|enable|mode|se|sel)?(\_\d+)?$",
                          re.IGNORECASE)


class SubgraphBuilder(object):
    """Build a suspicious subgraph and context text for a circuit."""

    # Scoring weights (nbhd mode, only used for ordering during budget trimming)
    W_ST = 0.50       # stealthiness: the stealthier, the more worth inspecting
    W_PROB = 0.30     # GNN positive-class probability: the closer to the seeds, the more likely the same Trojan
    W_CONV = 0.15     # convergence: driven by >=2 already included nodes
    W_DIST = 0.05     # distance penalty: the farther, the less important

    def __init__(self, st_threshold=C.DEF_ST_THRESHOLD, max_distance=C.DEF_MAX_DISTANCE,
                 pred_depth=C.DEF_PRED_DEPTH, succ_depth=C.DEF_SUCC_DEPTH,
                 max_candidates=C.DEF_MAX_CANDIDATES, max_context=C.DEF_MAX_CONTEXT,
                 mode=C.DEF_SUBGRAPH_MODE, max_hops=C.DEF_MAX_HOPS,
                 scan_filter=C.DEF_SCAN_FILTER,
                 ctx_per_seed=C.DEF_CTX_PER_SEED, ctx_min=C.DEF_CTX_MIN):
        self.st_threshold = st_threshold
        self.max_distance = max_distance
        self.pred_depth = pred_depth
        self.succ_depth = succ_depth
        self.max_candidates = max_candidates
        self.max_context = max_context
        self.mode = mode
        self.max_hops = max_hops
        self.scan_filter = scan_filter
        self.ctx_per_seed = ctx_per_seed
        self.ctx_min = ctx_min

    # ------------------------------------------------------------------
    def build(self, idx_hash, prob1, pred, edge_index, nf, st_arr=None, p0_arr=None,
              lang="zh"):
        """Return the context dict."""
        if self.mode == "legacy":
            return self._build_legacy(idx_hash, prob1, pred, edge_index, nf,
                                      st_arr=st_arr, p0_arr=p0_arr, lang=lang)
        return self._build_nbhd(idx_hash, prob1, pred, edge_index, nf,
                                st_arr=st_arr, p0_arr=p0_arr, lang=lang)

    # ==================================================================
    # nbhd: full neighborhood subgraph seeded by all RNT nodes
    # ==================================================================
    def _build_nbhd(self, idx_hash, prob1, pred, edge_index, nf,
                    st_arr=None, p0_arr=None, lang="zh"):
        n_nodes = len(idx_hash)
        pred = np.asarray(pred).astype(int)
        prob1 = np.asarray(prob1, dtype=np.float64)
        src = np.asarray(edge_index[0]).astype(np.int64)
        dst = np.asarray(edge_index[1]).astype(np.int64)

        seeds = [int(v) for v in np.where(pred == 1)[0]]
        if not seeds:
            return dict(text="", name_to_id={}, cand_ids=[], ctx_ids=[],
                        n_cand=0, n_ctx=0, truncated_cand=False, truncated_ctx=False,
                        lines=[], n_clusters=0, max_hop_used=0)

        # Keep all seeds; fallback truncation only when the context cap is exceeded (never triggered for normal circuits)
        truncated_cand = False
        if len(seeds) > self.max_context:
            keep = np.argsort(-prob1[seeds])[:self.max_context]
            seeds = sorted(seeds[i] for i in keep)
            truncated_cand = True
        seed_set = set(seeds)

        # --- adjacency lists ---
        out_adj = defaultdict(list)
        in_adj = defaultdict(list)
        for a, b in zip(src.tolist(), dst.tolist()):
            out_adj[a].append(b)
            in_adj[b].append(a)
        for k in out_adj:
            out_adj[k].sort()
        for k in in_adj:
            in_adj[k].sort()

        # --- multi-source BFS (no St threshold; constrained only by hops and a safety cap) ---
        dist = {v: 0 for v in seeds}
        included = set(seeds)
        frontier = list(seeds)
        cap = max(self.max_context * 4, len(seeds) * 6, 2000)
        max_hop_used = 0
        for hop in range(1, self.max_hops + 1):
            nxt = []
            for u in frontier:
                for v in out_adj.get(u, ()):
                    if v not in dist:
                        dist[v] = hop
                        nxt.append(v)
                for v in in_adj.get(u, ()):
                    if v not in dist:
                        dist[v] = hop
                        nxt.append(v)
            if not nxt:
                break
            nxt = sorted(set(nxt))
            included |= set(nxt)
            max_hop_used = hop
            if self.scan_filter != "off":
                # scan/test control gates act as a "boundary": include them in the context but do not expand beyond them,
                # avoiding the scan chain pulling in the whole netlist while preserving their local topology.
                frontier = [v for v in nxt if not self._is_scan_signal(idx_hash[v])]
            else:
                frontier = nxt
            if not frontier or len(included) >= cap:
                break

        # --- internal edges and convergence degree ---
        edges = [(int(a), int(b)) for a, b in zip(src.tolist(), dst.tolist())
                 if a in included and b in included]
        indeg_internal = Counter(b for _, b in edges)

        # --- connected components (suspicious clusters) ---
        G = nx.Graph()
        G.add_nodes_from(sorted(included))
        G.add_edges_from(edges)
        comps = [sorted(c) for c in nx.connected_components(G)]
        cluster_of = {}
        for ci, comp in enumerate(comps):
            for v in comp:
                cluster_of[v] = ci
        seeds_per = Counter(cluster_of[s] for s in seeds if s in cluster_of)

        # --- budget trimming (seeds are never trimmed; context distributed fairly by cluster quota) ---
        ctx_nodes = [v for v in included if v not in seed_set]
        # Context budget: scales linearly with the number of seeds (5 RNTs should not bring in 150 benign gates),
        # while staying under the hard max_context cap.
        budget = min(self.max_context - len(seed_set),
                     max(self.ctx_min, self.ctx_per_seed * len(seed_set)))
        budget = max(0, budget)
        truncated_ctx = False
        if len(ctx_nodes) > budget:
            truncated_ctx = True
            total_seeds = sum(seeds_per.values()) or 1
            quota = {}
            for ci in set(cluster_of.values()):
                quota[ci] = max(1, int(round(budget * seeds_per.get(ci, 0) / total_seeds)))

            def score(v):
                st = float(st_arr[v]) if st_arr is not None else 0.5
                conv = min(indeg_internal.get(v, 0), 3) / 3.0
                d = dist.get(v, self.max_hops)
                return (self.W_ST * st + self.W_PROB * float(prob1[v]) + self.W_CONV * conv
                        - self.W_DIST * (d - 1) / max(1, self.max_hops))

            ordered_ctx = sorted(ctx_nodes, key=lambda v: (-score(v), v))
            picked, used = [], Counter()
            for v in ordered_ctx:
                ci = cluster_of.get(v, -1)
                if used[ci] >= quota.get(ci, 1):
                    continue
                picked.append(v)
                used[ci] += 1
                if len(picked) >= budget:
                    break
            if len(picked) < budget:
                chosen = set(picked)
                picked += [v for v in ordered_ctx if v not in chosen][:budget - len(picked)]
            ctx_nodes = sorted(picked)

        kept = seed_set | set(ctx_nodes)

        # --- cluster ordering + topological order within cluster ---
        def order_cluster(members):
            ms = set(members)
            dg = nx.DiGraph()
            dg.add_nodes_from(sorted(ms))
            dg.add_edges_from([(a, b) for a, b in edges if a in ms and b in ms])
            if nx.is_directed_acyclic_graph(dg):
                return list(nx.topological_sort(dg))
            return sorted(ms, key=lambda v: (dist.get(v, 0),
                                             -(float(st_arr[v]) if st_arr is not None else 0.5), v))

        order = sorted(range(len(comps)),
                       key=lambda ci: (-seeds_per.get(ci, 0), -len(comps[ci]), comps[ci][0]))
        ordered_nodes, clusters = [], []
        for ci in order:
            members = [v for v in comps[ci] if v in kept]
            if not members:
                continue
            seq = order_cluster(members)
            start = len(ordered_nodes)
            ordered_nodes.extend(seq)
            clusters.append(dict(start=start, end=len(ordered_nodes),
                                 n_seed=sum(1 for v in seq if v in seed_set),
                                 n_ctx=sum(1 for v in seq if v not in seed_set)))

        succ_map = defaultdict(list)
        for a, b in edges:
            if a in kept and b in kept:
                succ_map[a].append(b)

        return self._serialize(idx_hash, prob1, nf, ordered_nodes, seed_set, succ_map,
                               clusters, truncated_cand, truncated_ctx,
                               st_arr, p0_arr, lang=lang)

    # ==================================================================
    # Serialization
    # ==================================================================
    def _serialize(self, idx_hash, prob1, nf, ordered_nodes, seed_set, succ_map,
                   clusters, truncated_cand, truncated_ctx, st_arr=None, p0_arr=None,
                   lang="zh"):
        rows = {}
        used_gate = []

        for v in ordered_nodes:
            name = idx_hash[v]
            kind = nf.kind(name)
            stmt = nf.stmt(name)
            is_cand = v in seed_set
            conf = float(prob1[v]) if is_cand else 1.0 - float(prob1[v])
            if kind in ("input", "output") or stmt is None:
                rows[v] = dict(node=v, name=name, kind=kind or "wire", pred=int(is_cand),
                               conf=conf, stmt=None, p0=0.5, st=0.5)
                continue
            p0 = float(p0_arr[v]) if p0_arr is not None else 0.5
            rows[v] = dict(node=v, name=name, kind=kind, pred=int(is_cand), conf=conf,
                           stmt=stmt, p0=p0,
                           st=(float(st_arr[v]) if st_arr is not None else 0.5))
            used_gate.append(name)

        # --- deterministic anonymization (numbered by output order; the natural order of Gate_i is the data-flow order) ---
        gate_map = {g: "Gate_%d" % i for i, g in enumerate(used_gate)}
        used_sig = set()
        for v, r in rows.items():
            if r["stmt"] is not None:
                used_sig.update(nf.ins(r["name"]))
                used_sig.update(nf.outs(r["name"]))
        sig_map = {s: "signal_%d" % i for i, s in enumerate(sorted(used_sig))}

        gate_pat = None
        if gate_map:
            gate_pat = re.compile(r"(?<![A-Za-z0-9_])(" +
                                  "|".join(re.escape(g) for g in sorted(gate_map, key=len, reverse=True)) +
                                  r")(?![A-Za-z0-9_])")
        sig_pat = None
        if sig_map:
            sig_pat = re.compile(r"(?<![A-Za-z0-9_])(" +
                                 "|".join(re.escape(s) for s in sorted(sig_map, key=len, reverse=True)) +
                                 r")(?![A-Za-z0-9_])")

        name_to_node = {r["name"]: v for v, r in rows.items() if r["stmt"] is not None}

        def anon(text):
            if text is None:
                return ""
            if gate_pat is not None:
                text = gate_pat.sub(lambda m: gate_map[m.group(1)], text)
            if sig_pat is not None:
                text = sig_pat.sub(lambda m: sig_map[m.group(1)], text)
            return text

        lines = []
        name_to_id = {}
        cluster_starts = {c["start"]: c for c in clusters}

        for pos, v in enumerate(ordered_nodes):
            if pos in cluster_starts:
                c = cluster_starts[pos]
                if len(clusters) > 1:
                    if lang == "en":
                        lines.append("# Cluster %d: %d RNT + %d benign gate(s)"
                                     % (clusters.index(c) + 1, c["n_seed"], c["n_ctx"]))
                    else:
                        lines.append("# Cluster %d: %d RNT + %d benign gate(s)"
                                     % (clusters.index(c) + 1, c["n_seed"], c["n_ctx"]))

            r = rows[v]
            if r["stmt"] is None:
                label = r["kind"] if r["kind"] in ("input", "output") else "net"
                lines.append("Normal signal, %s %s (no verdict needed)"
                             % (label, anon(r["name"])))
                continue
            body = anon(r["stmt"]).strip()
            if body.endswith(";"):
                body = body[:-1].rstrip()
            anon_gate = gate_map[r["name"]]
            name_to_id[anon_gate] = int(v)
            label = "RNT" if r["pred"] == 1 else "Benign"
            succ = [gate_map[rows[s]["name"]] for s in sorted(set(succ_map.get(v, ())))
                    if s in rows and rows[s]["stmt"] is not None and s != v]
            tail = ""
            if succ:
                tail = ", Fanout: " + ", ".join(sorted(succ, key=lambda g: int(g.split("_")[1])))
            lines.append("%s // Pred: %s, Confidence: %.2f%%, "
                         "SP_0: %.6f, SP_1: %.6f, St: %.6f%s;"
                         % (body, label, r["conf"] * 100.0,
                            r["p0"], 1.0 - r["p0"], r["st"], tail))

        if truncated_cand or truncated_ctx:
            notes = []
            if lang == "en":
                if truncated_cand:
                    notes.append("the number of RNT seeds exceeds the limit and was truncated "
                                 "by confidence, so only part of the seeds is shown")
                if truncated_ctx:
                    notes.append("the number of context gates exceeds the limit and was "
                                 "trimmed, so not all neighbours are shown")
                lines.append("# NOTE: " + "; ".join(notes) + ".")
            else:
                if truncated_cand:
                    notes.append("the number of RNT seeds exceeds the limit and was truncated "
                                 "by confidence, so only part of the seeds is shown")
                if truncated_ctx:
                    notes.append("the number of context gates exceeds the limit and was "
                                 "trimmed, so not all neighbours are shown")
                lines.append("# NOTE: " + "; ".join(notes) + ".")

        return dict(text="\n".join(lines), name_to_id=name_to_id,
                    cand_ids=sorted(int(x) for x in seed_set),
                    ctx_ids=[int(x) for x in ordered_nodes],
                    n_cand=len(seed_set), n_ctx=len(ordered_nodes),
                    truncated_cand=truncated_cand, truncated_ctx=truncated_ctx,
                    lines=[rows[v] for v in ordered_nodes],
                    n_clusters=len(clusters))

    # ==================================================================
    # legacy: old implementation, preserved verbatim for reproduction
    # ==================================================================
    def _build_legacy(self, idx_hash, prob1, pred, edge_index, nf, st_arr=None, p0_arr=None,
                      lang="zh"):
        n_nodes = len(idx_hash)
        src = edge_index[0]
        dst = edge_index[1]

        cand = np.where(np.asarray(pred) == 1)[0]
        truncated_cand = False
        if len(cand) > self.max_candidates:
            order = np.argsort(-np.asarray(prob1)[cand])
            cand = np.sort(cand[order[:self.max_candidates]])
            truncated_cand = True
        cand_list = [int(x) for x in cand]

        if len(cand_list) == 0:
            return dict(text="", name_to_id={}, cand_ids=[], ctx_ids=[],
                        n_cand=0, n_ctx=0, truncated_cand=False, truncated_ctx=False,
                        lines=[], n_clusters=0)

        base = list(cand_list)
        if len(base) > 1:
            conv = find_converging_subgraph(src, dst, base, max_distance=self.max_distance)
            base = sorted(set(base) | set(conv))

        pdepth, sdepth = self.pred_depth, self.succ_depth
        n_c = len(base)
        if 20 <= n_c < 40:
            pdepth = sdepth = 2
        elif 40 <= n_c < 80:
            pdepth = sdepth = 1
        elif n_c >= 80:
            pdepth = sdepth = 0

        def st_of(v):
            if st_arr is not None:
                return float(st_arr[v])
            return 0.5

        preds = set()
        frontier = set(base)
        for _ in range(pdepth):
            if not frontier:
                break
            fi = np.fromiter(frontier, dtype=np.int64, count=len(frontier))
            mask = np.isin(dst, fi)
            found = set(int(x) for x in np.unique(src[mask]))
            found -= set(base) | preds
            found = set(v for v in found if st_of(v) >= self.st_threshold)
            if not found:
                break
            preds |= found
            frontier = found

        succs = set()
        frontier = set(base)
        for _ in range(sdepth):
            if not frontier:
                break
            fi = np.fromiter(frontier, dtype=np.int64, count=len(frontier))
            mask = np.isin(src, fi)
            found = set(int(x) for x in np.unique(dst[mask]))
            found -= set(base) | succs
            found = set(v for v in found if st_of(v) >= self.st_threshold)
            if not found:
                break
            succs |= found
            frontier = found

        final = sorted(set(base) | preds | succs)
        filtered = []
        for v in final:
            name = idx_hash[v]
            # legacy keeps historical behavior (substring matching) to ensure old results are reproducible byte-for-byte
            if not ("test" in name or "se" in name or "en" in name):
                filtered.append(v)

        if truncated_cand:
            kept = set(int(x) for x in cand)
            filtered = [v for v in filtered
                        if v in kept or int(np.asarray(pred)[v]) != 1]

        truncated_ctx = False
        if len(filtered) > self.max_context:
            keep_c = [v for v in filtered if v in set(cand_list)]
            keep_o = [v for v in filtered if v not in set(cand_list)]
            keep_o.sort(key=lambda v: -(float(st_arr[v]) if st_arr is not None else 0.5))
            filtered = (keep_c + keep_o)[:self.max_context]
            filtered.sort()
            truncated_ctx = True

        cand_set = set(int(x) for x in cand)
        related = [v for v in filtered if v not in cand_set]

        ordered = list(cand_list) + related
        clusters = [dict(start=0, end=len(ordered), n_seed=len(cand_list),
                         n_ctx=len(related))] if ordered else []
        return self._serialize(idx_hash, prob1, nf, ordered, cand_set,
                               defaultdict(list), clusters,
                               truncated_cand, truncated_ctx, st_arr, p0_arr, lang=lang)

    @staticmethod
    def _is_scan_signal(name):
        """Strictly determine whether an instance/signal name is a scan/test control signal."""
        base = str(name).strip().lower()
        if base in _SCAN_SIG_EXACT:
            return True
        return bool(_SCAN_SIG_RE.match(base))


def strip_metadata(ctx_text):
    """no_meta: remove Confidence/SP_0/SP_1/St, keep Pred and Fanout (topology is not metadata)."""
    out = []
    for line in ctx_text.split("\n"):
        if line.startswith("Normal signal") or line.startswith("#"):
            out.append(line)
        elif "//" in line:
            body, comment = line.split("//", 1)
            body = body.rstrip().rstrip(";")
            parts = []
            m = re.search(r"Pred:\s*([^,;]+)", comment)
            if m:
                parts.append("Pred: %s" % m.group(1).strip())
            f = re.search(r"Fanout:\s*([^;]+)", comment)
            if f:
                parts.append("Fanout: %s" % f.group(1).strip())
            out.append("%s // %s;" % (body, ", ".join(parts)) if parts else body + ";")
        else:
            out.append(line)
    return "\n".join(out)
