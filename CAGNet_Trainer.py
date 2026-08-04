"""
CAGNet_Trainer.py - CAGNet Graph Neural Network Trainer (Proposed Model)

This module implements the CAGNet (Circuit-Aware Graph Network) model proposed
in the paper for hardware Trojan node detection and localization.

Model Architecture (bottom-up):
    1. EdgeEnhancedMPNLayer - Edge-enhanced message passing layer
    2. crossScaledDotProduct / crossMultiHeadAttention - Cross attention mechanism
    3. localTransformerEncoder - Local Transformer encoder
    4. DynamicFeatureExpander - Dynamic feature expander (computes Soft Stealthiness Score)
    5. CAGNet - Main model (feature expansion -> GIN projection -> Transformer encoding -> MLP classification)

Training and Evaluation (OOP encapsulation):
    - Trainer: Training pipeline object (single_train + start_train logic)
    - Evaluator: Evaluation pipeline object (start_evaluate + metric aggregation logic)
    - Tester: Testing/inference pipeline object (trojan_detector + start_test logic)

Auxiliary:
    - HyperparameterConfig: Unified hyperparameter configuration dataclass
    - EarlyStopping: Early stopping mechanism
    - recordDir(): Experiment record directory management
    - Edge consistency losses: edge_consistency_loss, symmetric_edge_loss

Dependencies:
    - trojanDection_util: General utility functions
    - trojanNodeData_creator: Dataset loading
"""

# ==============================================================================
# Part 1: Imports
# ==============================================================================

import os
import random
import time
import math
import argparse
import datetime
import pytz
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import torch_geometric.nn
from torch_geometric.loader import DataLoader
from torch_geometric.nn import (
    MessagePassing, GINConv
)
from torch_geometric.utils import softmax, subgraph
from torch_scatter import scatter_mean, scatter_max, scatter_min
import graphviz

import trojanNodeData_creator
import trojanDection_util as util


# ==============================================================================
# Part 2: Unified Hyperparameter Configuration
# ==============================================================================

@dataclass
class HyperparameterConfig:
    """Unified hyperparameter configuration dataclass.

    Centralizes hardcoded parameters previously scattered across global dictionaries
    and individual functions. Supports overriding defaults via from_dict() class method.

    Attributes:
        dataset: Training dataset index number.
        testData: List of test dataset indices.
        epoch: Total training epochs.
        seed: Random seed.
        beta_init: Initial value for Qf scaling parameter in DynamicFeatureExpander.
        initial_hidden: Hidden layer dimension.
        lr: Final learning rate (endpoint of learning rate decay).
        lr_init: Initial learning rate (starting point of learning rate decay).
        batch_size: Batch size.
        weight_decay: Adam optimizer weight decay coefficient.
        encoder_layer: Number of layers per local encoder in Transformer.
        transformer_layer: Number of stacked Transformer encoder layers.
        transformer_head: Number of attention heads.
        dim_feedforward: FFN intermediate layer dimension.
        l1_lambda: L1 regularization coefficient.
        l2_lambda: L2 regularization coefficient.
        edge_initial_loss: Initial edge loss weight.
        edge_final_loss: Final edge loss weight.
        ffn_dropout: FFN dropout rate.
        node_dropout: Node dropout rate.
        edge_dropout: Edge dropout rate.
    """

    # --- Dataset configuration ---
    dataset: int = 9
    testData: List[int] = field(default_factory=lambda: list(range(4, 24)))

    # --- Training parameters ---
    epoch: int = 101
    seed: int = 34567890
    initial_hidden: int = 64
    lr: float = 0.0001
    lr_init: float = 0.0005
    batch_size: int = 16
    weight_decay: float = 0.000000

    # --- Network architecture parameters ---
    encoder_layer: int = 1
    transformer_layer: int = 10
    transformer_head: int = 1
    dim_feedforward: int = 1024

    # --- Loss function parameters ---
    l1_lambda: float = 0.00000000001
    l2_lambda: float = 0.0000001
    edge_initial_loss: float = 0.000000
    edge_final_loss: float = 0.000
    beta_init: float = 1.0

    # --- Regularization / Dropout parameters ---
    ffn_dropout: float = 0.1
    node_dropout: float = 0.2
    edge_dropout: float = 0.2

    @classmethod
    def from_dict(cls, d: dict) -> "HyperparameterConfig":
        """Create configuration object from dictionary, ignoring undefined keys.

        Args:
            d: Hyperparameter dictionary (may contain keys not defined in this class; they will be ignored).

        Returns:
            HyperparameterConfig instance.
        """
        valid_keys = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in d.items() if k in valid_keys}
        return cls(**filtered)

    def to_dict(self) -> dict:
        """Convert to plain dictionary for serialization or logging."""
        from dataclasses import asdict
        return asdict(self)


# Module-level default configuration instance (replaces original global hyperparameter dict)
default_config = HyperparameterConfig()

# Global evaluation result cache (maintains backward compatibility)
all_result: Dict[int, dict] = {}


# ==============================================================================
# Part 3: Statistical Evaluation Utility Functions
# ==============================================================================

def statistic_model(pred_list: list, label_list: list, file: str = "") -> dict:
    """Compute various metrics for node classification results.

    Args:
        pred_list: Node predicted label list.
        label_list: Node ground truth label list.
        file: Circuit file name (optional).

    Returns:
        Dictionary containing TPR/TNR/FPR/F1/accuracy and other metrics.
    """
    trojan_count = sum(label_list)
    circuit_size = len(label_list)
    normal_count = circuit_size - trojan_count
    success_list, fail_list, miss_list = [], [], []
    positive_normal = 0

    for p in range(len(pred_list)):
        if pred_list[p] == label_list[p] and label_list[p] == 1:
            success_list.append(p)
        elif pred_list[p] == label_list[p] and label_list[p] == 0:
            positive_normal += 1
        else:
            if pred_list[p] == 1:
                fail_list.append(p)
            elif label_list[p] == 1:
                miss_list.append(p)

    statistic_result = {"success_forecast": success_list, "is_trojan": trojan_count > 0,
                        "fail_forecast": fail_list, "miss_forecast": miss_list,
                        "trojan_count": trojan_count, "circuit_size": (circuit_size - trojan_count)}

    circuit_size = len(label_list)
    if trojan_count > 0:
        success_accuracy = float(len(success_list) / circuit_size)
        miss_accuracy = float(len(miss_list) / trojan_count)
        fail_accuracy = float(len(fail_list) / circuit_size)
        error_pred = float(len(fail_list) / (sum(pred_list) + 1))
        pred_accuracy = float(sum(pred_list) / circuit_size)
        forecast = sum(pred_list)
        fail_count = len(fail_list)
        miss_count = len(miss_list)
        resultStr = (
            f"Total nodes: {len(label_list)}, Trojan nodes: {trojan_count}, Detected: {forecast}, "
            f"Detection rate: {success_accuracy:.4f}, Missed: {miss_count}, "
            f"Miss rate: {miss_accuracy:.4f}, "
            f"False positives: {fail_count}, FP rate: {fail_accuracy}, "
            f"Pred probability: {pred_accuracy}, Pred error: {error_pred}")
        statistic_result["result_info"] = resultStr
        statistic_result["miss_accuracy"] = miss_accuracy
        statistic_result["fail_accuracy"] = fail_accuracy
        statistic_result["error_pred"] = error_pred
        TP = len(success_list)
        TN = positive_normal
        FN = len(miss_list)
        FP = len(fail_list)

        statistic_result["TNR"] = float(TN / (TN + FP))
        statistic_result["TPR"] = float(TP / (TP + FN))
        statistic_result["FPR"] = float(FP / (FP + TN))
        statistic_result["ODR"] = float(FN / (FN + TP))
        statistic_result["node_accuracy"] = float((positive_normal + len(success_list)) / circuit_size)
        if sum(pred_list) > 0:
            statistic_result["node_precision"] = float(TP / (TP + FP))
        else:
            statistic_result["node_precision"] = 0.0
        statistic_result["recall"] = statistic_result["TPR"] / (statistic_result["TPR"] + statistic_result["ODR"])
        statistic_result["f1_score"] = 2 * (statistic_result["node_accuracy"] * statistic_result["node_precision"]) / (
                statistic_result["node_accuracy"] + statistic_result["node_precision"])
    else:
        accuracy = float(len(fail_list) / circuit_size)
        error = len(fail_list)
        resultStr = f"Total nodes: {circuit_size}, False positive nodes: {error}, Normal circuit FP rate: {accuracy:.4f}"
        TN = positive_normal
        FP = len(fail_list)
        statistic_result["result_info"] = resultStr
        statistic_result["miss_accuracy"] = 0.0
        statistic_result["fail_accuracy"] = accuracy
        statistic_result["error_pred"] = 1.0
        statistic_result["TPR"] = 1.0 - accuracy
        statistic_result["TNR"] = float(TN / (TN + FP))
        statistic_result["FPR"] = 1.0 - statistic_result["TPR"]
        statistic_result["ODR"] = 1.0 - statistic_result["TNR"]
        statistic_result["node_accuracy"] = float(positive_normal / circuit_size)
        statistic_result["node_precision"] = 0.0
        statistic_result["recall"] = statistic_result["TPR"] / (statistic_result["TPR"] + 1 - statistic_result["TNR"])
        statistic_result["f1_score"] = 0.0

    return statistic_result


# ==============================================================================
# Part 4: GNN Model Architecture Definition
# ==============================================================================


