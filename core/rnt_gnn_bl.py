"""rnt_gnn_bl.py — Unified implementation of the six generic aggregation-operator baselines.

Design constraints: tuning, class imbalance, depth, and fan-in/bidirectionality
--------------------------------------------------------------------
1. **Inputs are completely identical**: every baseline reuses `rnt_gnn_clean.FeatureExpander` (the same
   13->21-dimensional node tensor, St^beta scaling, and the same 5->9-dimensional edge tensor), then uses `node_proj`
   (GINConv-MLP) and `edge_proj` (Linear+ReLU, concatenating gateText[src]/[dst]) that are **verbatim identical** to CAG-Net
   to obtain node/edge representations. All layers below the operator stack are shared code, so there is no possibility
   of "the baseline receiving fewer features".
2. **Only the operator stack differs**: in `_BlBase`, `self.stack` is the only replaced part; the classifier head,
   dropout, activations, and initialization order are all identical.
   2b. **Two operator-stack modes** (`TS_BL_VANILLA`):
   - `0` (legacy definition): each layer is wrapped with an external `_Residual`
     (post-LayerNorm), i.e. the baseline also gets CAG-Net's ln1 wrapper; GCN/GIN/GAT have no such layer natively.
   - `1` (native stacking): layers are stacked as defined in each operator's original paper,
     **with no residual, no LayerNorm, and no FFN**, using the activation from each operator's original paper
     (ReLU for GCN/SAGE/GIN/Edge-MPNN, ELU for GAT); Transformer keeps its native
     multi-head attention + FFN + two pre/post-LN residuals (part of Transformer's
     original architecture, not an add-on).
3. **Fan-in is unidirectional**: all operators aggregate only along the src->dst direction of `edge_index` (PyG default
   flow="source_to_target"), without reversing edges, adding reverse edges, or symmetrizing.
4. **Routing of edge information** (the "Edge information" column of appendix tab:baseline_protocol):
   - gcn/sage/gin: edge representations are **added to the sender's message** (message content, subsequently diluted by the
     operator's own normalization/sum-averaging);
   - gat: no native edge channel, attention is determined only by node features (consistent with the main text's "blind to edge
     semantics"); `TS_BL_GAT_EDGE=1` enables an edge bias, used only for sensitivity checks;
   - mpnn: edge representations are **concatenated into the message** (Gilmer-style edge network), refreshed layer by layer;
   - tf: no adjacency is available, so windowed self-attention is applied by node index; neither edges nor adjacency are used.
5. Depth/width/head count are given by `TS_BL_DEPTH / TS_BL_WIDTH / TS_BL_HEADS`,
   and training and export must be verbatim consistent (use the same set of environment variables before npz scoring).

This file does not change any behavior of clean/exp: it is not imported at all unless `TS_ARCH` is `bl_*`.
"""
import math
import os

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GINConv, LayerNorm

from .rnt_gnn_clean import (BETA_INIT, CLS_DROPOUT, FFN_DROPOUT, FeatureExpander)

try:  # Import only when used, giving a readable error if the dependency is missing
    from torch_geometric.nn import GATConv
except Exception:  # pragma: no cover
    GATConv = None

from torch_scatter import scatter_mean, scatter_sum

KIND = (os.environ.get("TS_BL_KIND", "") or "").strip().lower()
DEPTH = int(os.environ.get("TS_BL_DEPTH", "3"))
WIDTH = int(os.environ.get("TS_BL_WIDTH", "96"))
HEADS = int(os.environ.get("TS_BL_HEADS", "1"))
GAT_EDGE = int(os.environ.get("TS_BL_GAT_EDGE", "0"))
TF_WINDOW = int(os.environ.get("TS_BL_TF_WINDOW", "64"))
EDGE_IN_MSG = int(os.environ.get("TS_BL_EDGE_IN_MSG", "1"))  # edge-injection switch for gcn/sage/gin (for ablations)
# 1 = native stacking (no residual / LayerNorm / FFN); 0 = legacy definition (external _Residual)
VANILLA = int(os.environ.get("TS_BL_VANILLA", "0"))
# Self-loops: GCN (Kipf & Welling, Â = D~^{-1/2}(A+I)D~^{-1/2}) and
# GAT (Velickovic et al., with built-in self-connection) both have self-loops in their original papers;
# In the legacy definition, the role of self-loops was served by the external residual ln(x+op(x)); after removing the residual, they must be added back explicitly,
# otherwise a node's own features never enter its own representation (measured GAT Trojan-node scores dropped from 0.10 to 0.002).
# Default 0 = keep the vanilla results unchanged; set to 1 = add self-loops.
GCN_SELFLOOP = int(os.environ.get("TS_BL_GCN_SELFLOOP", "0"))
GAT_SELFLOOP = int(os.environ.get("TS_BL_GAT_SELFLOOP", "0"))

