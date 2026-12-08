"""
rnt_gnn_clean.py - Final architecture (cleaned version)

The single architecture definition extracted from the model section of train/train_sota_v2.py after deduplication and
comment removal. **Bit-for-bit equivalent to the old script's default configuration** (verified node-by-node on 1428 test graphs).

Architecture (bottom-up)::

    FeatureExpander            St stealth score + predecessor/successor statistics + edge semantic features
    GINConv + edge_proj        initial node/edge projections (gateText enters via edge concatenation)
    LocalAttentionBlock x 7    edge-guided local attention + FFN, dual residuals + dual LayerNorms
    classifier                 2-layer MLP node classification head

**This is not a Transformer**: there is no sequence, positional encoding, or cross-attention.
Q/K/V all come from the nodes themselves; data.gateText is only concatenated during the initial edge projection
and never participates in attention. The historical names ``node_text_Attention`` /
``localTransformerEncoder`` were misleading and have been renamed in this version.

Removed legacy leftovers (no contribution to the forward pass)::

    localTransformerEncoder            no-op wrapper with res_layer=1, looping only once internally
    encoder.ffn2                       51.2% dead parameters never used in the forward pass
    encoder.edge_layer_norm             dead parameters never used in the forward pass
    Node side of EdgeEnhancedMPNLayer   message-passing result discarded (message_fc/update_fc)
    crossMultiHeadAttention.type=0      always type=1, never reached
    concat_Linear                       never used when n_head=1
    All V2/V3/V4/V5 experiment switches  all verified ineffectual or harmful in single-variable tests
    DIFF_K neighborhood diffusion head  default 0, and propagation was shown to be net harmful
    HET / STD_MODE / V2_FEAT branches    fixed to STD_MODE="log", no extra 5 dimensions

Layer-count semantics::

    layer_num now equals the real number of LocalAttentionBlocks: `n_blocks = layer_num`.
    In the old code, `layer_num=7` ran only 7 blocks; all active configurations/scripts have been synced to 7,
    so historical 7-block ckpts load strictly and bit-for-bit equivalently under the new definition.
    "8 layers" in historical logs should always be interpreted as 7 blocks under the old definition and is no longer
    used as a current configuration example.

Historical checkpoint compatibility::

    rnt_GNN.load_state_dict detects old keys ``transformer_module.*`` and automatically migrates them to
    ``blocks.*``, discarding dead parameters and the inactive 8th block, then still loads with strict=True.
"""
import math
import os
import re

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GINConv, LayerNorm
from torch_geometric.utils import softmax
from torch_scatter import scatter_max, scatter_min, scatter_mean

# Attention fusion form switch.
# Default "product" == the original implementation of eq. (10): both branches are softmax-normalized separately, multiplied element-wise, then passed through a final softmax.
# Other values are only for controlled ablations (same parameter count, same hyperparameters, same data protocol) and do not enter the default path:
#   node = node term only (discard edge term); edge = edge term only (discard node term)
#   add  = add the two probabilities;  raw  = multiply unnormalized scores + a single final softmax
_FUSION = os.environ.get("TS_FUSION", "product").strip().lower()
if _FUSION not in ("product", "node", "edge", "add", "raw", "logadd"):
    raise ValueError(
        "TS_FUSION must be product|node|edge|add|raw|logadd, got %r" % _FUSION)
if _FUSION != "product":
    print("[fusion] active variant = %s" % _FUSION, flush=True)

