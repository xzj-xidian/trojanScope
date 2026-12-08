"""
rnt_gnn_exp.py - Derivative of the final architecture (for single-variable tuning)

Derived from rnt_gnn_clean.py; **bit-for-bit equivalent to clean when all switches are off by default**.
Only classes touched by EXP_* switches are redefined; all other components are reused directly from clean to avoid code drift.

Iron rules of design (lessons from the total failure of v4 / the success of v5)
------------------------------------------------
1. The triple softmax, beta, block count, and decision rules are **never changed**;
2. Every new branch starts from "identity / output identically zero", letting the gradient decide whether to use it;
3. New parameters always use nn.Parameter(torch.zeros(...)) or a **local Generator**,
   **never call nn.Linear/GINConv-style constructors**, otherwise the global RNG is consumed and subsequent layers'
   initialization shifts as a whole (v5 EDGEBIAS once had diff=1.41 because of this);
4. Parallel branches use "deterministic nonzero w1 + zero-initialized w2": the starting output is identically zero but w2 has
   gradients and can genuinely learn (if both w1 and w2 were zero, it could never learn);
5. When loading legacy checkpoints, new parameters are automatically zero-filled, still allowing strict=True.

Switches (environment variables, default 0 = clean)
--------------------------------
EXP_FEAT       node neighborhood statistics (14 dimensions), zero-initialized projection added to node_proj output
EXP_VGATE      V gating v <- v*(1+tanh(Wx)), with W zero-initialized
EXP_QKRES      zero-initialized linear residuals added to Q/K
EXP_FFN_WIDE   parallel FFN widening branch (new channels zero-initialized)
EXP_GNN_HEAD   learnable neighborhood-mean aggregation residual added before the classifier head (GNN-ification)
EXP_CLS_GNN    learnable neighborhood aggregation branch added to logits (GNN-ification of the MLP classifier)
EXP_CLS_GATE   per-node gating of the EXP_CLS_GNN branch: g=sigmoid(Wx+b) in (0,1) multiplied onto the residual,
               W generated deterministically with a local Generator (seed 305), b zero-initialized; starting residual is
               identically zero, bit-for-bit equivalent to disabling the gate (improvement direction 1:
               suppress neighborhood false positives by node context)
EXP_CLS_SELFNORM  the neighborhood mean of the EXP_CLS_GNN branch changed to a "self-inclusive" normalization:
               aggs = (x + sum_{j in N(i)} x_j) / (deg(i)+1) (GraphSAGE-style self-inclusive mean);
               no new parameters; all other paths are bit-for-bit equivalent when not compared with plain mean
               (improvement direction 2: remove the bias of the neighborhood mean toward low-degree nodes / high-fanout networks)
"""
import math
import os

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GINConv, LayerNorm
from torch_geometric.utils import softmax
from torch_scatter import scatter_mean, scatter_sum

from .rnt_gnn_clean import (
    BETA_INIT, BETA_MIN, BETA_MAX, FFN_DROPOUT, CLS_DROPOUT,
    FeatureExpander, EdgeFeatureUpdater, EdgeGuidedAttention,
    migrate_legacy_state_dict,
)