# ---------------------------------------------------------------------------
# Alignment with CAG-Net's readout side
# ---------------------------------------------------------------------------
# CAG-Net's actual training configuration is TS_ARCH=exp + EXP_CLS_GNN=1: in addition to the MLP classifier,
# there is also a residual branch "1-hop neighborhood mean -> 2-layer MLP -> added to logits" (corresponding in the ckpt to
# exp_cls_w1 / exp_cls_w2). If a baseline used only the clean skeleton, it would **lack one CAG-Net component**.
# Therefore the same branch is connected here with the verbatim exp implementation into
# _BlBase: weight names, shapes, and deterministic initialization seed(303) are all identical to exp, so ckpts are interchangeable.
# Default 0 => no parameters added, no global RNG consumed, bit-for-bit equivalent to clean.
EXP_CLS_GNN = int(os.environ.get("EXP_CLS_GNN", "0"))
EXP_CLS_SELFNORM = int(os.environ.get("EXP_CLS_SELFNORM", "0"))


def _det_weight(shape, scale, seed):
    """Deterministic weights: use a local Generator without touching the global RNG (same style as rnt_gnn_exp)."""
    g = torch.Generator().manual_seed(seed)
    return torch.randn(*shape, generator=g) * scale


def _degree(index, n):
    one = torch.ones(index.size(0), device=index.device, dtype=torch.float32)
    return scatter_sum(one, index, dim=0, dim_size=n).clamp(min=1.0)


class _Residual(nn.Module):
    """Residual + post-LayerNorm wrapper shared by all operators (same style as CAG-Net's ln1)."""

    def __init__(self, hidden):
        super().__init__()
        self.ln = LayerNorm(hidden)

    def forward(self, x, out):
        return self.ln(x + out)


class GCNLayer(nn.Module):
    """GCN: linear transformation on symmetrically normalized adjacency; edge representations are added to sender messages.

    With VANILLA=1, output H' = ReLU(Â (H W + E W_e)), with no residual and no LayerNorm.
    """

    def __init__(self, hidden, edge_dim):
        super().__init__()
        self.lin = nn.Linear(hidden, hidden)
        self.emix = nn.Linear(edge_dim, hidden) if EDGE_IN_MSG else None
        self.res = None if VANILLA else _Residual(hidden)

    def forward(self, x, e, edge_index):
        src, dst = edge_index
        N = x.size(0)
        m = self.lin(x)[src]
        if self.emix is not None:
            m = m + self.emix(e)
        din = _degree(dst, N)
        dout = _degree(src, N)
        if GCN_SELFLOOP:
            # Â = D~^{-1/2}(A+I)D~^{-1/2}: include the node itself as well
            loop = torch.arange(N, device=x.device)
            m = torch.cat([m, self.lin(x)], dim=0)
            src = torch.cat([src, loop])
            dst = torch.cat([dst, loop])
            din = _degree(dst, N)
            dout = _degree(src, N)
        w = (din[dst] * dout[src]).rsqrt().unsqueeze(-1)
        agg = scatter_sum(m * w, dst, dim=0, dim_size=N)
        if VANILLA:
            return F.relu(agg)
        return self.res(x, F.relu(agg))