# Architecture improvement switches. Default 0 = bit-for-bit equivalent to the existing implementation.
# EXP_EDGE_SCALE: denominator of the edge-term logit changed from sqrt(d) to sqrt(2d).
#   Rationale: the node term is a d-dimensional dot product (variance ~ d), while the edge term is a 2d-dimensional dot product of cat(q,k) with E (variance ~ 2d),
#   dividing both by sqrt(d) makes the edge term's theoretical std larger by sqrt(2); measured block0 e/n=1.58≈sqrt(2).
# EXP_EDGE_RES:   edge flow changed to edge <- LayerNorm(edge + upd(x, edge)).
#   Rationale: the original implementation replaced everything with relu(Linear(...)), with no residual and no normalization; measured edge logit std
#   grew across layers from 28 to 3.4e4 (600x), saturating the edge softmax and yielding inter-layer cosine of only 0.25-0.54.
EXP_EDGE_SCALE = int(os.environ.get("EXP_EDGE_SCALE", "0"))
EXP_NOELU   = int(os.environ.get("EXP_NOELU", "0"))   # remove leaky_relu from edge-term attention
EXP_ESLOPE  = float(os.environ.get("EXP_ESLOPE", "0") or 0)  # negative slope of edge-term leaky_relu (0 = original default 0.01; 1 = equivalent to removal)
EXP_ESTAT   = int(os.environ.get("EXP_ESTAT", "0"))   # static edge features (no further updates after the entry projection)
EXP_EDGE_RES = int(os.environ.get("EXP_EDGE_RES", "0"))
EXP_FUSE_TAU = float(os.environ.get("EXP_FUSE_TAU", "1.0"))
# ---- COMBO switches (all 0 by default = bit-for-bit equivalent current SOTA forward pass) ----
# EXP_NODE_SCALE: node-term logit denominator sqrt(d) -> sqrt(2d), symmetric with edge-term A1.
# EXP_PRE_LN:     LocalAttentionBlock changed from post-LN to pre-LN.
# EXP_QK_LN:      add a LayerNorm before each q/k projection in NodeAttention.
EXP_NODE_SCALE = int(os.environ.get("EXP_NODE_SCALE", "0"))
EXP_PRE_LN = int(os.environ.get("EXP_PRE_LN", "0"))
EXP_QK_LN = int(os.environ.get("EXP_QK_LN", "0"))
if EXP_NODE_SCALE or EXP_PRE_LN or EXP_QK_LN:
    print("[combo] node_scale=%d pre_ln=%d qk_ln=%d"
          % (EXP_NODE_SCALE, EXP_PRE_LN, EXP_QK_LN), flush=True)

# Frozen values used by current SOTA training/export (these are hyperparameters, not architecture switches)
BETA_INIT = float(os.environ.get("V2_BETA_INIT", "2.0"))
BETA_MIN = float(os.environ.get("V2_BETA_MIN", "1.0"))
BETA_MAX = float(os.environ.get("V2_BETA_MAX", "4.0"))
# Stealth scalar encoding scheme (ablation switch; default st is bit-for-bit equivalent to historical checkpoints):
#   st        -> exp(-beta * P_v * Pbar_v)        Definition 1
#   hb        -> H_B = 2 * P_v * Pbar_v            original Boolean entropy (no sign flip, no rescaling)
#   pv        -> P_v                               original static probability
#   hb_aff    -> 1 - H_B                           affine, same polarity (larger value = rarer = stealthier), range [0.5, 1]
#   hb_aff_sc -> e^-0.5 + (1-e^-0.5)*(1 - H_B)     affine, same polarity and same scale, range [e^-0.5, 1]
#   hb_flip   -> H_B with original polarity, but the 5-dimensional edge semantics flipped according to H_B's polarity (Rare corresponds to small St)
# Note that hb/pv have "smaller value = stealthier", opposite polarity to st; hb_aff / hb_aff_sc are "same-polarity" controls,
# used to separate the two factors "polarity/scale mismatch" and "exp saturation nonlinearity":
#   st vs hb_aff_sc  -> the only difference is exp saturation vs affine (polarity and scale both aligned)
#   hb vs hb_aff     -> differ only by a polarity flip
#   hb_aff vs hb_aff_sc -> differ only by scale rescaling
# Purpose of hb_flip: make the "H_B polarity" arm internally consistent (edge semantics agree with the Rare/Normal convention),
#   so as to compare the effect of "each model's optimal configuration under the two polarities", rather than using a semantically inverted arm as a control.
# The expressions of the historical three arms st/hb/pv remain verbatim unchanged, ensuring already-run experiments are reproducible.
STEALTH_MODE = (os.environ.get("TS_STEALTH_MODE", "st") or "st").strip().lower()
if STEALTH_MODE not in ("st", "hb", "pv", "hb_aff", "hb_aff_sc", "hb_flip"):
    raise ValueError("TS_STEALTH_MODE must be one of "
                     "st|hb|pv|hb_aff|hb_aff_sc|hb_flip, got %r" % STEALTH_MODE)