class EdgeEnhancedMPNLayer(MessagePassing):
    """Edge-enhanced message passing layer.

    Design motivation: Standard Transformer attention aggregation is based solely on
    node features, ignoring the structural semantics carried by edges in circuit graphs
    (e.g., signal flow direction, logic type). This module simultaneously fuses node and
    edge features for message passing and edge updates, enabling attention aggregation
    to perceive circuit topology while edge features evolve with each layer.
    """

    def __init__(self, in_node_feats: int, in_edge_feats: int, out_node_feats: int, out_edge_feats: int):
        super(EdgeEnhancedMPNLayer, self).__init__(aggr='add')
        self.message_fc = nn.Linear(in_node_feats * 2 + in_edge_feats, out_node_feats)
        self.update_fc = nn.Linear(in_node_feats + out_node_feats, out_node_feats)
        self.edge_update_fc = nn.Linear(in_node_feats * 2 + in_edge_feats, out_edge_feats)

    def message(self, x_i: torch.Tensor, x_j: torch.Tensor, edge_attr: torch.Tensor) -> torch.Tensor:
        """Compute messages from source to target nodes."""
        msg = torch.cat([x_i, x_j, edge_attr], dim=1)
        msg = F.relu(self.message_fc(msg))
        return msg

    def update(self, inputs: torch.Tensor, x: torch.Tensor) -> torch.Tensor:
        """Update node hidden state based on aggregated messages."""
        h = torch.cat([x, inputs], dim=1)
        h = F.relu(self.update_fc(h))
        return h

    def update_edge(self, x_i: torch.Tensor, x_j: torch.Tensor, edge_attr: torch.Tensor) -> torch.Tensor:
        """Update edge features."""
        edge_input = torch.cat([x_i, x_j, edge_attr], dim=1)
        new_edge_attr = F.relu(self.edge_update_fc(edge_input))
        return new_edge_attr

    def forward(self, x, edge_index, edge_attr):
        """Forward pass: message passing for node update + edge feature update."""
        updated_x = self.propagate(edge_index, x=x, edge_attr=edge_attr)
        source_nodes = x[edge_index[0]]
        target_nodes = x[edge_index[1]]
        updated_edge_attr = self.update_edge(source_nodes, target_nodes, edge_attr)
        return updated_x, updated_edge_attr


class crossScaledDotProduct(nn.Module):
    """Edge-endpoint cross scaled dot-product attention.

    Unlike standard Transformer's full attention matrix, this module computes
    attention between endpoints along graph edges: for each edge (src, dst),
    computes dot product of Q[src] and K[dst] as attention score, then applies
    edge-feature gating for graph-structure-aware attention.
    """

    def __init__(self, temperature: float, attn_dropout: float = 0.1, edge_channel: int = 64, attention_type: int = 0):
        super(crossScaledDotProduct, self).__init__()
        self.temperature = temperature
        self.attention_type = attention_type

    def forward(self, Q: torch.tensor, K: torch.tensor, V: torch.tensor, edge_embedding, edge_index):
        """Edge-endpoint cross attention: computes attention along graph edges.

        Triple attention mechanism:
        1) Inter-node attention: Q[src] . K[dst], capturing directed signal propagation
        2) Edge-gated attention: [Q[src], K[dst]] . edge_emb, modulating attention with edge features
        3) Fusion normalization: multiply both attentons then softmax over target nodes
        """
        src_nodes = edge_index[0]
        dst_nodes = edge_index[1]

        q_src = Q[:, src_nodes, :]
        k_dst = K[:, dst_nodes, :]

        result_list = []
        attention_scores = torch.einsum('hie,hie->hi', q_src, k_dst).unsqueeze(-1)
        attention_scores = attention_scores / math.sqrt(self.temperature)
        attention_scores = attention_scores.transpose(0, 1)
        attention_scores = softmax(attention_scores, index=dst_nodes)
        attention_scores = attention_scores.transpose(0, 1)

        q_dst = Q[:, dst_nodes, :]
        k_src = K[:, src_nodes, :]
        src_dst = torch.cat((q_src, k_dst), dim=2)

        edge_attention_scores = torch.einsum('hie,hie->hi', src_dst, edge_embedding).unsqueeze(-1)
        edge_attention_scores = edge_attention_scores / math.sqrt(self.temperature)
        edge_attention_scores = F.leaky_relu(edge_attention_scores)

        edge_attention_scores = edge_attention_scores.transpose(0, 1)
        edge_attention_scores = softmax(edge_attention_scores, index=dst_nodes)
        edge_attention_scores = edge_attention_scores.transpose(0, 1)

        attention_scores = attention_scores * edge_attention_scores
        attention_scores = attention_scores.transpose(0, 1)
        attention_scores = softmax(attention_scores, index=dst_nodes)
        attention_scores = attention_scores.transpose(0, 1)

        for i in range(Q.size(0)):
            value = attention_scores[i].squeeze(1)
            sparse_head_attn = torch.sparse_coo_tensor(edge_index, value, size=[Q.size(1), Q.size(1)])
            head_result = torch.sparse.mm(sparse_head_attn, V[i])
            result_list.append(head_result)

        output = torch.cat(result_list, dim=1)
        return output, attention_scores


class crossMultiHeadAttention(nn.Module):
    """Multi-head cross attention module.

    Supports two attention types:
    - type=0: Q/K both from node features
    - type=1: Q/K from node features, V fuses edge features via EdgeEnhancedMPNLayer
    """

    def __init__(self, n_head: int, input_channel: int, hidden_channel: int, edge_channel: int,
                 dropout: float = 0.1, attention_type: int = 1):
        super(crossMultiHeadAttention, self).__init__()
        self.n_head = n_head
        self.hidden_channel = hidden_channel
        d_q = d_k = d_v = hidden_channel // n_head
        assert hidden_channel % n_head == 0

        self.w_qs = nn.Linear(input_channel + hidden_channel * 0, hidden_channel)
        self.w_ks = nn.Linear(input_channel + hidden_channel * 0, hidden_channel)
        self.w_vs = nn.Linear(input_channel, hidden_channel)
        self.gnn_vs = EdgeEnhancedMPNLayer(hidden_channel, edge_channel, hidden_channel, edge_channel)
        if self.n_head > 1:
            self.concat_Linear = nn.Linear(hidden_channel, hidden_channel)
        self.type = attention_type
        self.attention = crossScaledDotProduct(temperature=d_k, edge_channel=hidden_channel,
                                               attention_type=attention_type)

    def forward(self, node_embedding, text_embedding, edge_embedding, edge_index):
        """Forward pass: compute multi-head cross attention."""
        n_head = self.n_head
        d_q = d_k = d_v = self.hidden_channel // n_head
        N_q = N_k = N_v = node_embedding.size(0)

        q = k = v = None

        if self.type == 0:
            q = self.w_ks(node_embedding).view(N_k, n_head, d_k)
            k = self.w_ks(node_embedding).view(N_k, n_head, d_k)
            v = self.w_vs(node_embedding).view(N_q, n_head, d_q)
            d_e = 2 * self.hidden_channel // n_head
            e = edge_embedding.size(0)
            edge_embedding = edge_embedding.view(n_head, e, d_e)
        elif self.type == 1:
            qk_node_embedding = node_embedding
            q = self.w_qs(qk_node_embedding).view(N_k, n_head, d_k)
            k = self.w_ks(qk_node_embedding).view(N_k, n_head, d_k)
            v = self.w_vs(node_embedding).view(N_q, n_head, d_q)
            _, edge_embedding = self.gnn_vs(node_embedding, edge_index, edge_embedding)
            d_e = 2 * self.hidden_channel // n_head
            e = edge_embedding.size(0)
            edge_embedding = edge_embedding.view(n_head, e, d_e)

        q = q.transpose(0, 1)
        k = k.transpose(0, 1)
        v = v.transpose(0, 1)
        attention_value, attention_score = self.attention(q, k, v, edge_embedding, edge_index)

        if self.n_head > 1:
            edge_embedding = edge_embedding.transpose(0, 1)
            edge_embedding = edge_embedding.reshape(edge_embedding.size(0), -1)
            attention_value = self.concat_Linear(attention_value)
        return attention_value, edge_embedding


class FFN_linear(nn.Module):
    """Two-layer feed-forward network module."""

    def __init__(self, d_models, hidden_channels, dropout=0.2):
        super(FFN_linear, self).__init__()
        self.lin1 = nn.Linear(d_models, hidden_channels)
        self.lin2 = nn.Linear(hidden_channels, d_models)
        self.Dropout1 = nn.Dropout(dropout)
        self.Dropout2 = nn.Dropout(dropout)

    def forward(self, x, edge_index=None):
        """Forward pass: Linear -> ReLU -> Dropout -> Linear -> Dropout."""
        x = F.relu(self.lin1(x))
        x = self.Dropout1(x)
        x = self.lin2(x)
        x = self.Dropout2(x)
        return x


class localTransformerEncoderLayer(nn.Module):
    """Single layer of the local Transformer encoder.

    Contains cross attention + LayerNorm + FFN residual connection.

    Args:
        node_input: Node input dimension.
        hidden_channel: Hidden channel count.
        text_channel: Text embedding channel count.
        dim_feedforward: FFN intermediate dimension.
        num_heads: Number of attention heads.
        use_bias: Whether to use bias.
        attention_type: Attention type.
        config: Hyperparameter config object (optional, defaults to module-level default_config).
    """

    def __init__(self, node_input, hidden_channel, text_channel, dim_feedforward, num_heads, use_bias=True,
                 attention_type=3, config: Optional[HyperparameterConfig] = None):
        super(localTransformerEncoderLayer, self).__init__()
        cfg = config or default_config
        self.num_heads = num_heads
        self.node_text_Attention = crossMultiHeadAttention(n_head=num_heads,
                                                           input_channel=node_input,
                                                           edge_channel=hidden_channel * 2,
                                                           hidden_channel=hidden_channel,
                                                           attention_type=1)
        self.node_layer_norm = torch_geometric.nn.LayerNorm(hidden_channel)
        self.attention_layer_norm = torch_geometric.nn.LayerNorm(hidden_channel)
        self.ffn1 = FFN_linear(hidden_channel, dim_feedforward, dropout=cfg.ffn_dropout)

    def forward(self, node_embedding, edge_embedding, edge_index, text_embedding=None, batch=None, switch_feq=None):
        """Forward pass: cross attention -> LayerNorm -> FFN residual."""
        node_attention_output, edge_embedding = self.node_text_Attention(node_embedding=node_embedding,
                                                                         text_embedding=text_embedding,
                                                                         edge_embedding=edge_embedding,
                                                                         edge_index=edge_index)
        node_attention_output = self.node_layer_norm(node_embedding + node_attention_output)
        text_node_attention_output = self.attention_layer_norm(
            node_attention_output + self.ffn1(node_attention_output, edge_index))
        return text_node_attention_output, edge_embedding