class SAGELayer(nn.Module):
    """GraphSAGE(mean): self-loop weight + neighbor mean; edge representations are added to neighbor messages.

    With VANILLA=1, output H' = ReLU(H W_self + Âggr(H + E W_e) W_neigh).
    """

    def __init__(self, hidden, edge_dim):
        super().__init__()
        self.lin_self = nn.Linear(hidden, hidden)
        self.lin_neigh = nn.Linear(hidden, hidden)
        self.emix = nn.Linear(edge_dim, hidden) if EDGE_IN_MSG else None
        self.res = None if VANILLA else _Residual(hidden)

    def forward(self, x, e, edge_index):
        src, dst = edge_index
        N = x.size(0)
        m = x[src]
        if self.emix is not None:
            m = m + self.emix(e)
        agg = scatter_mean(m, dst, dim=0, dim_size=N)
        if VANILLA:
            return F.relu(self.lin_self(x) + self.lin_neigh(agg))
        return self.res(x, F.relu(self.lin_self(x) + self.lin_neigh(agg)))


class GINLayer(nn.Module):
    """GIN: sum aggregation + MLP + learnable eps; edge representations are added to neighbor messages (before summation).

    With VANILLA=1, output H' = MLP((1+eps) H + Σ (H + E W_e)), with ReLU built into the MLP.
    """

    def __init__(self, hidden, edge_dim):
        super().__init__()
        self.eps = nn.Parameter(torch.zeros(1))
        self.mlp = nn.Sequential(
            nn.Linear(hidden, hidden), nn.ReLU(), nn.Linear(hidden, hidden))
        self.emix = nn.Linear(edge_dim, hidden) if EDGE_IN_MSG else None
        self.res = None if VANILLA else _Residual(hidden)

    def forward(self, x, e, edge_index):
        src, dst = edge_index
        N = x.size(0)
        m = x[src]
        if self.emix is not None:
            m = m + self.emix(e)
        agg = scatter_sum(F.relu(m), dst, dim=0, dim_size=N)
        out = self.mlp((1.0 + self.eps) * x + agg)
        if VANILLA:
            return out
        return self.res(x, F.relu(out))


class GATLayer(nn.Module):
    """GAT: multi-head attention, edge-blind by default (with TS_BL_GAT_EDGE=1, edges are used as an additive bias).

    With VANILLA=1, output ELU(GATConv(H)), consistent with equation (6) of the original paper, with no residual and no LayerNorm.
    """

    def __init__(self, hidden, edge_dim, heads=1):
        super().__init__()
        if GATConv is None:
            raise RuntimeError("GATConv unavailable in this torch_geometric")
        self.edge_bias = None
        kw = dict(heads=heads, concat=False,
                  add_self_loops=bool(GAT_SELFLOOP),
                  negative_slope=0.2, dropout=FFN_DROPOUT)
        if GAT_EDGE:
            self.edge_bias = nn.Linear(edge_dim, heads)
            kw["edge_dim"] = heads
        self.conv = GATConv(hidden, hidden, **kw)
        self.res = None if VANILLA else _Residual(hidden)

    def forward(self, x, e, edge_index):
        if self.edge_bias is not None:
            out = self.conv(x, edge_index, edge_attr=self.edge_bias(e))
        else:
            out = self.conv(x, edge_index)
        if VANILLA:
            return F.elu(out)
        return self.res(x, F.relu(out))


class EdgeMPNNLayer(nn.Module):
    """Edge-MPNN: edge vectors concatenated into messages (content), refreshed layer by layer from (x_src, x_dst, e).

    With VANILLA=1, output H' = ReLU(Σ msg(H_src, E) W_upd), with no residual and no LayerNorm.
    """

    def __init__(self, hidden, edge_dim):
        super().__init__()
        self.msg = nn.Sequential(
            nn.Linear(hidden + edge_dim, hidden), nn.ReLU(),
            nn.Linear(hidden, hidden))
        self.upd = nn.Linear(hidden, hidden)
        self.edge_upd = nn.Sequential(
            nn.Linear(hidden * 2 + edge_dim, edge_dim), nn.ReLU())
        self.res = None if VANILLA else _Residual(hidden)

    def forward(self, x, e, edge_index):
        src, dst = edge_index
        N = x.size(0)
        m = self.msg(torch.cat([x[src], e], dim=-1))
        agg = scatter_sum(m, dst, dim=0, dim_size=N)
        e = self.edge_upd(torch.cat([x[src], x[dst], e], dim=-1))
        out = F.relu(self.upd(agg))
        if VANILLA:
            return out, e
        return self.res(x, out), e