_ST_LO = 0.6065306597126334   # exp(-0.5), lower bound of st at P_v*Pbar_v=0.25
FFN_DROPOUT = float(os.environ.get("TS_FFN_DROPOUT", "0.1") or "0.1")
CLS_DROPOUT = float(os.environ.get("TS_CLS_DROPOUT", "0.1") or "0.1")


class FeatureExpander(nn.Module):
    """§3.1/3.2: construct St from SP0/SP1, aggregate, and generate dynamic node/edge features.

    Output node features = reorganized original 13 dimensions + St + 4 predecessor statistics + 4 successor statistics = 21 dimensions
    (denoted +8 relative to in_features). Output edge features = original edge features minus the last column + 5-dimensional semantic
    interactions (denoted +4 relative to edge_channel).
    """

    def __init__(self, beta_init=BETA_INIT):
        super().__init__()
        self.beta = nn.Parameter(torch.tensor(float(beta_init)))

    def forward(self, x, edge_index, edge_attr):
        N = x.size(0)
        src, dst = edge_index
        beta = self.beta.clamp(BETA_MIN, BETA_MAX)

        x_type = x[:, 0:5]
        x_degree = torch.log(x[:, 5:7] + 1.0)
        x_struct = x[:, 7:10]
        SP0 = x[:, 10].view(-1, 1)
        SP1 = x[:, 11].view(-1, 1)

        SF = SP0 * SP1 + 1e-9   # at beta=2.0, St = exp(-2*SP0*SP1), i.e. the St definition
        if STEALTH_MODE == "hb":
            St = (2.0 * (SP0 * SP1)).view(-1, 1)      # H_B, original definition
        elif STEALTH_MODE == "pv":
            St = SP0.view(-1, 1)                      # P_v, original definition
        elif STEALTH_MODE == "hb_aff":
            St = (1.0 - 2.0 * (SP0 * SP1)).view(-1, 1)   # 1-H_B: affine with same polarity
        elif STEALTH_MODE == "hb_aff_sc":
            St = (_ST_LO + (1.0 - _ST_LO) *
                  (1.0 - 2.0 * (SP0 * SP1))).view(-1, 1)  # same polarity and same scale
        elif STEALTH_MODE == "hb_flip":
            St = (2.0 * (SP0 * SP1)).view(-1, 1)      # H_B with original polarity (node features unchanged)
        else:
            St = torch.exp(-beta * SF).view(-1, 1)    # St
        st_src, st_dst = St[src], St[dst]
        # The 5 columns of edge semantics are named according to the "Rare/Normal" convention, assuming a larger rare-ness score means rarer.
        # hb_flip keeps H_B's original polarity (rare <-> small St), so rare-ness is inverted only in **edge semantics**,
        # making that arm internally consistent; node features and predecessor/successor statistics still use the original H_B (same scale).
        if STEALTH_MODE == "hb_flip":
            sem_src, sem_dst = 1.0 - st_src, 1.0 - st_dst
        else:
            sem_src, sem_dst = st_src, st_dst

        pre_max, _ = scatter_max(st_src, dst, dim=0, dim_size=N)
        pre_min, _ = scatter_min(st_src, dst, dim=0, dim_size=N)
        suc_max, _ = scatter_max(st_dst, src, dim=0, dim_size=N)
        suc_min, _ = scatter_min(st_dst, src, dim=0, dim_size=N)
        pre_max[pre_max < -1e9] = 0.0
        pre_min[pre_min > 1e9] = 0.0
        suc_max[suc_max < -1e9] = 0.0
        suc_min[suc_min > 1e9] = 0.0

        pre_mean = scatter_mean(st_src, dst, dim=0, dim_size=N)
        suc_mean = scatter_mean(st_dst, src, dim=0, dim_size=N)
        eps = 1e-8
        pre_sq_mean = scatter_mean(st_src ** 2, dst, dim=0, dim_size=N)
        pre_std = torch.sqrt(F.relu(pre_sq_mean - pre_mean ** 2) + eps)
        suc_sq_mean = scatter_mean(st_dst ** 2, src, dim=0, dim_size=N)
        suc_std = torch.sqrt(F.relu(suc_sq_mean - suc_mean ** 2) + eps)
        pre_std_log = torch.log(pre_std + 1e-6)
        suc_std_log = torch.log(suc_std + 1e-6)

        x_dynamic = torch.cat([
            x_type, x_degree, x_struct, SP0, SP1, St,
            pre_max, pre_min, pre_mean, pre_std_log,
            suc_max, suc_min, suc_mean, suc_std_log,
        ], dim=-1)

        edge_soft_semantic = torch.cat([
            sem_src * sem_dst,                    # Rare -> Rare
            (1 - sem_src) * sem_dst,              # Normal -> Rare
            (1 - sem_src) * (1 - sem_dst),        # Normal -> Normal
            sem_src * (1 - sem_dst),              # Rare -> Normal
            sem_dst - sem_src,                    # stealthiness gradient
        ], dim=-1)
        edge_attr = torch.cat([edge_attr[:, :-1], edge_soft_semantic], dim=-1)
        return x_dynamic, edge_attr