EXP_FEAT = int(os.environ.get("EXP_FEAT", "0"))
EXP_VGATE = int(os.environ.get("EXP_VGATE", "0"))
EXP_QKRES = int(os.environ.get("EXP_QKRES", "0"))
EXP_FFN_WIDE = int(os.environ.get("EXP_FFN_WIDE", "0"))
EXP_GNN_HEAD = int(os.environ.get("EXP_GNN_HEAD", "0"))
EXP_CLS_GNN = int(os.environ.get("EXP_CLS_GNN", "0"))
EXP_NPLIN   = int(os.environ.get("EXP_NPLIN", "0"))   # remove neighborhood aggregation from node_proj (equal-capacity per-node MLP)
EXP_CLS_STRUCT = int(os.environ.get("EXP_CLS_STRUCT", "0"))
EXP_CLS_GATE = int(os.environ.get("EXP_CLS_GATE", "0"))          # effective only when EXP_CLS_GNN=1
EXP_CLS_SELFNORM = int(os.environ.get("EXP_CLS_SELFNORM", "0"))  # effective only when EXP_CLS_GNN=1
EXP_CLS_MOE = int(os.environ.get("EXP_CLS_MOE", "0"))  # multi-expert readout head: main branch as fallback + 1-hop / edge-aware / 2-hop expert residuals, softmax-gated
EXP_MOE_ENT = float(os.environ.get("EXP_MOE_ENT", "0") or "0")  # gating entropy regularization weight (default 0)
# Multi-classifier voting readout (default 0 = off, bit-for-bit equivalent).
# Shares one backbone, with K structurally distinct classifiers placed in parallel at the end, each outputting binary logits;
# During training, the sum of equal-weight CE across heads; at inference, each head calls decide() independently and then votes.
#   H0 = original classifier(x) (fallback, same architecture as the current main arm)
#   H1 = wide MLP: x -> H -> 2H -> 2
#   H2 = dual stream: [x, a1] -> H -> 2       (node + 1-hop neighborhood)
#   H3 = difference: (a1 - x) -> H -> 2      (local contrast)
#   H4 = 2-hop: a2 -> H -> 2
EXP_CLS_MULTI = int(os.environ.get("EXP_CLS_MULTI", "0"))

EXP_FEAT_DIM = 14

# ==== Feature-dimension reduction probe (disabled by default; bit-for-bit equivalent to unpatched) ========================
# Column layout: see clean.FeatureExpander:
#   0:5 gate type / 5:7 raw in,out degree / 7:10 structural measures / 10:11 SP0,SP1 / 12 Qf (build-time)
# Scale before the expander: columns 5/6 are processed by log(x+1); setting them to 0 gives log(1)=0,
# equivalent to deleting those dimensions from the input entirely, with model architecture and ckpt keys unchanged.
# !! Training and _dumpv2.py export must inherit the same set of environment variables, otherwise input distributions differ.
FEAT_MASK = [int(v) for v in os.environ.get("TS_FEAT_MASK", "")
             .replace(";", ",").split(",") if v.strip()]
FEAT_SCALE = float(os.environ.get("TS_FEAT_SCALE", "0.0") or "0.0")

# [ABL005] Table IV controlled switches (default 0 = bit-exact baseline)
ABL_NO_TEXT = int(os.environ.get("TS_ABL_NO_TEXT", "0"))
ABL_NO_EDGE = int(os.environ.get("TS_ABL_NO_EDGE", "0"))
if ABL_NO_TEXT or ABL_NO_EDGE:
    print("[abl] no_text=%d no_edge=%d (train/dump must match)" % (ABL_NO_TEXT, ABL_NO_EDGE), flush=True)
if FEAT_MASK:
    print("[feat] mask=%s scale=%.3f (training/export must match)" % (FEAT_MASK, FEAT_SCALE), flush=True)
# =========================================================================


def _det_weight(shape, scale, seed):
    """Deterministic weights: use a local Generator without touching the global RNG."""
    g = torch.Generator().manual_seed(seed)
    return torch.randn(*shape, generator=g) * scale


def extra_node_features(x_dynamic, edge_index):
    """1-hop neighborhood statistics (permutation invariant, O(E)), 14 dimensions in total.

    Only local statistics are used, not multi-hop reachability-mass signatures such as RWSE
    (the previous round showed multi-hop structural fingerprints worsen training-host overfitting, Tri-F1 -12.5).
    Column layout of x_dynamic: see clean.FeatureExpander: 0:5 gate type, 5:7 log degree,
    7:10 structural, 10 SP0, 11 SP1, 12 Qf.
    """
    src, dst = edge_index
    N = x_dynamic.size(0)
    E = src.size(0)
    ones = torch.ones(E, device=x_dynamic.device, dtype=x_dynamic.dtype)
    deg_in = torch.zeros(N, device=x_dynamic.device, dtype=x_dynamic.dtype).scatter_add_(0, dst, ones)
    deg_out = torch.zeros(N, device=x_dynamic.device, dtype=x_dynamic.dtype).scatter_add_(0, src, ones)
    qf = x_dynamic[:, 12:13]
    return torch.cat([
        torch.log1p(deg_in).view(-1, 1),
        torch.log1p(deg_out).view(-1, 1),
        scatter_mean(qf[src], dst, dim=0, dim_size=N),
        scatter_mean(qf[dst], src, dim=0, dim_size=N),
        scatter_mean(x_dynamic[src, 0:5], dst, dim=0, dim_size=N),
        scatter_mean(x_dynamic[dst, 0:5], src, dim=0, dim_size=N),
    ], dim=-1)