class localTransformerEncoder(nn.Module):
    """Local Transformer encoder, composed of stacked encoder layers."""

    def __init__(self, encoder_layer, num_layers: int, hidden_channel: int, dim_feedforward: int):
        super(localTransformerEncoder, self).__init__()
        self.transformer_module = nn.ModuleList()
        self.num_layers = num_layers
        self.ffn2 = FFN_linear(hidden_channel * 2, dim_feedforward, dropout=0.2)
        self.edge_layer_norm = nn.LayerNorm(hidden_channel * 2)
        for i in range(num_layers):
            self.transformer_module.append(encoder_layer)

    def forward(self, node_embedding, edge_embedding, edge_index, text_embedding=None,
                batch=None, switch_feq=None):
        """Execute Transformer encoding layer by layer, updating node and edge features."""
        for i in range(self.num_layers):
            node_embedding, edge_embedding = self.transformer_module[i](node_embedding,
                                                                        edge_embedding,
                                                                        edge_index,
                                                                        text_embedding,
                                                                        batch)
        return node_embedding, edge_embedding


class DynamicFeatureExpander(nn.Module):
    """Dynamic feature expander.

    Corresponds to paper Section 3.1 & 3.2:
    1. Compute Soft Stealthiness Score (Qf)
    2. Aggregate contextual statistical features (Min, Max, Mean, Std)
    3. Construct initial edge features (Gradient, Semantic Interaction)

    Args:
        beta_init: Initial value for Qf scaling parameter (if None, uses default_config).
    """

    def __init__(self, beta_init=None):
        super().__init__()
        if beta_init is None:
            beta_init = default_config.beta_init
        self.beta = nn.Parameter(torch.tensor(float(beta_init)))

    def forward(self, x, edge_index, edge_attr_static=None):
        """Forward pass: compute Qf, context aggregation features, and edge semantic features.

        Args:
            x: Node features [N, D_in] (last two columns assumed to be SP0, SP1).
            edge_index: Edge index [2, E].
            edge_attr_static: Original edge features [E, D_edge_raw] (optional).

        Returns:
            (x_dynamic, edge_attr_static): Expanded node features and edge features.
        """
        N = x.size(0)
        src, dst = edge_index
        print(">>>>>>>>>>>>>>>Scaling parameter:", self.beta)

        # --- 1. Compute Qf (Soft Stealthiness Score) ---
        constrained_beta = self.beta
        x_type = x[:, 0:5]
        x_degree = torch.log(x[:, 5:7] + 1.0)
        x_struct_raw = x[:, 7:10]

        SP0 = x[:, 10].view(-1, 1)
        SP1 = x[:, 11].view(-1, 1)
        SF = 2 * SP0 * SP1 + 1e-9
        Qf = torch.exp(-constrained_beta * SF).view(-1, 1)
        qf_src = Qf[src]
        qf_dst = Qf[dst]

        # --- 2. Node context feature aggregation ---
        pre_max, _ = scatter_max(qf_src, dst, dim=0, dim_size=N)
        pre_min, _ = scatter_min(qf_src, dst, dim=0, dim_size=N)
        suc_max, _ = scatter_max(qf_dst, src, dim=0, dim_size=N)
        suc_min, _ = scatter_min(qf_dst, src, dim=0, dim_size=N)

        pre_max[pre_max < -1e9] = 0.0
        pre_min[pre_min > 1e9] = 0.0
        suc_max[suc_max < -1e9] = 0.0
        suc_min[suc_min > 1e9] = 0.0

        pre_mean = scatter_mean(qf_src, dst, dim=0, dim_size=N)
        suc_mean = scatter_mean(qf_dst, src, dim=0, dim_size=N)

        epsilon = 1e-8
        pre_sq_mean = scatter_mean(qf_src ** 2, dst, dim=0, dim_size=N)
        pre_std = torch.sqrt(F.relu(pre_sq_mean - pre_mean ** 2) + epsilon)
        suc_sq_mean = scatter_mean(qf_dst ** 2, src, dim=0, dim_size=N)
        suc_std = torch.sqrt(F.relu(suc_sq_mean - suc_mean ** 2) + epsilon)

        pre_std_log = torch.log(pre_std + 1e-6)
        suc_std_log = torch.log(suc_std + 1e-6)

        # --- 3. Concatenate node features ---
        x_dynamic = torch.cat([
            x_type, x_degree, x_struct_raw,
            SP0, SP1, Qf,
            pre_max, pre_min, pre_mean, pre_std_log,
            suc_max, suc_min, suc_mean, suc_std_log
        ], dim=-1)

        # --- 4. Construct edge features (Edge Semantic Features) ---
        type_rr = qf_src * qf_dst
        type_nr = (1 - qf_src) * qf_dst
        type_nn = (1 - qf_src) * (1 - qf_dst)
        type_rn = qf_src * (1 - qf_dst)
        grad_stealth = qf_dst - qf_src

        edge_soft_semantic = torch.cat([type_rr, type_nr, type_nn, type_rn, grad_stealth], dim=-1)
        if edge_attr_static is not None:
            edge_attr_static = torch.cat(
                [edge_attr_static[:, :-1], edge_soft_semantic], dim=-1)

        return x_dynamic, edge_attr_static


# ==============================================================================
# Part 5: Main Model CAGNet and Training Auxiliary Classes
# ==============================================================================