class EdgeFeatureUpdater(nn.Module):
    """Refresh edge features from (source node, target node, current edge features).

    The old EdgeEnhancedMPNLayer also performed one full-graph message-passing step, but its node-side output was discarded as ``_, ...``
    discarded; this version keeps only the edge-update branch that actually participates in the subsequent softmax.
    """

    def __init__(self, node_dim, edge_dim):
        super().__init__()
        self.edge_update_fc = nn.Linear(node_dim * 2 + edge_dim, edge_dim)
        if EXP_EDGE_RES:
            # LN introduces no extra parameters beyond its affine terms; affine=True keeps a learnable scale
            self.edge_ln = LayerNorm(edge_dim)

    def forward(self, x, edge_index, edge_attr):
        if EXP_ESTAT:
            return edge_attr  # Static edge features: keep the entry projection, no further refresh from nodes
        src, dst = edge_index
        edge_input = torch.cat([x[src], x[dst], edge_attr], dim=1)
        upd = F.relu(self.edge_update_fc(edge_input))
        if EXP_EDGE_RES:
            return self.edge_ln(edge_attr + upd)
        return upd


class EdgeGuidedAttention(nn.Module):
    """Edge-guided local attention: three softmaxes normalized by target node.

    (1) Node term: softmax(Q_src·K_dst / sqrt(d), index=dst)
    (2) Edge term: softmax(leaky_relu([Q_src;K_dst]·E / sqrt(d)), index=dst)
    (3) Fusion term: softmax((1) x (2), index=dst)
    Then V is aggregated over the sparse adjacency. This formula is **left completely unchanged**.
    """

    def __init__(self, temperature):
        super().__init__()
        self.temperature = temperature

    def forward(self, Q, K, V, edge_embedding, edge_index):
        src_nodes, dst_nodes = edge_index
        q_src = Q[:, src_nodes, :]
        k_dst = K[:, dst_nodes, :]

        scores = torch.einsum("hie,hie->hi", q_src, k_dst).unsqueeze(-1)
        if EXP_NODE_SCALE:
            scores = scores / math.sqrt(self.temperature * 2.0)
        else:
            scores = scores / math.sqrt(self.temperature)
        scores = scores.transpose(0, 1)
        raw_node_scores = scores
        scores = softmax(scores, index=dst_nodes)
        scores = scores.transpose(0, 1)

        src_dst = torch.cat((q_src, k_dst), dim=2)
        edge_scores = torch.einsum("hie,hie->hi", src_dst, edge_embedding).unsqueeze(-1)
        if EXP_EDGE_SCALE:
            edge_scores = edge_scores / math.sqrt(self.temperature * 2.0)
        else:
            edge_scores = edge_scores / math.sqrt(self.temperature)
        if EXP_ESLOPE > 0:
            edge_scores = F.leaky_relu(edge_scores, negative_slope=EXP_ESLOPE)
        elif not EXP_NOELU:
            edge_scores = F.leaky_relu(edge_scores)
        edge_scores = edge_scores.transpose(0, 1)
        raw_edge_scores = edge_scores
        edge_scores = softmax(edge_scores, index=dst_nodes)
        edge_scores = edge_scores.transpose(0, 1)

        if _FUSION == "node":
            scores = scores
        elif _FUSION == "edge":
            scores = edge_scores
        elif _FUSION == "add":
            scores = scores + edge_scores
        elif _FUSION == "raw":
            scores = (raw_node_scores * raw_edge_scores).transpose(0, 1)
        elif _FUSION == "logadd":
            # A6: add in logit space, then apply the final softmax
            #   == softmax(log p_n + log p_e) == renormalization of (p_n*p_e)
            #   The structure of (1)(2)(3) is untouched; only the numerical implementation of (3) changes; default product is bit-for-bit equivalent.
            scores = ((raw_node_scores + raw_edge_scores) / EXP_FUSE_TAU).transpose(0, 1)
        else:
            scores = scores * edge_scores
        scores = scores.transpose(0, 1)
        scores = softmax(scores, index=dst_nodes)
        scores = scores.transpose(0, 1)

        outputs = []
        for h in range(Q.size(0)):
            value = scores[h].squeeze(1)
            sparse_attn = torch.sparse_coo_tensor(
                edge_index, value, size=[Q.size(1), Q.size(1)])
            outputs.append(torch.sparse.mm(sparse_attn, V[h]))
        return torch.cat(outputs, dim=1), scores