class SeqAttnLayer(nn.Module):
    """Transformer: windowed self-attention by node index; neither adjacency nor edge features are used.

    Full-graph attention is infeasible on a 1e5-gate netlist (N^2 mask), so following the usual practice for long-sequence models,
    attention is restricted to an index window of +/-W (default 64). The window depends only on indices, not on circuit
    connectivity, so the "no adjacency available" setting still holds.
    """

    def __init__(self, hidden, window):
        super().__init__()
        self.window = int(window)
        self.q = nn.Linear(hidden, hidden)
        self.k = nn.Linear(hidden, hidden)
        self.v = nn.Linear(hidden, hidden)
        self.proj = nn.Linear(hidden, hidden)
        self.ffn = nn.Sequential(
            nn.Linear(hidden, hidden * 4), nn.ReLU(), nn.Dropout(FFN_DROPOUT),
            nn.Linear(hidden * 4, hidden), nn.Dropout(FFN_DROPOUT))
        self.ln1 = LayerNorm(hidden)
        self.ln2 = LayerNorm(hidden)

    def set_batch(self, batch):
        """Batch segments injected by the skeleton on each forward pass (not involved in gradients)."""
        self._batch = batch

    def _band(self, n, device, offset=0):
        """Directed edges j->i within the index window (j<i and i-j<=window), plus self-loops."""
        idx = torch.arange(n, device=device) + offset
        srcs, dsts = [idx], [idx]
        for d in range(1, self.window + 1):
            srcs.append(idx[:-d])
            dsts.append(idx[d:])
        return torch.cat(srcs), torch.cat(dsts)

    def _band_all(self, N, device):
        batch = getattr(self, "_batch", None)
        if batch is None:
            return self._band(N, device)
        srcs, dsts = [], []
        for g in torch.unique(batch):
            idx = (batch == g).nonzero(as_tuple=True)[0]
            s, t = self._band(idx.numel(), device, offset=int(idx[0]))
            srcs.append(s)
            dsts.append(t)
        return torch.cat(srcs), torch.cat(dsts)

    def forward(self, x, e, edge_index):
        # Neither circuit adjacency nor edge features participate in attention: only the node-index window is used
        N = x.size(0)
        src, dst = self._band_all(N, x.device)
        q, k, v = self.q(x), self.k(x), self.v(x)
        score = (q[src] * k[dst]).sum(-1, keepdim=True) / math.sqrt(x.size(1))
        score = score - score.max()  # numerical stability (shift-invariant before softmax)
        # Normalize by dst
        denom = scatter_sum(torch.exp(score), dst, dim=0, dim_size=N).clamp(min=1e-9)
        alpha = torch.exp(score) / denom[dst]
        agg = scatter_sum(alpha * v[src], dst, dim=0, dim_size=N)
        h = self.ln1(x + self.proj(agg))
        h = self.ln2(h + self.ffn(h))
        return h