class NodeAttention(nn.Module):
    """clean.NodeAttention + EXP_VGATE / EXP_QKRES."""

    def __init__(self, hidden, edge_dim):
        super().__init__()
        self.q_proj = nn.Linear(hidden, hidden)
        self.k_proj = nn.Linear(hidden, hidden)
        self.v_proj = nn.Linear(hidden, hidden)
        self.edge_updater = EdgeFeatureUpdater(hidden, edge_dim)
        self.score = EdgeGuidedAttention(temperature=hidden)
        if EXP_VGATE:
            self.exp_vgate_w = nn.Parameter(torch.zeros(hidden, hidden))
        if EXP_QKRES:
            self.exp_qres = nn.Parameter(torch.zeros(hidden, hidden))
            self.exp_kres = nn.Parameter(torch.zeros(hidden, hidden))

    def forward(self, node_embedding, edge_embedding, edge_index):
        N = node_embedding.size(0)
        q = self.q_proj(node_embedding).view(N, 1, -1).transpose(0, 1)
        k = self.k_proj(node_embedding).view(N, 1, -1).transpose(0, 1)
        v = self.v_proj(node_embedding).view(N, 1, -1).transpose(0, 1)

        if EXP_QKRES:
            q = q + F.linear(node_embedding, self.exp_qres).view(N, 1, -1).transpose(0, 1)
            k = k + F.linear(node_embedding, self.exp_kres).view(N, 1, -1).transpose(0, 1)
        if EXP_VGATE:
            gate = torch.tanh(F.linear(node_embedding, self.exp_vgate_w))
            v = v * (1.0 + gate.view(N, 1, -1).transpose(0, 1))

        edge_embedding = self.edge_updater(node_embedding, edge_index, edge_embedding)
        edge_embedding = edge_embedding.view(1, edge_embedding.size(0), -1)
        attn_out, _ = self.score(q, k, v, edge_embedding, edge_index)
        return attn_out, edge_embedding


class FeedForward(nn.Module):
    """clean.FeedForward + EXP_FFN_WIDE parallel zero-output branch."""

    def __init__(self, dim, ffn_dim, dropout, seed=101):
        super().__init__()
        self.lin1 = nn.Linear(dim, ffn_dim)
        self.lin2 = nn.Linear(ffn_dim, dim)
        self.drop1 = nn.Dropout(dropout)
        self.drop2 = nn.Dropout(dropout)
        if EXP_FFN_WIDE:
            self.exp_w1 = nn.Parameter(_det_weight((ffn_dim, dim), 0.02, seed))
            self.exp_w2 = nn.Parameter(torch.zeros(dim, ffn_dim))

    def forward(self, x):
        out = self.drop2(self.lin2(self.drop1(F.relu(self.lin1(x)))))
        if EXP_FFN_WIDE:
            out = out + F.linear(F.relu(F.linear(x, self.exp_w1)), self.exp_w2)
        return out


class LocalAttentionBlock(nn.Module):
    def __init__(self, hidden, edge_dim, ffn_dim, seed=101):
        super().__init__()
        self.attn = NodeAttention(hidden, edge_dim)
        self.ln1 = LayerNorm(hidden)
        self.ln2 = LayerNorm(hidden)
        self.ffn = FeedForward(hidden, ffn_dim, FFN_DROPOUT, seed=seed)

    def forward(self, x, edge_embedding, edge_index):
        attn_out, edge_embedding = self.attn(x, edge_embedding, edge_index)
        h = self.ln1(x + attn_out)
        out = self.ln2(h + self.ffn(h))
        return out, edge_embedding