class CAGNet(nn.Module):
    """Dynamic graph neural network hardware Trojan detection model.

    Overall data flow:
    Feature expansion (DynamicFeatureExpander) -> GIN node projection ->
    Edge feature fusion with text -> Layer-by-layer Transformer update -> MLP classification
    """

    def __init__(self, in_features: int, hidden_features: int, out_features: int, edge_channel: int,
                 layer_num: int, res_layer: int = 3, text_channel: int = 384,
                 transformer_head: int = 1, res_type: int = 0, dim_feedforward: int = 512,
                 attention_type: int = 0, add_noise: bool = False):
        super(CAGNet, self).__init__()
        self.in_features = in_features
        self.hidden_features = hidden_features
        self.out_features = out_features
        self.layer_num = layer_num
        self.res_layer = res_layer
        self.noise = add_noise
        self.res_type = res_type

        self.feature_expander = DynamicFeatureExpander()
        self.in_features = in_features + 8
        self.edge_channel = edge_channel + 4

        self.edgePrj_linear = nn.Linear(self.edge_channel + text_channel * 2, hidden_features * 2)
        self.nodePrj_gnn = GINConv(torch.nn.Sequential(
            torch.nn.Linear(self.in_features + self.in_features * 0, hidden_features),
            torch.nn.ReLU(),
            torch.nn.Linear(hidden_features, hidden_features)
        ))
        self.transformer_module = nn.ModuleList()
        self.activate = nn.LeakyReLU()
        self.mlpClassifier = nn.Sequential(
            nn.Linear(hidden_features, hidden_features // 2),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_features // 2, out_features)
        )

        for i in range(self.layer_num):
            transformer_layer = localTransformerEncoderLayer(node_input=hidden_features,
                                                             hidden_channel=hidden_features,
                                                             text_channel=hidden_features,
                                                             num_heads=transformer_head,
                                                             dim_feedforward=dim_feedforward,
                                                             attention_type=attention_type)
            self.transformer_module.append(localTransformerEncoder(transformer_layer, num_layers=self.res_layer,
                                                                   hidden_channel=hidden_features,
                                                                   dim_feedforward=dim_feedforward))

    def forward(self, data):
        """Forward pass: feature expansion -> GIN projection -> Transformer encoding -> MLP classification.

        Args:
            data: PyG Data object containing x, edge_index, edge_attr, gateText attributes.

        Returns:
            (node_logits,): Node classification logits tuple.
        """
        def update_node_feature(node_features, edge_features, edge, is_cat=True):
            src_indices = edge[0]
            dst_indices = edge[1]
            src_node_features = node_features[src_indices]
            dst_node_features = node_features[dst_indices]
            if is_cat:
                edge_features = torch.cat((edge_features, src_node_features, dst_node_features), dim=1)
            else:
                edge_features = edge_features + torch.cat((src_node_features, dst_node_features), dim=1)
            return edge_features

        x, edge_index = data.x, data.edge_index
        text_embedding = data.gateText
        edge_embedding = data.edge_attr

        x, edge_embedding = self.feature_expander(x, edge_index, edge_embedding)
        x = self.nodePrj_gnn(x, edge_index)
        x = self.activate(x)

        edge_embedding = update_node_feature(text_embedding, edge_embedding, edge_index)
        edge_embedding = self.edgePrj_linear(edge_embedding)
        edge_embedding = F.relu(edge_embedding)

        for i in range(0, self.layer_num - 1):
            x, edge_embedding = self.transformer_module[i](
                node_embedding=x,
                edge_embedding=edge_embedding.squeeze(),
                edge_index=edge_index,
                text_embedding=text_embedding, batch=data.batch
            )

        x = self.mlpClassifier(x)
        return x,


class EarlyStopping:
    """Early stopping to avoid overfitting.

    Args:
        patience: Number of epochs without improvement before stopping.
        verbose: Whether to print improvement messages.
        epoch: Current epoch.
        delta: Minimum change considered as improvement.
    """

    def __init__(self, patience=10, verbose=False, epoch=0, delta=0):
        self.patience = patience
        self.verbose = verbose
        self.counter = 0
        self.best_score = None
        self.early_stop = False
        self.val_loss_min = np.Inf
        self.delta = delta
        self.epoch = epoch

    def __call__(self, val_loss, model, path):
        """Determine whether to early stop; save model if validation loss improves."""
        score = -val_loss
        if self.best_score is None:
            self.best_score = score
            self.save_checkpoint(val_loss, model, path)
        elif score < self.best_score + self.delta:
            self.counter += 1
            if self.verbose:
                print(f'EarlyStopping counter: {self.counter} / {self.patience}')
            if self.counter >= self.patience:
                self.early_stop = True
        else:
            self.best_score = score
            print(f'Validation loss decreased ({self.val_loss_min:.6f} --> {val_loss:.6f}). Saving model {path}')
            self.val_loss_min = val_loss
            self.counter = 0

    def save_checkpoint(self, val_loss, model, path):
        """Save model when validation loss decreases."""
        print(f'Validation loss decreased ({self.val_loss_min:.6f} --> {val_loss:.6f}). Saving model {path}')
        self.val_loss_min = val_loss


# ==============================================================================
# Part 6: Loss Functions and Weight Scheduling
# ==============================================================================

class AdaptivePenaltyLoss(nn.Module):
    """Adaptive penalty loss.

    Design motivation: In hardware Trojan detection, both false positives and false
    negatives require strict penalties, and penalty weights should adapt during training.

    Args:
        base_loss_weight: Base cross-entropy loss weight.
        fp_init_penalty: Initial false positive penalty value.
        fn_init_penalty: Initial false negative penalty value.
    """

    def __init__(self, base_loss_weight: float = 1.0, fp_init_penalty: float = 1.0, fn_init_penalty: float = 1.0):
        super().__init__()
        self.base_loss_weight = base_loss_weight
        self.fp_penalty = nn.Parameter(torch.tensor(fp_init_penalty))
        self.fn_penalty = nn.Parameter(torch.tensor(fn_init_penalty))

    def forward(self, outputs: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """Compute adaptive penalty loss = base CE + FP penalty + FN penalty."""
        ce_loss = F.cross_entropy(outputs, targets)
        with torch.no_grad():
            fp_rate = ((targets == 0) & (outputs.argmax(1) == 1)).float().mean()
        with torch.no_grad():
            fn_rate = ((targets == 1) & (outputs.argmax(1) == 0)).float().mean()
        fp_loss = F.softplus(self.fp_penalty * fp_rate)
        fn_loss = F.softplus(self.fn_penalty * fn_rate)
        return self.base_loss_weight * ce_loss + fp_loss + fn_loss


def get_edge_weight(epoch: int, config: Optional[HyperparameterConfig] = None, max_epochs: int = 400) -> float:
    """Return edge loss weight based on training phase (three-stage).

    Args:
        epoch: Current training epoch.
        config: Hyperparameter config (optional).
        max_epochs: Maximum training epochs.

    Returns:
        Edge loss weight for the current phase.
    """
    cfg = config or default_config
    if epoch < max_epochs // 3:
        return cfg.edge_initial_loss
    elif epoch < max_epochs * 2 // 3:
        return cfg.edge_final_loss
    else:
        return cfg.edge_initial_loss


def get_edge_consistency_weight(epoch: int, max_epoch: int,
                                config: Optional[HyperparameterConfig] = None) -> float:
    """Compute edge consistency loss weight using S-curve.

    Args:
        epoch: Current training epoch.
        max_epoch: Maximum training epochs.
        config: Hyperparameter config (optional).

    Returns:
        Edge consistency loss weight for the current epoch.
    """
    cfg = config or default_config
    start_epoch = max_epoch // 5
    end_epoch = max_epoch * 4 // 5
    center_epoch = max_epoch // 2
    initial_weight = cfg.edge_initial_loss
    final_weight = cfg.edge_final_loss

    if epoch <= start_epoch:
        return 0.0001
    if epoch >= end_epoch:
        return final_weight

    epoch_range = end_epoch - start_epoch
    k = 2.0 / epoch_range
    x = (epoch - start_epoch) / epoch_range
    weight = initial_weight + (final_weight - initial_weight) / (
            1 + np.exp(-k * (x * epoch_range - (center_epoch - start_epoch))))
    return weight


def calculate_weight(epoch: int, total_epochs: int,
                     config: Optional[HyperparameterConfig] = None) -> float:
    """Compute dynamic weight (Gaussian bell curve), increasing to peak then decreasing.

    Args:
        epoch: Current training epoch.
        total_epochs: Total training epochs.
        config: Hyperparameter config (optional).

    Returns:
        Weight value for the current epoch.
    """
    cfg = config or default_config
    peak_ratio = 0.5
    width_factor = 0.3
    init_weight = cfg.edge_initial_loss
    peak_weight = cfg.edge_final_loss

    peak_epoch = total_epochs * peak_ratio
    sigma = total_epochs * width_factor
    weight_factor = np.exp(-0.5 * ((epoch - peak_epoch) / sigma) ** 2)
    start_factor = np.exp(-0.5 * ((1 - peak_epoch) / sigma) ** 2)
    adjusted_factor = (weight_factor - start_factor) / (1 - start_factor)
    return init_weight + (peak_weight - init_weight) * adjusted_factor


def edge_consistency_loss(preds, edge_index, clip_value=10.0):
    """Compute edge consistency loss, encouraging similar predictions for adjacent nodes.

    Args:
        preds: Model predicted node probabilities (N, 2).
        edge_index: Edge index (2, E).
        clip_value: Gradient clipping value.

    Returns:
        Edge consistency loss scalar.
    """
    src, dst = edge_index
    pred_src = preds[src]
    pred_dst = preds[dst]
    pred_src_norm = torch.sigmoid(pred_src)
    pred_dst_norm = torch.sigmoid(pred_dst)
    edge_loss = F.binary_cross_entropy_with_logits(
        pred_src_norm[:, 1], pred_dst_norm[:, 1].detach())
    return edge_loss


def symmetric_edge_loss(preds, edge_index):
    """Symmetric gradient propagation edge consistency loss (BCE + MSE).

    Args:
        preds: Model predicted node logits (N, 2).
        edge_index: Edge index (2, E).

    Returns:
        Symmetric edge loss scalar.
    """
    src, dst = edge_index
    pred_src = preds[src]
    pred_dst = preds[dst]
    prob_src = torch.sigmoid(pred_src[:, 1])
    prob_dst = torch.sigmoid(pred_dst[:, 1])
    mse_loss = F.mse_loss(prob_src, prob_dst)
    bce_loss = F.binary_cross_entropy(prob_src, prob_dst) + F.binary_cross_entropy(prob_dst, prob_src)
    return bce_loss + mse_loss


def connected_subgraph_loss(logit, edge_index, threshold=0.5):
    """Compute connectivity subgraph loss, penalizing fragmented Trojan prediction regions.

    Args:
        logit: Node classification logits (N, C).
        edge_index: Edge index (2, E).
        threshold: Trojan determination threshold.

    Returns:
        Connectivity + density + entropy combined loss scalar.
    """
    preds = logit.argmax(dim=1)
    malware_nodes = (preds > threshold).nonzero(as_tuple=True)[0]

    if len(malware_nodes) == 0:
        return torch.tensor(0.0, device=preds.device)
    if len(malware_nodes) == 1:
        return torch.tensor(1.0, device=preds.device)

    sub_edge_index, _ = subgraph(malware_nodes, edge_index, relabel_nodes=True)
    num_components, component = custom_connected_components(sub_edge_index, len(malware_nodes))

    unique_components, component_counts = torch.unique(component, return_counts=True)
    num_subgraphs = len(unique_components)

    component_probs = component_counts.float() / component_counts.sum()
    entropy = -torch.sum(component_probs * torch.log(component_probs + 1e-8))
    connectivity_penalty = (num_subgraphs - 1) / max(1, len(malware_nodes) - 1)

    if sub_edge_index.size(1) > 0:
        max_possible_edges = len(malware_nodes) * (len(malware_nodes) - 1)
        density = sub_edge_index.size(1) / max(max_possible_edges, 1)
        density_penalty = 1 - density
    else:
        density_penalty = 1.0

    loss = connectivity_penalty + density_penalty + 0.5 * entropy
    return loss


def custom_connected_components(edge_index, num_nodes):
    """Compute connected components using BFS.

    Args:
        edge_index: Subgraph edge index.
        num_nodes: Number of subgraph nodes.

    Returns:
        (num_components, component): Number of components and per-node component labels.
    """
    component = torch.full((num_nodes,), -1, dtype=torch.long, device=edge_index.device)
    num_components = 0

    for node in range(num_nodes):
        if component[node] == -1:
            queue = [node]
            component[node] = num_components
            while queue:
                current = queue.pop(0)
                neighbors = edge_index[1, edge_index[0] == current].tolist()
                for neighbor in neighbors:
                    if component[neighbor] == -1:
                        component[neighbor] = num_components
                        queue.append(neighbor)
            num_components += 1

    return num_components, component


# ==============================================================================
# Part 7: Trainer Pipeline Class
# ==============================================================================

class Trainer:
    """Training pipeline object, encapsulating the complete training loop logic.

    Holds model, optimizer configuration, early stopping object, record file handles,
    and exposes train() method for the complete training pipeline.

    Args:
        config: Hyperparameter configuration object.
        device: Training device (e.g., 'cuda:0').
        model_basePath: Base path for model saving.
        base_file: Experiment file prefix name.
    """

    def __init__(self, config: HyperparameterConfig, device, model_basePath: str,
                 base_file: str = "CAGNet"):
        self.config = config
        self.device = device
        self.model_basePath = model_basePath
        self.base_file = base_file
        self.model: Optional[CAGNet] = None
        self.early_stopping: Optional[EarlyStopping] = None
        self.record_file = None

    def _setup_seed(self):
        """Set global random seeds for reproducibility."""
        seed = self.config.seed
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)
        torch.cuda.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)

    def _build_dataloaders(self, is_batch: bool = True):
        """Build train/verify/test data loaders.

        Args:
            is_batch: Whether to use batch loading.

        Returns:
            (Dataset, train_loader, verify_loader, test_loader_list)
        """
        train_data_index = [2, 3]
        Dataset, seq_path = trojanNodeData_creator.get_mergeData(merge_list=train_data_index)
        Dataset.shuffle()
        train_split = Dataset[:len(Dataset) * 6 // 10]
        verify_split = Dataset[len(Dataset) * 6 // 10:]

        if self.record_file:
            self.record_file.write(f'Train:Test = {len(train_split)}:{len(verify_split)}\n')
            self.record_file.write(str(train_data_index) + "\n")

        # Test dataset loading
        test_loader_list = []
        for value in self.config.testData:
            test_Dataset = trojanNodeData_creator.gateNetlistDataset(value)
            test_loader = DataLoader(test_Dataset, batch_size=1, shuffle=False)
            test_loader_list.append(test_loader)

        if is_batch:
            batch_size = self.config.batch_size
            train_loader = DataLoader(train_split, batch_size=batch_size, shuffle=True)
            verify_loader = DataLoader(verify_split, batch_size=batch_size, shuffle=False)
        else:
            train_loader = train_split
            verify_loader = verify_split

        return Dataset, train_loader, verify_loader, test_loader_list

    def _build_model(self, Dataset, edge_size: int) -> CAGNet:
        """Initialize CAGNet model and move to target device.

        Args:
            Dataset: Dataset object (for obtaining num_features/num_classes).
            edge_size: Edge feature dimension.

        Returns:
            Initialized CAGNet model.
        """
        model = CAGNet(
            in_features=Dataset.num_features,
            hidden_features=self.config.initial_hidden,
            edge_channel=edge_size,
            out_features=Dataset.num_classes,
            layer_num=self.config.transformer_layer,
            res_layer=self.config.encoder_layer,
            transformer_head=self.config.transformer_head,
            dim_feedforward=self.config.dim_feedforward,
            add_noise=True
        )
        model = model.to(self.device)
        return model

    def train_epoch(self, train_loader, epoch: int) -> float:
        """Execute single training epoch: forward pass -> compute losses -> backward pass.

        Args:
            train_loader: Training data loader.
            epoch: Current training epoch.

        Returns:
            Average training loss.
        """
        cfg = self.config
        # Learning rate decay strategy
        lr_init = cfg.lr_init
        lr_final = cfg.lr
        n = cfg.epoch - 1
        decay_rate = ((lr_init / lr_final) ** 2 - 1) / n
        lr = lr_init / np.sqrt(1 + decay_rate * epoch)

        optimizer = torch.optim.Adam(self.model.parameters(), lr=lr, weight_decay=cfg.weight_decay)
        criterion = torch.nn.CrossEntropyLoss().to(self.device)
        edge_criterion1 = torch.nn.CrossEntropyLoss().to(self.device)
        edge_criterion2 = torch.nn.CrossEntropyLoss().to(self.device)

        self.model.train()
        total_loss = 0
        for graph_data in train_loader:
            graph_data = graph_data.to(self.device)
            out = self.model(graph_data)
            node_out, edge_out = None, None
            if len(out) == 2:
                node_out, edge_out = out
            elif len(out) == 3:
                node_out, _, edge_out = out
            else:
                node_out = out[0]

            optimizer.zero_grad()

            # 1. Node classification cross-entropy loss
            loss = criterion(node_out, graph_data.y)

            # 2. L1/L2 regularization
            l1_reg = torch.tensor(0., requires_grad=True)
            for name, param in self.model.named_parameters():
                if 'weight' in name:
                    l1_reg = l1_reg + torch.norm(param, 1)
            l1_reg = cfg.l1_lambda * l1_reg

            l2_reg = torch.tensor(0., requires_grad=True)
            for name, param in self.model.named_parameters():
                if 'weight' in name:
                    l2_reg = l2_reg + torch.norm(param, 2) ** 2
            l2_reg = cfg.l2_lambda * l2_reg

            # 3. Edge classification loss
            src, dst = graph_data.edge_index
            pred_src = node_out[src]
            pred_dst = node_out[dst]
            y_src = graph_data.y[src]
            y_dst = graph_data.y[dst]
            edge_loss = edge_criterion1(pred_src, y_src) + edge_criterion2(pred_dst, y_dst)

            # 4. Total loss = node loss + edge loss + regularization
            loss = loss + edge_loss * cfg.edge_initial_loss + l1_reg + l2_reg
            loss.backward()
            optimizer.step()
            total_loss += loss.item()

        return total_loss / len(train_loader)

    def train(self, is_train: bool = True, is_batch: bool = True):
        """Execute complete training pipeline: data loading -> model init -> training loop -> statistics.

        Args:
            is_train: Whether to perform training (False = load model and evaluate only).
            is_batch: Whether to use batch loading.
        """
        self._setup_seed()
        model_basePath, now_time = recordDir(self.model_basePath)
        self.record_file = open(f'{model_basePath}{now_time}{self.base_file}_record.txt', 'a')
        self.record_file.write(now_time + "\n")
        self.record_file.write(str(self.config.to_dict()) + "\n")

        Dataset, train_loader, verify_loader, test_loader_list = self._build_dataloaders(is_batch)
        edge_size = len(Dataset[0].edge_attr[0])
        self.model = self._build_model(Dataset, edge_size)
        print(self.device, self.model)
        self.record_file.write(str(self.model) + "\n")

        if not is_train:
            self.model.load_state_dict(torch.load(self.model_basePath))
            evaluator = Evaluator(self.config, self.device)
            evaluator.evaluate_dataset(self.model, test_loader_list, record=self.record_file)
            self.record_file.close()
            return

        self.early_stopping = EarlyStopping(patience=10, epoch=0, verbose=True)
        evaluator = Evaluator(self.config, self.device)

        for epoch in range(1, self.config.epoch):
            self.early_stopping.epoch = epoch
            model_name = (f'{self.base_file}_{type(self.model).__name__}_'
                          f'data[231, 232]_{now_time}_epoch{epoch}_{self.device}.pth')
            model_path = model_basePath + model_name
            start_time = time.time()

            loss = self.train_epoch(train_loader, epoch)
            self.early_stopping(loss, self.model, model_path)

            if epoch % 5 == 0:
                end_time = time.time()
                run_time = end_time - start_time
                train_acc, _ = evaluator.evaluate(self.model, train_loader)
                print("=======================================")
                test_acc, test_pred = evaluator.evaluate(self.model, verify_loader)
                print(f'device:{self.device},Epoch: {epoch}, Loss: {loss},'
                      f'train_acc:{train_acc},test_acc:{test_acc},time:{run_time}')
                print("******************************Testing*********************************")
                self.record_file.write(
                    f'\n******************************epoch:{epoch}_loss:{loss}*********************************\n')
                evaluator.evaluate_dataset(self.model, test_loader_list,
                                           record=self.record_file, epoch=epoch)

                currTPR = all_result[epoch]["TPR"]
                currF1 = all_result[epoch]["F1_score"]
                currFPR = all_result[epoch]["FPR"]
                if currTPR >= 0.75 and currF1 >= 0.8 and currFPR <= 0.001:
                    torch.save(self.model.state_dict(), model_path)

        # Weighted ranking of all epoch evaluation results
        weights = {"Precision": 0.2, "TPR": 0.2, "FPR": 0.25, "F1_score": 0.3, "GDR": 0.05}
        all_result_str = []
        for key, value in all_result.items():
            score = (value["Precision"] * weights["Precision"] +
                     value["TPR"] * weights["TPR"] +
                     (1 - value["FPR"]) * weights["FPR"] +
                     value["F1_score"] * weights["F1_score"] +
                     value["GDR"] * weights["GDR"])
            all_result_str.append([score, str(value)])
        all_result_str.sort(key=lambda x: x[0])
        for i in range(len(all_result_str)):
            self.record_file.write(all_result_str[i][1] + "\n")
            print(all_result_str[i][1])
        self.record_file.close()


# ==============================================================================
# Part 8: Evaluator Pipeline Class
# ==============================================================================

class Evaluator:
    """Evaluation pipeline object, encapsulating model evaluation and metric aggregation.

    Exposes evaluate() (single DataLoader verification mode) and
    evaluate_dataset() (multi-dataset comprehensive evaluation mode).

    Args:
        config: Hyperparameter configuration object.
        device: Evaluation device.
    """

    # Dataset index to name mapping
    DATASET_INDEX = {
        0: "HT_TC_c2670", 1: "HT_TC_c3540", 2: "HT_TC_c5315", 3: "HT_TC_c6288",
        4: "HT_TC_s13207", 5: "HT_TC_s1423", 6: "HT_TC_s15850", 7: "HT_TC_s35932",
        8: "HT_TS_s13207", 9: "HT_TS_s1423", 10: "HT_TS_s15850", 11: "HT_TS_s35932",
        12: "HT_RS232", 13: "Attrition_s15850", 14: "Attrition_s13207",
        15: "Attrition_c6288", 16: "Attrition_c7552", 17: "Attrition_aes",
        18: "normal_IWLS_dc", 19: "normal_EFPL_dc",
    }

    def __init__(self, config: HyperparameterConfig, device):
        self.config = config
        self.device = device

    def evaluate(self, model, data_loader, is_verify: bool = True):
        """Verification mode evaluation: compute node classification accuracy.

        Args:
            model: Evaluation model.
            data_loader: Data loader.
            is_verify: Whether in verification mode.

        Returns:
            (accuracy, pred_list): Accuracy and predicted Trojan node indices.
        """
        model.eval()
        correct = 0
        allnode = 0
        pred_list = []
        for graph_data in data_loader:
            graph_data = graph_data.to(self.device)
            out = model(graph_data)
            node_out = self._extract_node_output(out)
            pred = node_out.argmax(dim=1)
            statistic_result = statistic_model(pred.tolist(), graph_data.y.tolist())
            print("*****Node:", statistic_result["result_info"])
            correct += pred.eq(graph_data.y).sum()
            allnode += len(graph_data.y)
            pred_list.append([p for p, x in enumerate(pred.tolist()) if x == 1])
        return correct / allnode, pred_list

    def evaluate_dataset(self, model, loader_list: list, record=None, epoch: int = 0):
        """Multi-dataset comprehensive evaluation: iterate test sets, aggregate metrics.

        Args:
            model: Evaluation model.
            loader_list: List of test data loaders.
            record: Record file handle (optional).
            epoch: Current training epoch.
        """
        model.eval()
        all_evaluation = {}
        index = 0

        for loader in loader_list:
            print(loader)
            evaluation = self._init_evaluation_dict()
            true_positive, true_negative, false_positive, false_negative = 0, 0, 0, 0
            fail_accuracy, miss_accuracy, error_accuracy = 0, 0, 0
            miss_count, failed_count = 0, 0
            start_time = time.time()

            for graph_data in loader:
                graph_data = graph_data.to(self.device)
                out = model(graph_data)
                node_out = self._extract_node_output(out)
                file = graph_data.file[0]
                pred = node_out.argmax(dim=1)
                pred_list = pred.tolist()
                current_circuit = file.split("/")[-1]
                statistic_result = statistic_model(pred_list, graph_data.y.tolist())
                if sum(pred_list) > 0:
                    print("*****Node:", current_circuit, statistic_result["result_info"])
                if record:
                    record.write(f'{current_circuit}:{statistic_result["result_info"]}\n')
                statistic_result["file"] = current_circuit
                statistic_result["prediction_result"] = pred

                (true_positive, true_negative, false_positive, false_negative,
                 fail_accuracy, miss_accuracy, error_accuracy, miss_count, failed_count) = \
                    self._aggregate_metrics(
                        evaluation, statistic_result,
                        true_positive, true_negative, false_positive, false_negative,
                        fail_accuracy, miss_accuracy, error_accuracy, miss_count, failed_count)

            result_info = self._compute_graph_metrics(
                evaluation, true_positive, true_negative, false_positive, false_negative,
                fail_accuracy, miss_accuracy, error_accuracy, miss_count, failed_count,
                len(loader), record)

            end_time = time.time()
            run_time = (end_time - start_time) / len(loader)
            print(f'Average detection time: {run_time}')
            if record:
                record.write(f'Average detection time: {run_time}\n')
                record.write(f'Average graph classification result: {result_info}\n')

            if index != 12:
                all_evaluation[self.DATASET_INDEX.get(index, f"dataset_{index}")] = evaluation
            index += 1

        average_result = self._compute_dataset_average(all_evaluation, epoch)
        all_result[epoch] = average_result

    @staticmethod
    def _extract_node_output(out):
        """Extract node logits from model output tuple."""
        return out[0]

    @staticmethod
    def _init_evaluation_dict() -> dict:
        """Initialize evaluation metrics dictionary."""
        return {
            "TPR": 0.0, "TNR": 0.0, "ODR": 0.0, "FPR": 0.0,
            "node_accuracy": 0.0, "node_precision": 0.0, "recall": 0.0, "f1_score": 0.0,
            "all_node": 0, "all_trojan": 0, "normal_count": 0, "infected_count": 0,
            "miss_count": 0, "failed_count": 0, "GDR": 0
        }

    @staticmethod
    def _aggregate_metrics(evaluation, statistic_result,
                           true_positive, true_negative, false_positive, false_negative,
                           fail_accuracy, miss_accuracy, error_accuracy,
                           miss_count, failed_count) -> tuple:
        """Accumulate single graph statistics into evaluation metrics."""
        pred_accuracy = sum(statistic_result["prediction_result"]) / len(statistic_result["prediction_result"])
        threshold = 0.00000
        if statistic_result["is_trojan"]:
            evaluation["infected_count"] += 1
            if pred_accuracy > threshold:
                true_positive += 1
            else:
                false_negative += 1
            if statistic_result["node_precision"] != 0:
                evaluation["GDR"] += 1
        else:
            evaluation["normal_count"] += 1
            if statistic_result["TNR"] == 1.0:
                evaluation["GDR"] += 1
            if pred_accuracy <= threshold:
                true_negative += 1
            else:
                false_positive += 1

        fail_accuracy += statistic_result["fail_accuracy"]
        miss_accuracy += statistic_result["miss_accuracy"]
        error_accuracy += statistic_result["error_pred"]
        miss_count += len(statistic_result["miss_forecast"])
        failed_count += len(statistic_result["fail_forecast"])
        evaluation["all_node"] += statistic_result["circuit_size"]
        evaluation["TNR"] += statistic_result["TNR"]
        evaluation["TPR"] += statistic_result["TPR"]
        evaluation["ODR"] += statistic_result["ODR"]
        evaluation["FPR"] += statistic_result["FPR"]
        evaluation["node_accuracy"] += statistic_result["node_accuracy"]
        evaluation["node_precision"] += statistic_result["node_precision"]
        evaluation["recall"] += statistic_result["recall"]
        evaluation["f1_score"] += statistic_result["f1_score"]
        evaluation["all_trojan"] += statistic_result["trojan_count"]

        return (true_positive, true_negative, false_positive, false_negative,
                fail_accuracy, miss_accuracy, error_accuracy, miss_count, failed_count)

    @staticmethod
    def _compute_graph_metrics(evaluation, true_positive, true_negative,
                               false_positive, false_negative,
                               fail_accuracy, miss_accuracy, error_accuracy,
                               miss_count, failed_count, num_graphs, record=None) -> str:
        """Compute graph-level comprehensive metrics and print/record."""
        TPR, TNR, FPR, FNR = 0, 0, 0, 0
        m = true_negative + true_positive + false_negative + false_positive
        if true_positive + false_negative != 0:
            TPR = float(true_positive / (true_positive + false_negative))
        if true_negative + false_positive != 0:
            TNR = float(true_negative / (true_negative + false_positive))
        if false_positive + true_negative != 0:
            FPR = float(false_positive / (false_positive + true_negative))
        if true_positive + false_negative != 0:
            FNR = float(false_negative / (true_positive + false_negative))

        accuracy = float((true_negative + true_positive) / m)
        fail_accuracy = float(fail_accuracy / m)
        miss_accuracy = float(miss_accuracy / m)
        error_accuracy = float(error_accuracy / m)
        miss_count_avg = float(miss_count / m)
        failed_count_avg = float(failed_count / m)

        if true_positive == 0 and false_positive == 0:
            precision = 0
        else:
            precision = float(true_positive / (true_positive + false_positive))
        if precision + accuracy == 0:
            F1_score = 0
        else:
            F1_score = 2 * (precision * accuracy) / (precision + accuracy)

        print("Average node count:", evaluation["all_node"] // num_graphs)
        print("Average Trojan node count:", evaluation["all_trojan"] // (evaluation["infected_count"] + 1e-9))

        result_info = (f"\nTPR: {TPR}\nTNR: {TNR}\nFPR: {FPR}\nFNR: {FNR}"
                       f"\nPrecision: {precision}\nAccuracy: {accuracy}\nF1 Score: {F1_score}"
                       f"\nAvg FP count: {failed_count_avg}\nAvg FP rate: {fail_accuracy}"
                       f"\nAvg miss count: {miss_count_avg}\nAvg miss rate: {miss_accuracy}"
                       f"\nAvg pred error: {error_accuracy}")

        print("Average node classification results:")
        for key, value in evaluation.items():
            if key != "TPR" or key != "FDR":
                print(f'{key}:{float(value / num_graphs)}')
                if record:
                    record.write(f'{key}:{float(value / num_graphs)}' + "\n")
                evaluation[key] = float(value / num_graphs)
            else:
                print(f'{key}:{value}')
                if record:
                    record.write(f'{key}:{value}' + "\n")
        print(result_info)
        return result_info

    @staticmethod
    def _compute_dataset_average(all_evaluation: dict, epoch: int) -> dict:
        """Aggregate evaluation results across datasets, compute HT/Normal averages.

        Args:
            all_evaluation: Evaluation metrics dictionary per dataset.
            epoch: Current training epoch.

        Returns:
            Dictionary containing average metrics.
        """
        HT_average_TPR, HT_average_FPR, HT_average_Precision = 0.0, 0.0, 0.0
        HT_average_F1, HT_average_GDR = 0.0, 0.0
        normal_FPR, normal_GDR = 0.0, 0.0

        for key, value in all_evaluation.items():
            if "HT" in key:
                print(key)
                print(value)
                HT_average_TPR += value["TPR"]
                HT_average_FPR += value["FPR"]
                HT_average_Precision += value["node_precision"]
                HT_average_F1 += value["f1_score"]
                HT_average_GDR += value["GDR"]
            else:
                normal_FPR += value["FPR"]
                normal_GDR += value["GDR"]

        HT_num = 12
        HT_average_TPR /= HT_num
        HT_average_FPR /= HT_num
        HT_average_GDR /= HT_num
        HT_average_Precision /= HT_num
        HT_average_F1 /= HT_num
        normal_num = 2
        normal_average_FPR = normal_FPR / normal_num
        normal_average_GDR = normal_GDR / normal_num

        return {
            "epoch": epoch, "TPR": HT_average_TPR, "FPR": HT_average_FPR,
            "Precision": HT_average_Precision, "F1_score": HT_average_F1,
            "GDR": HT_average_GDR, "normal_FPR": normal_average_FPR,
            "normal_GDR": normal_average_GDR,
        }


# ==============================================================================
# Part 9: Tester Pipeline Class
# ==============================================================================

class Tester:
    """Testing/inference pipeline object, encapsulating Trojan detection and batch testing.

    Exposes detect() (single dataset inference) and run() (batch testing) methods.

    Args:
        config: Hyperparameter configuration object.
        device: Testing device.
    """

    def __init__(self, config: HyperparameterConfig, device):
        self.config = config
        self.device = device

    def detect(self, model, dataset, is_correct: bool = True) -> tuple:
        """Perform inference on each graph in the dataset and aggregate evaluation metrics.

        Args:
            model: Test model.
            dataset: PyG dataset.
            is_correct: Whether to perform correction.

        Returns:
            (nodePrimDir, predRecordDir, resultInfo, evaluateScore)
        """
        predRecordDir = {}
        nodePrimDir = {}
        true_positive, true_negative, false_positive, false_negative = 0, 0, 0, 0
        fail_accuracy, miss_accuracy, error_accuracy = 0, 0, 0
        evaluation = {
            "TPR": 0.0, "TNR": 0.0, "ODR": 0.0, "FPR": 0.0,
            "node_accuracy": 0.0, "node_precision": 0.0, "recall": 0.0, "f1_score": 0.0,
            "all_node": 0, "all_trojan": 0, "normal_count": 0, "infected_count": 0, "GDR": 0
        }

        model.eval()
        for i in range(len(dataset)):
            data = dataset[i].to(self.device)
            file = data.file
            file = file[file.find("trojan_netlist", 1) - 1:]
            result = model(data)
            out = result[0] if len(result) >= 1 else result
            pred_result = out.argmax(dim=1).tolist()
            statistic_result = statistic_model(pred_result, data.y, file)

            nodePrimDir[file] = data.y.tolist()
            statistic_result["file"] = file.split("/")[-1]
            statistic_result["prediction_result"] = pred_result
            print(statistic_result["file"], statistic_result["result_info"])

            pred_accuracy = sum(pred_result) / len(pred_result)
            threshold = 0.00000
            if statistic_result["is_trojan"]:
                evaluation["infected_count"] += 1
                if pred_accuracy > threshold:
                    true_positive += 1
                else:
                    false_negative += 1
                if statistic_result["node_precision"] != 0:
                    evaluation["GDR"] += 1
            else:
                evaluation["normal_count"] += 1
                if statistic_result["TNR"] == 1.0:
                    evaluation["GDR"] += 1
                if pred_accuracy <= threshold:
                    true_negative += 1
                else:
                    false_positive += 1

            predRecordDir[statistic_result["file"]] = pred_result
            fail_accuracy += statistic_result["fail_accuracy"]
            miss_accuracy += statistic_result["miss_accuracy"]
            error_accuracy += statistic_result["error_pred"]
            evaluation["all_node"] += statistic_result["circuit_size"]
            evaluation["TNR"] += statistic_result["TNR"]
            evaluation["TPR"] += statistic_result["TPR"]
            evaluation["ODR"] += statistic_result["ODR"]
            evaluation["FPR"] += statistic_result["FPR"]
            evaluation["node_accuracy"] += statistic_result["node_accuracy"]
            evaluation["node_precision"] += statistic_result["node_precision"]
            evaluation["recall"] += statistic_result["recall"]
            evaluation["f1_score"] += statistic_result["f1_score"]
            evaluation["all_trojan"] += statistic_result["trojan_count"]

        # Compute graph-level comprehensive metrics
        TPR, TNR, FPR, FNR = 0, 0, 0, 0
        m = true_negative + true_positive + false_negative + false_positive
        if true_positive + false_negative != 0:
            TPR = float(true_positive / (true_positive + false_negative))
        if true_negative + false_positive != 0:
            TNR = float(true_negative / (true_negative + false_positive))
        if false_positive + true_negative != 0:
            FPR = float(false_positive / (false_positive + true_negative))
        if true_positive + false_negative != 0:
            FNR = float(false_negative / (true_positive + false_negative))

        accuracy = float((true_negative + true_positive) / m)
        fail_accuracy = float(fail_accuracy / m)
        miss_accuracy = float(miss_accuracy / m)
        error_accuracy = float(error_accuracy / m)

        if true_positive == 0 and false_positive == 0:
            precision = 0
        else:
            precision = float(true_positive / (true_positive + false_positive))
        if precision + accuracy == 0:
            F1_score = 0
        else:
            F1_score = 2 * (precision * accuracy) / (precision + accuracy)

        evaluateScore = (1 - fail_accuracy) * (TPR + TNR) / (
                1 + FPR + abs(TNR - TPR) / (TNR + TPR + 1))

        print("Average node count:", evaluation["all_node"] // len(dataset))
        print("Average Trojan node count:", evaluation["all_trojan"] // (evaluation["infected_count"] + 1e-9))
        resultInfo = (f"\nTPR: {TPR}\nTNR: {TNR}\nFPR: {FPR}\nFNR: {FNR}"
                      f"\nPrecision: {precision}\nAccuracy: {accuracy}\nF1 Score: {F1_score}"
                      f"\nAvg FP rate: {fail_accuracy}\nAvg miss rate: {miss_accuracy}"
                      f"\nAvg pred error: {error_accuracy}")
        print("Average node classification results:")
        for key, value in evaluation.items():
            print(f'{key}:{float(value / len(dataset))}')

        return nodePrimDir, predRecordDir, resultInfo, evaluateScore

    def run(self, model, data_index_list: list, is_correct: bool = False):
        """Batch testing: iterate multiple dataset indices, load and detect each.

        Args:
            model: Test model.
            data_index_list: List of dataset indices.
            is_correct: Whether to perform post-processing correction.
        """
        print("correct:", is_correct)
        for i in data_index_list:
            start_time = time.time()
            print("========================================================================")
            nodeTestData = trojanNodeData_creator.gateNetlistDataset(i)
            print(nodeTestData)
            primLabel, predRecord, Info, score = self.detect(model, nodeTestData)
            end_time = time.time()
            print(Info)
            run_time = (end_time - start_time) / len(nodeTestData)
            print(f'Average detection time: {run_time}')


# ==============================================================================
# Part 10: Backward-Compatible Interfaces
# ==============================================================================

def single_train(args, is_batch: bool = True):
    """Single complete training pipeline (backward-compatible, delegates to Trainer class).

    Args:
        args: Command-line argument object (contains seed, device, hidden, epoch, etc.).
        is_batch: Whether to use batch loading.
    """
    config = HyperparameterConfig(
        seed=args.seed,
        initial_hidden=args.hidden,
        encoder_layer=args.encoder_layer,
        transformer_layer=args.transformer_layer,
        transformer_head=args.transformer_head,
        dim_feedforward=args.dim_feedforward,
        epoch=args.epoch,
    )
    trainer = Trainer(config=config, device=args.device,
                      model_basePath=args.model_basePath, base_file=args.base_file)
    trainer.train(is_train=args.is_train, is_batch=is_batch)


def start_train(train_model, train_loader, epoch, local_rank=None):
    """Single epoch training (backward-compatible interface).

    Args:
        train_model: Training model.
        train_loader: Training data loader.
        epoch: Current training epoch.
        local_rank: Device number.

    Returns:
        Average training loss.
    """
    cfg = default_config
    lr_init = cfg.lr_init
    lr_final = cfg.lr
    n = cfg.epoch - 1
    decay_rate = ((lr_init / lr_final) ** 2 - 1) / n
    lr = lr_init / np.sqrt(1 + decay_rate * epoch)

    optimizer = torch.optim.Adam(train_model.parameters(), lr=lr, weight_decay=cfg.weight_decay)
    criterion = torch.nn.CrossEntropyLoss().to(local_rank)
    edge_criterion1 = torch.nn.CrossEntropyLoss().to(local_rank)
    edge_criterion2 = torch.nn.CrossEntropyLoss().to(local_rank)

    train_model.train()
    total_loss = 0
    for graph_data in train_loader:
        graph_data = graph_data.to(local_rank)
        out = train_model(graph_data)
        node_out, edge_out = None, None
        if len(out) == 2:
            node_out, edge_out = out
        elif len(out) == 3:
            node_out, _, edge_out = out
        else:
            node_out = out[0]

        optimizer.zero_grad()
        loss = criterion(node_out, graph_data.y)

        l1_reg = torch.tensor(0., requires_grad=True)
        for name, param in train_model.named_parameters():
            if 'weight' in name:
                l1_reg = l1_reg + torch.norm(param, 1)
        l1_reg = cfg.l1_lambda * l1_reg

        l2_reg = torch.tensor(0., requires_grad=True)
        for name, param in train_model.named_parameters():
            if 'weight' in name:
                l2_reg = l2_reg + torch.norm(param, 2) ** 2
        l2_reg = cfg.l2_lambda * l2_reg

        src, dst = graph_data.edge_index
        pred_src = node_out[src]
        pred_dst = node_out[dst]
        y_src = graph_data.y[src]
        y_dst = graph_data.y[dst]
        edge_loss = edge_criterion1(pred_src, y_src) + edge_criterion2(pred_dst, y_dst)

        loss = loss + edge_loss * cfg.edge_initial_loss + l1_reg + l2_reg
        loss.backward()
        optimizer.step()
        total_loss += loss.item()
    return total_loss / len(train_loader)


def start_evaluate(evaluate_model, evaluate_loader, local_rank=None, is_verify=True, record=None, epoch=0):
    """Model evaluation entry (backward-compatible, delegates to Evaluator class).

    Args:
        evaluate_model: Evaluation model.
        evaluate_loader: Data loader or list of loaders.
        local_rank: Device number.
        is_verify: Whether in verification mode.
        record: Record file handle.
        epoch: Current training epoch.

    Returns:
        In verify mode returns (accuracy, pred_list); comprehensive mode has no return.
    """
    evaluator = Evaluator(default_config, local_rank)
    if is_verify:
        return evaluator.evaluate(evaluate_model, evaluate_loader)
    else:
        evaluator.evaluate_dataset(evaluate_model, evaluate_loader, record=record, epoch=epoch)


def trojan_detector(test_model, dataset, is_correct: bool = True, local_rank=5) -> tuple:
    """Trojan detector (backward-compatible, delegates to Tester class).

    Args:
        test_model: Test model.
        dataset: PyG dataset.
        is_correct: Whether to perform correction.
        local_rank: Device number.

    Returns:
        (nodePrimDir, predRecordDir, resultInfo, evaluateScore)
    """
    tester = Tester(default_config, local_rank)
    return tester.detect(test_model, dataset, is_correct)


def start_test(test_model, data_list, local_rank=0, is_correct=False):
    """Batch test entry (backward-compatible, delegates to Tester class).

    Args:
        test_model: Test model.
        data_list: List of dataset indices.
        local_rank: Device number.
        is_correct: Whether to perform post-processing correction.
    """
    tester = Tester(default_config, local_rank)
    tester.run(test_model, data_list, is_correct)


# ==============================================================================
# Part 11: Auxiliary Utility Functions and Classes
# ==============================================================================

def recordDir(base: str) -> tuple:
    """Create date-organized record directory and return current timestamp.

    Args:
        base: Base path.

    Returns:
        (new_path, now_time): New directory path and current time string.
    """
    date = datetime.date.today()
    print(date)
    new_path = base + str(date) + "/"
    if not os.path.exists(new_path):
        os.mkdir(new_path)
    tz = pytz.timezone('Asia/Shanghai')
    now_time = datetime.datetime.now(tz).strftime('%Hh-%Mm-%Ss')
    return new_path, now_time


def cross_evaluate(node_result, edge_result, edge_hash):
    """Map edge classification results back to node classification results.

    Args:
        node_result: Node prediction result list.
        edge_result: Edge prediction result list.
        edge_hash: Edge index hash dictionary.

    Returns:
        Cross-evaluated node classification list.
    """
    cross_node_result = [0 for _ in range(len(node_result))]
    for i in range(len(edge_result)):
        edge = edge_hash[0][i]
        start, end = map(int, edge.split('_'))
        if edge_result[i] == 1:
            cross_node_result[start] = 1
            cross_node_result[end] = 1
    return cross_node_result


def manual_intervention(pred_list, edge_input: dict, edge_output: dict):
    """Expert knowledge-based post-processing: if all neighbors of a Trojan-predicted node are non-Trojan, correct to normal.

    Args:
        pred_list: Node prediction result list.
        edge_input: Dict mapping each node to all source nodes of edges pointing to it.
        edge_output: Dict mapping each node to all destination nodes of edges from it.

    Returns:
        Corrected prediction result Tensor.
    """
    pred_tensor = torch.tensor(pred_list)
    trojan_pred = torch.nonzero(pred_tensor).squeeze()
    for i in range(len(trojan_pred)):
        left = edge_input[trojan_pred[i]]
        right = edge_output[trojan_pred[i]]
        left = torch.tensor(left)
        right = torch.tensor(right)
        if sum(pred_tensor[left]) == 0 and sum(pred_tensor[right]) == 0:
            pred_tensor[trojan_pred[i]] = 0
    return pred_tensor


def find_common_successor(edge_index, candidate_nodes, max_distance=3):
    """Find common successors of candidate nodes and filter false positives.

    Args:
        edge_index: Directed graph adjacency matrix [2, E].
        candidate_nodes: List of nodes initially classified as 1.
        max_distance: Maximum allowed structural distance.

    Returns:
        Filtered node classification list.
    """
    import networkx as nx

    G = nx.DiGraph()
    edges = list(zip(edge_index[0].tolist(), edge_index[1].tolist()))
    G.add_edges_from(edges)

    if not candidate_nodes:
        return None, []

    current_nodes = set(candidate_nodes)
    merge_result = {}
    successor = {}
    for i in range(max_distance):
        next_node = set()
        for node in current_nodes:
            if node not in successor:
                successor[node] = {node}
                successor[node].update(set(G.successors(node)))
        for key, value in successor.items():
            for k, v in successor.items():
                if k == key:
                    continue
                common = v & value
                if common:
                    next_node = next_node - value
                    next_node = next_node - v
                    next_node.update(common)
                    for c in common:
                        if c not in merge_result:
                            merge_result[c] = {key, k}
                        else:
                            merge_result[c].add(k)
                            merge_result[c].add(key)
                else:
                    next_node.update(value)
                    next_node.update(v)
        current_nodes = next_node

    max_key = max(merge_result, key=lambda k: len(merge_result[k]))
    merge_set = merge_result[max_key]
    is_change = True
    while is_change:
        merge_list = list(merge_set)
        for value in merge_list:
            if value in merge_result.keys():
                merge_set.update(merge_result[value])
        if len(merge_set) == len(merge_list):
            is_change = False
    pred = [0 for _ in range(len(G.nodes))]
    for value in merge_set:
        pred[value] = 1
    return pred


class CircuitGraphVisualizer:
    """Circuit netlist directed graph node classification visualization tool.

    Args:
        edge_index: Sparse adjacency matrix [2, E].
        node_classes: Node ID to classification result mapping.
        node_name: Node name list.
        node_labels: Node ID to display label mapping (optional).
        class_labels: Class ID to class name mapping (optional).
        graph_name: Graph name.
    """

    def __init__(self, edge_index, node_classes: Dict[int, int], node_name: List,
                 node_labels=None, class_labels=None, graph_name: str = "CircuitGraph"):
        self.edge_index = self._convert_edge_index(edge_index)
        self.node_classes = node_classes
        self.node_name = node_name
        self.node_labels = node_labels or {}
        self.class_labels = {"0_0": "normal", "1_1": "rnt", "0_1": "FP", "1_0": "FN"}
        self.graph_name = graph_name
        self.graph = None

    def _convert_edge_index(self, edge_index):
        """Convert edge_index to numpy array."""
        if isinstance(edge_index, torch.Tensor):
            return edge_index.cpu().numpy()
        return edge_index

    def _initialize_graph(self):
        """Initialize GraphViz graph object."""
        self.graph = graphviz.Digraph(name=self.graph_name, format='pdf')
        self.graph.attr(size='50,100', dpi='300', concentrate='false', overlap='false')
        self.graph.attr('node', shape='box', style='filled', fontname='SimHei')

    def _add_nodes(self):
        """Add nodes to graph, setting colors based on classification results."""
        for node_id, class_id in self.node_classes.items():
            fillcolor, fontcolor, style, width = 'lightgray', 'black', 'filled', '0.5'
            if class_id == "1_1":
                fillcolor, fontcolor, style, width = 'red', 'white', 'filled, bold', '0.8'
            elif class_id == "0_1":
                fillcolor, fontcolor, style, width = 'darkgreen', 'white', 'filled, bold', '0.8'
            elif class_id == "1_0":
                fillcolor, fontcolor, style, width = 'black', 'white', 'filled, bold', '0.8'

            node_str_id = str(node_id)
            display_label = self.node_labels.get(node_str_id, node_str_id)
            class_name = self.node_name[node_id]
            full_label = f"{display_label}\n({class_name})"
            self.graph.node(node_str_id, label=full_label, fillcolor=fillcolor,
                            fontcolor=fontcolor, style=style, penwidth=width)

    def _add_edges(self):
        """Add edges to graph, setting styles based on endpoint classifications."""
        edge_styles = {
            (0, 0): {'color': 'gray', 'style': 'solid', 'penwidth': '1.0'},
            (0, 1): {'color': 'blue', 'style': 'dashed', 'penwidth': '1.2'},
            (1, 0): {'color': 'darkgreen', 'style': 'dotted', 'penwidth': '1.2'},
            (1, 1): {'color': 'red', 'style': 'solid', 'penwidth': '2.0'}
        }
        for i in range(self.edge_index.shape[1]):
            src_id = int(self.edge_index[0, i])
            dst_id = int(self.edge_index[1, i])
            src_class = int(self.node_classes.get(src_id, 0)[0])
            dst_class = int(self.node_classes.get(dst_id, 0)[0])
            src_class_pre = int(self.node_classes.get(src_id, 0)[2])
            dst_class_pre = int(self.node_classes.get(dst_id, 0)[2])
            edge_style = edge_styles.get((src_class, dst_class), {})
            if src_class + dst_class > 0 or src_class_pre + dst_class_pre > 0:
                self.graph.edge(str(src_id), str(dst_id),
                                color=edge_style.get('color', 'black'),
                                style=edge_style.get('style', 'solid'),
                                penwidth=str(edge_style.get('penwidth', 1.0)))

    def visualize(self, output_file: str = "circuit_graph", view: bool = True):
        """Generate and save visualization result.

        Args:
            output_file: Output file base name (without extension).
            view: Whether to automatically open the generated image.

        Returns:
            Generated GraphViz graph object.
        """
        self._initialize_graph()
        self._add_nodes()
        self._add_edges()
        try:
            output_path = os.path.splitext(output_file)[0]
            self.graph.render(output_path, cleanup=True, view=view)
            print(f"Visualization saved: {output_path}.svg")
        except Exception as e:
            print(f"Error saving image: {e}")
        return self.graph


# ==============================================================================
# Part 12: Main Entry Point
# ==============================================================================

def single(train=True, path="/home/xzj/TrojanScope/result/", device=6):
    """Unified entry function: parse configuration and start training/testing pipeline.

    Args:
        train: Whether to perform training (False = load model and evaluate).
        path: Model save/load path.
        device: GPU device number.
    """
    device_obj = torch.device(f'cuda:{str(device)}')
    file_path = os.path.abspath(__file__)

    config = default_config
    args = argparse.Namespace(
        seed=config.seed,
        device=device_obj,
        is_train=train,
        base_file=os.path.basename(file_path[:-3]),
        hidden=config.initial_hidden,
        encoder_layer=config.encoder_layer,
        transformer_layer=config.transformer_layer,
        transformer_head=config.transformer_head,
        dim_feedforward=config.dim_feedforward,
        epoch=config.epoch,
        model_basePath=path,
    )
    single_train(args)


if __name__ == "__main__":
    single()