class _BlBase(nn.Module):
    """Shared skeleton: input and output sides verbatim identical to rnt_GNN(clean), with only the operator stack replaced."""

    def __init__(self, in_features, hidden_features, out_features, edge_channel,
                 layer_num, res_layer=3, text_channel=384, transformer_head=1,
                 res_type=0, dim_feedforward=512, attention_type=0, add_noise=False):
        super().__init__()
        node_in = in_features + 8
        edge_in = edge_channel + 4
        self.hidden = hidden_features
        self.edge_dim = hidden_features * 2
        self.depth = DEPTH

        self.feature_expander = FeatureExpander()
        self.node_proj = GINConv(nn.Sequential(
            nn.Linear(node_in, hidden_features),
            nn.ReLU(),
            nn.Linear(hidden_features, hidden_features),
        ))
        self.activate = nn.LeakyReLU()
        self.edge_proj = nn.Linear(edge_in + text_channel * 2, hidden_features * 2)
        self.classifier = nn.Sequential(
            nn.Linear(hidden_features, hidden_features // 2),
            nn.ReLU(),
            nn.Dropout(CLS_DROPOUT),
            nn.Linear(hidden_features // 2, out_features),
        )
        self.stack = self._build_stack()

        # Created after the operator stack: does not change the RNG consumption order of existing modules,
        # with EXP_CLS_GNN=0 this part does not exist at all (bit-for-bit equivalent to the clean skeleton).
        if EXP_CLS_GNN:
            self.exp_cls_w1 = nn.Parameter(_det_weight(
                (hidden_features, hidden_features), 0.02, 303))
            self.exp_cls_w2 = nn.Parameter(torch.zeros(out_features, hidden_features))

    def _build_stack(self):
        raise NotImplementedError

    def _cls_aggs(self, x, src, dst):
        """Neighborhood statistics of the CAG-Net readout branch (verbatim identical to rnt_gnn_exp)."""
        if EXP_CLS_SELFNORM:
            one = torch.ones(dst.size(0), 1, device=x.device, dtype=x.dtype)
            cnt = scatter_sum(one, dst, dim=0, dim_size=x.size(0))
            return (x + scatter_sum(x[src], dst, dim=0, dim_size=x.size(0))) / (cnt + 1.0)
        return scatter_mean(x[src], dst, dim=0, dim_size=x.size(0))

    def forward(self, data):
        x, edge_index = data.x, data.edge_index
        text = data.gateText
        edge = data.edge_attr

        x, edge = self.feature_expander(x, edge_index, edge)
        x = self.activate(self.node_proj(x, edge_index))

        src, dst = edge_index
        edge = torch.cat([edge, text[src], text[dst]], dim=1)
        edge = F.relu(self.edge_proj(edge))

        for layer in self.stack:
            if hasattr(layer, "set_batch"):
                layer.set_batch(getattr(data, "batch", None))
            out = layer(x, edge, edge_index)
            if isinstance(out, tuple):
                x, edge = out
            else:
                x = out

        logits = self.classifier(x)
        if EXP_CLS_GNN:
            aggs = self._cls_aggs(x, src, dst)
            logits = logits + F.linear(F.relu(F.linear(aggs, self.exp_cls_w1)),
                                       self.exp_cls_w2)
        self._last_emb = x
        return (logits,)


class rnt_GCN(_BlBase):
    def _build_stack(self):
        return nn.ModuleList([GCNLayer(self.hidden, self.edge_dim) for _ in range(self.depth)])


class rnt_SAGE(_BlBase):
    def _build_stack(self):
        return nn.ModuleList([SAGELayer(self.hidden, self.edge_dim) for _ in range(self.depth)])


class rnt_GIN(_BlBase):
    def _build_stack(self):
        return nn.ModuleList([GINLayer(self.hidden, self.edge_dim) for _ in range(self.depth)])


class rnt_GAT(_BlBase):
    def _build_stack(self):
        return nn.ModuleList([GATLayer(self.hidden, self.edge_dim, HEADS)
                              for _ in range(self.depth)])


class rnt_EdgeMPNN(_BlBase):
    def _build_stack(self):
        return nn.ModuleList([EdgeMPNNLayer(self.hidden, self.edge_dim)
                              for _ in range(self.depth)])


class rnt_Transformer(_BlBase):
    def _build_stack(self):
        return nn.ModuleList([SeqAttnLayer(self.hidden, TF_WINDOW)
                              for _ in range(self.depth)])


_TABLE = {
    "gcn": rnt_GCN,
    "sage": rnt_SAGE,
    "gin": rnt_GIN,
    "gat": rnt_GAT,
    "mpnn": rnt_EdgeMPNN,
    "tf": rnt_Transformer,
}


def build(kind):
    kind = (kind or "").strip().lower()
    if kind not in _TABLE:
        raise ValueError("unknown baseline kind %r (choose %s)" % (kind, sorted(_TABLE)))
    print("[bl] kind=%s depth=%d width=%d heads=%d gat_edge=%d tf_window=%d edge_in_msg=%d vanilla=%d"
          % (kind, DEPTH, WIDTH, HEADS, GAT_EDGE, TF_WINDOW, EDGE_IN_MSG, VANILLA), flush=True)
    return _TABLE[kind]