class rnt_GNN(nn.Module):
    """Constructor signature is exactly the same as clean; with TS_ARCH=exp, training/export scripts use this class automatically."""

    def __init__(self, in_features, hidden_features, out_features, edge_channel,
                 layer_num, res_layer=3, text_channel=384, transformer_head=1,
                 res_type=0, dim_feedforward=512, attention_type=0, add_noise=False):
        super().__init__()
        if transformer_head != 1:
            raise ValueError("exp arch fixes n_head=1; 2-head was shown harmful")

        self.n_blocks = layer_num  # layer_num = real block count
        node_in = in_features + 8
        edge_in = edge_channel + 4

        self.feature_expander = FeatureExpander()
        if EXP_NPLIN:
            # Remove neighborhood aggregation: keep the equal-capacity per-node MLP, removing only the neighbor sum (single-variable control)
            self.node_proj = nn.Sequential(
                nn.Linear(node_in, hidden_features),
                nn.ReLU(),
                nn.Linear(hidden_features, hidden_features),
            )
        else:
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
        self.blocks = nn.ModuleList([
            LocalAttentionBlock(hidden_features, hidden_features * 2,
                                dim_feedforward, seed=101 + i)
            for i in range(self.n_blocks)
        ])

        # All of the following are created after the original layers, and no randomly initialized modules are constructed
        if EXP_FEAT:
            self.exp_feat_w = nn.Parameter(torch.zeros(hidden_features, EXP_FEAT_DIM))
        if EXP_GNN_HEAD:
            self.exp_head_w1 = nn.Parameter(_det_weight(
                (hidden_features, hidden_features), 0.02, 202))
            self.exp_head_w2 = nn.Parameter(torch.zeros(hidden_features, hidden_features))
        if EXP_CLS_GNN:
            self.exp_cls_w1 = nn.Parameter(_det_weight(
                (hidden_features, hidden_features), 0.02, 303))
            self.exp_cls_w2 = nn.Parameter(torch.zeros(out_features, hidden_features))
            if EXP_CLS_GATE:
                # Per-node scalar gating: deterministic w + zero b (starting at sigmoid(0)=0.5);
                # At the start w2=0 => residual identically 0, so the gate's initial value does not affect bit-for-bit equivalence with clean.
                self.exp_cls_gw = nn.Parameter(_det_weight(
                    (1, hidden_features), 0.02, 305))
                self.exp_cls_gb = nn.Parameter(torch.zeros(1))
        if EXP_CLS_STRUCT:
            # Internalize the §40 criterion "all-AND cluster containing a constant gate -> discard" **into the score branch**:
            # Propagate the "constant-gate fraction" to each node with K-hop scatter_mean, serving as a connected-component-level
            # structural context (a purely structural signal, not labels). A parallel zero-initialized branch whose output is identically 0 by default,
            # with deterministic nonzero w1 to ensure gradient flow; with EXP_CLS_STRUCT=0 it is bit-for-bit equivalent to SOTA.
            self.exp_struct_w1 = nn.Parameter(_det_weight((hidden_features, 2), 0.02, 404))
            self.exp_struct_w2 = nn.Parameter(torch.zeros(out_features, hidden_features))
            self.exp_struct_K = 4

        if EXP_CLS_MOE:
            # Three expert residual branches: E1 1-hop / E2 edge-aware / E3 2-hop.
            # The last layer of every expert is zero-initialized => starting residual identically 0 => bit-for-bit equivalent to unpatched.
            self.exp_moe_w1 = nn.Parameter(_det_weight((hidden_features, hidden_features), 0.02, 601))
            self.exp_moe_o1 = nn.Parameter(torch.zeros(out_features, hidden_features))
            self.exp_moe_ew = nn.Parameter(_det_weight((hidden_features, hidden_features), 0.02, 602))
            self.exp_moe_w2 = nn.Parameter(_det_weight((hidden_features, hidden_features), 0.02, 603))
            self.exp_moe_o2 = nn.Parameter(torch.zeros(out_features, hidden_features))
            self.exp_moe_w3 = nn.Parameter(_det_weight((hidden_features, hidden_features), 0.02, 604))
            self.exp_moe_o3 = nn.Parameter(torch.zeros(out_features, hidden_features))
            # The gate looks only at the node representation x (a structural signal, never containing dataset names / circuit families / labels).
            self.exp_moe_gw = nn.Parameter(_det_weight((3, hidden_features), 0.02, 605))
            self.exp_moe_gb = nn.Parameter(torch.zeros(3))

        if EXP_CLS_MULTI:
            # Multi-head readout: classifiers are placed in parallel only at the end; backbone and main branch are completely untouched.
            # All weights use deterministic initialization (no global RNG consumption); with EXP_CLS_MULTI=0 it is bit-for-bit equivalent.
            H = hidden_features
            self.mh1_a = nn.Parameter(_det_weight((H, H), 0.02, 701))
            self.mh1_b = nn.Parameter(_det_weight((2 * H, H), 0.02, 702))
            self.mh1_c = nn.Parameter(torch.zeros(out_features, 2 * H))
            self.mh2_a = nn.Parameter(_det_weight((H, 2 * H), 0.02, 703))
            self.mh2_c = nn.Parameter(torch.zeros(out_features, H))
            self.mh3_a = nn.Parameter(_det_weight((H, H), 0.02, 704))
            self.mh3_c = nn.Parameter(torch.zeros(out_features, H))
            self.mh4_a = nn.Parameter(_det_weight((H, H), 0.02, 705))
            self.mh4_c = nn.Parameter(torch.zeros(out_features, H))

    def forward(self, data):
        raw = data.x  # 13-dimensional raw features: columns 10/11 = SP0/SP1 (for constant gates, SP0*SP1≈0)
        x, edge_index = data.x, data.edge_index
        text, edge = data.gateText, data.edge_attr
        if ABL_NO_TEXT:
            text = torch.zeros_like(text)
        if FEAT_MASK:
            x = x.clone()
            for _j in FEAT_MASK:
                x[:, _j] = x[:, _j] * FEAT_SCALE

        x, edge = self.feature_expander(x, edge_index, edge)
        if ABL_NO_EDGE:
            edge = torch.zeros_like(edge)
        if EXP_FEAT:
            extra = extra_node_features(x, edge_index)
        x = self.activate(self.node_proj(x) if EXP_NPLIN else self.node_proj(x, edge_index))
        if EXP_FEAT:
            x = x + F.linear(extra, self.exp_feat_w)

        src, dst = edge_index
        edge = torch.cat([edge, text[src], text[dst]], dim=1)
        edge = F.relu(self.edge_proj(edge))

        for block in self.blocks:
            x, edge = block(x, edge.squeeze(), edge_index)

        if EXP_GNN_HEAD or EXP_CLS_GNN:
            if EXP_CLS_GNN and EXP_CLS_SELFNORM:
                # Self-inclusive neighborhood mean: the residual path is no longer completely replaced by neighbor representations,
                # (deg+1) normalization gives a more stable scale for high-degree (high-fanout) networks.
                _ones = torch.ones(dst.size(0), 1, device=x.device, dtype=x.dtype)
                _cnt = scatter_sum(_ones, dst, dim=0, dim_size=x.size(0))  # (N,1)
                aggs = (x + scatter_sum(x[src], dst, dim=0, dim_size=x.size(0))) / (_cnt + 1.0)
            else:
                aggs = scatter_mean(x[src], dst, dim=0, dim_size=x.size(0))
        if EXP_GNN_HEAD:
            x = x + F.linear(F.relu(F.linear(aggs, self.exp_head_w1)), self.exp_head_w2)

        logits = self.classifier(x)
        if EXP_CLS_GNN:
            _nb = F.linear(F.relu(F.linear(aggs, self.exp_cls_w1)), self.exp_cls_w2)
            if EXP_CLS_GATE:
                _g = torch.sigmoid(F.linear(x, self.exp_cls_gw, self.exp_cls_gb))  # (N,1)
                logits = logits + _g * _nb
            else:
                logits = logits + _nb
        if EXP_CLS_STRUCT:
            N = raw.size(0)
            sp = raw[:, 10:12]
            const = (sp[:, 0] * sp[:, 1] < 1e-4).float().view(-1, 1)  # 1 if a constant gate (SP0*SP1≈0)
            h = const
            for _ in range(self.exp_struct_K):  # K-hop propagation -> approximate constant-gate fraction within the connected component
                h = scatter_mean(h[src], dst, dim=0, dim_size=N)
            struct_feat = torch.cat([const, h], dim=-1)  # (N,2): own constant + K-hop constant fraction
            logits = logits + F.linear(F.relu(F.linear(struct_feat, self.exp_struct_w1)), self.exp_struct_w2)
        if EXP_CLS_MOE:
            N = x.size(0)
            # E1: 1-hop neighborhood mean
            a1 = scatter_mean(x[src], dst, dim=0, dim_size=N)
            # E2: edge-aware, weighting neighbor messages with the edge representation output by blocks (via view(1,E,2H))
            _e = edge.squeeze(0) if edge.dim() == 3 else edge
            eg = torch.sigmoid(F.linear(_e[:, :self.exp_moe_ew.shape[0]], self.exp_moe_ew))  # (E, H)
            num = scatter_sum(x[src] * eg, dst, dim=0, dim_size=N)
            den = scatter_sum(eg, dst, dim=0, dim_size=N).clamp(min=1e-6)
            a2 = num / den
            # E3: 2-hop
            a3 = scatter_mean(a1[src], dst, dim=0, dim_size=N)
            r1 = F.linear(F.relu(F.linear(a1, self.exp_moe_w1)), self.exp_moe_o1)
            r2 = F.linear(F.relu(F.linear(a2, self.exp_moe_w2)), self.exp_moe_o2)
            r3 = F.linear(F.relu(F.linear(a3, self.exp_moe_w3)), self.exp_moe_o3)
            g = torch.softmax(F.linear(x, self.exp_moe_gw, self.exp_moe_gb), dim=-1)  # (N,3)
            logits = logits + g[:, 0:1] * r1 + g[:, 1:2] * r2 + g[:, 2:3] * r3
            if EXP_MOE_ENT > 0 and self.training:
                self._moe_ent = -(g * g.clamp(min=1e-9).log()).sum(dim=-1).mean()
            else:
                self._moe_ent = None

        # For P0 auxiliary supervision: save the final node latent representation (does not change the return value or add parameters).
        # start_train() reads it in the same forward pass to compute the contrastive loss; the inference side ignores it entirely.
        self._last_emb = x
        if EXP_CLS_MULTI:
            N = x.size(0)
            _ones = torch.ones(dst.size(0), 1, device=x.device, dtype=x.dtype)
            _cnt = scatter_sum(_ones, dst, dim=0, dim_size=N).clamp(min=1.0)
            a1 = scatter_sum(x[src], dst, dim=0, dim_size=N) / _cnt
            a2 = scatter_sum(a1[src], dst, dim=0, dim_size=N) / _cnt
            h1 = F.linear(F.relu(F.linear(x, self.mh1_a)), self.mh1_b)
            lg1 = F.linear(F.relu(h1), self.mh1_c)
            h2 = F.linear(torch.cat([x, a1], dim=-1), self.mh2_a)
            lg2 = F.linear(F.relu(h2), self.mh2_c)
            h3 = F.linear(a1 - x, self.mh3_a)
            lg3 = F.linear(F.relu(h3), self.mh3_c)
            h4 = F.linear(a2, self.mh4_a)
            lg4 = F.linear(F.relu(h4), self.mh4_c)
            return (logits, lg1, lg2, lg3, lg4)
        return (logits,)

    def load_state_dict(self, state_dict, strict=True, **kwargs):
        state_dict = dict(state_dict)
        if any(k.startswith("transformer_module.") for k in state_dict):
            state_dict, dropped = migrate_legacy_state_dict(state_dict, len(self.blocks))
            print("[exp] migrated legacy state_dict: kept=%d dropped=%d" %
                  (len(state_dict), dropped), flush=True)
        filled = 0
        for k, v in self.state_dict().items():
            if "exp_" in k and k not in state_dict:
                # Use the model's own designed initial values rather than filling everything with zeros: w1 must remain deterministically nonzero,
                # otherwise relu(w1·x)=0 would leave the zero-initialized w2 with no gradient forever.
                state_dict[k] = v.detach().clone()
                filled += 1
        if filled:
            print("[exp] init-filled %d new params for legacy ckpt" % filled, flush=True)
        return super().load_state_dict(state_dict, strict=strict, **kwargs)