class NodeAttention(nn.Module):
    """Single-head local attention; Q/K/V are all projected from node features, and edge features are refreshed once per block."""

    def __init__(self, hidden, edge_dim):
        super().__init__()
        if EXP_QK_LN:
            self.q_ln = LayerNorm(hidden)
            self.k_ln = LayerNorm(hidden)
        self.q_proj = nn.Linear(hidden, hidden)
        self.k_proj = nn.Linear(hidden, hidden)
        self.v_proj = nn.Linear(hidden, hidden)
        self.edge_updater = EdgeFeatureUpdater(hidden, edge_dim)
        self.score = EdgeGuidedAttention(temperature=hidden)

    def forward(self, node_embedding, edge_embedding, edge_index):
        N = node_embedding.size(0)
        q_in = self.q_ln(node_embedding) if EXP_QK_LN else node_embedding
        k_in = self.k_ln(node_embedding) if EXP_QK_LN else node_embedding
        q = self.q_proj(q_in).view(N, 1, -1).transpose(0, 1)
        k = self.k_proj(k_in).view(N, 1, -1).transpose(0, 1)
        v = self.v_proj(node_embedding).view(N, 1, -1).transpose(0, 1)

        edge_embedding = self.edge_updater(node_embedding, edge_index, edge_embedding)
        edge_embedding = edge_embedding.view(1, edge_embedding.size(0), -1)

        attn_out, _ = self.score(q, k, v, edge_embedding, edge_index)
        return attn_out, edge_embedding


class FeedForward(nn.Module):
    def __init__(self, dim, ffn_dim, dropout):
        super().__init__()
        self.lin1 = nn.Linear(dim, ffn_dim)
        self.lin2 = nn.Linear(ffn_dim, dim)
        self.drop1 = nn.Dropout(dropout)
        self.drop2 = nn.Dropout(dropout)

    def forward(self, x):
        x = self.drop1(F.relu(self.lin1(x)))
        return self.drop2(self.lin2(x))


class LocalAttentionBlock(nn.Module):
    """Core computation block: attention residual + FFN residual, each followed by a post-LayerNorm.

    The previous round of component ablation proved both branches are indispensable (removing either drops oracle recall
    from 78.6 to 16.9 / 9.0), so this block must be kept intact.
    """

    def __init__(self, hidden, edge_dim, ffn_dim):
        super().__init__()
        self.attn = NodeAttention(hidden, edge_dim)
        self.ln1 = LayerNorm(hidden)
        self.ln2 = LayerNorm(hidden)
        self.ffn = FeedForward(hidden, ffn_dim, FFN_DROPOUT)

    def forward(self, x, edge_embedding, edge_index):
        if EXP_PRE_LN:
            attn_out, edge_embedding = self.attn(
                self.ln1(x), edge_embedding, edge_index)
            h = x + attn_out
            out = h + self.ffn(self.ln2(h))
        else:
            attn_out, edge_embedding = self.attn(x, edge_embedding, edge_index)
            h = self.ln1(x + attn_out)
            out = self.ln2(h + self.ffn(h))
        return out, edge_embedding


_LEGACY_TOP = (
    ("nodePrj_gnn.", "node_proj."),
    ("edgePrj_linear.", "edge_proj."),
    ("mlpClassifier.", "classifier."),
)
_LEGACY_SUB = (
    ("node_text_Attention.gnn_vs.message_fc.", None),
    ("node_text_Attention.gnn_vs.update_fc.", None),
    ("node_text_Attention.gnn_vs.edge_update_fc.", "attn.edge_updater.edge_update_fc."),
    ("node_text_Attention.gnn_vs.", "attn.edge_updater."),
    ("node_text_Attention.w_qs.", "attn.q_proj."),
    ("node_text_Attention.w_ks.", "attn.k_proj."),
    ("node_text_Attention.w_vs.", "attn.v_proj."),
    ("node_text_Attention.attention.edge_bias_w", None),
    ("node_text_Attention.attention.", "attn.score."),
    ("node_text_Attention.", "attn."),
    ("ffn1.", "ffn."),
    ("node_layer_norm.", "ln1."),
    ("attention_layer_norm.", "ln2."),
    ("gate_a", None),
    ("gate_f", None),
    ("edge_bias_w", None),
)
_LEGACY_BLOCK_RE = re.compile(r"^transformer_module\.(\d+)\.(.*)$")


def migrate_legacy_state_dict(state, n_blocks):
    """Map old checkpoint keys to the cleaned version; return (new state_dict, number of dropped keys)."""
    out = {}
    dropped = 0
    for key, value in state.items():
        m = _LEGACY_BLOCK_RE.match(key)
        if not m:
            new_key = key
            for old, rep in _LEGACY_TOP:
                if key.startswith(old):
                    new_key = rep + key[len(old):]
                    break
            out[new_key] = value
            continue

        idx, rest = int(m.group(1)), m.group(2)
        if idx >= n_blocks or rest.startswith("ffn2.") or rest.startswith("edge_layer_norm."):
            dropped += 1
            continue
        prefix = "transformer_module.0."
        if not rest.startswith(prefix):
            dropped += 1
            continue
        rest = rest[len(prefix):]

        mapped = None
        for old, rep in _LEGACY_SUB:
            if rest.startswith(old):
                mapped = None if rep is None else rep + rest[len(old):]
                break
        if mapped is None:
            dropped += 1
            continue
        out["blocks.%d.%s" % (idx, mapped)] = value
    return out, dropped


class rnt_GNN(nn.Module):
    """Main model. The constructor signature is exactly the same as the old version, for direct calls from training scripts and _dumpv2.py.

    Compatibility arguments ``res_layer / res_type / attention_type / add_noise`` are kept only in the signature
    and no longer participate in computation; ``transformer_head`` is fixed at 1 (the 2-head experiment was shown harmful).
    """

    def __init__(self, in_features, hidden_features, out_features, edge_channel,
                 layer_num, res_layer=3, text_channel=384, transformer_head=1,
                 res_type=0, dim_feedforward=512, attention_type=0, add_noise=False):
        super().__init__()
        if transformer_head != 1:
            raise ValueError("clean arch fixes n_head=1; 2-head was shown harmful")

        self.n_blocks = layer_num  # layer_num = real block count
        node_in = in_features + 8
        edge_in = edge_channel + 4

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
        self.blocks = nn.ModuleList([
            LocalAttentionBlock(hidden_features, hidden_features * 2, dim_feedforward)
            for _ in range(self.n_blocks)
        ])

    def forward(self, data):
        x, edge_index = data.x, data.edge_index
        text = data.gateText
        edge = data.edge_attr

        x, edge = self.feature_expander(x, edge_index, edge)
        x = self.activate(self.node_proj(x, edge_index))

        src, dst = edge_index
        edge = torch.cat([edge, text[src], text[dst]], dim=1)
        edge = F.relu(self.edge_proj(edge))

        for block in self.blocks:
            x, edge = block(x, edge.squeeze(), edge_index)

        return (self.classifier(x),)

    def load_state_dict(self, state_dict, strict=True, **kwargs):
        if any(k.startswith("transformer_module.") for k in state_dict.keys()):
            state_dict, dropped = migrate_legacy_state_dict(state_dict, len(self.blocks))
            print("[clean] migrated legacy state_dict: kept=%d dropped=%d" %
                  (len(state_dict), dropped), flush=True)
        return super().load_state_dict(state_dict, strict=strict, **kwargs)
