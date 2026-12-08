"""
sota.py - SOTA comparison model implementation

This module implements State-of-the-Art baseline models for comparison with the method proposed in this paper.
The model architecture is similar to CAGNet_Trainer.py, but the hyperparameter configuration differs,
for experimental comparison to validate the superiority of the proposed method.

Model architecture:
    Uniquely defined in rnt_gnn_clean.py: FeatureExpander / EdgeFeatureUpdater /
    EdgeGuidedAttention / NodeAttention / LocalAttentionBlock / rnt_GNN.
    This file is the cleaned final architecture, bit-for-bit equivalent to the old default configuration.

Training and evaluation:
    - single_train(): main flow of single-model training
    - start_evaluate(): model evaluation entry point
    - start_train(): one training epoch
    - trojan_detector(): Trojan detector

Auxiliary functions:
    - EarlyStopping: early stopping mechanism
    - recordDir(): experiment record directory management
    - edge consistency loss / connected-subgraph loss

Dependencies:
    - util.trojanNodeData_creator: dataset construction and merging
    - Util.trojanNodeData_creator: dataset loading
"""

# ============================================================================
# Part 1: Imports and hyperparameter configuration
# ============================================================================

import os
import json
import random
import time
import argparse

import torch_geometric.nn
from torch import tensor
from torch_geometric.utils import to_undirected

from torch_geometric.loader import DataLoader
from torch_geometric.nn import (GCNConv, GATConv, SAGEConv, GATv2Conv, global_mean_pool, TAGConv, MessagePassing,
                                GINConv,
                                TopKPooling)
from dataset import trojanNodeData_creator
from scipy.sparse import csr_matrix
from torch_geometric.utils import from_scipy_sparse_matrix, add_self_loops
import torch
import math
import torch.nn.functional as F
import torch.nn as nn
import numpy as np
from torch_geometric.nn import global_max_pool, global_add_pool
# from evalution import trojan_detector, statistic_model
from torch_geometric.nn import BatchNorm, LayerNorm

# hyperparameter = {"dataset": 9, "testData": list(range(233, 252)), "epoch": 401,
#                   "initial_hidden": 128, "lr": 0.0001, "batch_size": 30,
#                   "encoder_layer": 1, "l1_lambda": 0.00000, "l2_lambda": 0.0000001,
#                   "edge_initial_loss": 0.000, "edge_final_loss": 0.0005, "ffn_dropout": 0.1,
#                   "k": 3, "dim_feedforward": 512,
#                   "transformer_layer": 8,
#                   "node_dropout": 0.2, "edge_dropout": 0.2,
#                   "transformer_head": 1, "graph_loss": 0.00, "edge_loss": 0.000}

# hyperparameter = {'dataset': 9, 'testData': list(range(233, 253)), 'epoch': 151, "seed":1234567,
#                   'initial_hidden': 64, 'lr': 0.0000001, 'batch_size': 30,
#                   'encoder_layer': 1, 'l1_lambda': 0.0000000000000000000, 'l2_lambda': 0.000001, 'edge_initial_loss': 0.0001,
#                   'ffn_dropout': 0.1, 'dim_feedforward': 2048, 'transformer_layer': 10,
#                   'node_dropout': 0.2, 'edge_dropout': 0.2, 'transformer_head': 1}
# The RS232 test-set slot is directly replaced with the trusthub version (DID292 = RS232 7 graphs + s-series 8 graphs, 15 graphs total, all infected).
#   the other 2 s38584 (T200/T300) triggers are hierarchical submodules, unsupported by the flat parser, and have been removed to data/netlists/trusthub_excluded/.
#   the old slot DID245 (DynamicHT_RS232, 11 infected + 1 benign) no longer appears in the test list; the switch TS_TEST_RS232_TRUSTHUB has been removed,
#   to reproduce the old table, change the 292 below back to 245.
testData = list(range(233, 245)) + [292] + list(range(246, 253))
hyperparameter = {'dataset': 9, 'testData': testData, 'epoch': 101, "seed":1234567,
                  'initial_hidden': 64, 'lr': 0.0001, 'batch_size': 30,
                  'encoder_layer': 1, 'l1_lambda': 0.0, 'l2_lambda': 1e-07,
                  'edge_initial_loss': 0.0, 'ffn_dropout': 0.1, 'dim_feedforward': 1024,
                  'transformer_layer': 7, 'node_dropout': 0.2,
                  'edge_dropout': 0.2, 'transformer_head': 1}

# explicit L2 penalty coefficient (originally hard-coded to 1e-7, effectively inert); if TS_L2_LAMBDA is unset, behavior is verbatim equivalent.
hyperparameter["l2_lambda"] = float(os.environ.get(
    "TS_L2_LAMBDA", hyperparameter["l2_lambda"]))

# ---- sweep knobs (overridable from CLI) ----

# === v2 switches (training and evaluation must use the same set of environment variables) ===
V2_BETA_INIT = float(os.environ.get("V2_BETA_INIT", "2.0"))   # paper setting: beta=2
V2_BETA_MIN = float(os.environ.get("V2_BETA_MIN", "1.0"))     # enforce the range constraint claimed in the comment
V2_BETA_MAX = float(os.environ.get("V2_BETA_MAX", "4.0"))
V2_FEAT = int(os.environ.get("V2_FEAT", "0"))                 # node feature enhancement
V2_VSTRUCT = int(os.environ.get("V2_VSTRUCT", "0"))           # V changed to structure-aware
V2_ATTN = int(os.environ.get("V2_ATTN", "0"))                 # attention fusion: L1 normalization replaces the third softmax
V2_HEAD = int(os.environ.get("V2_HEAD", "0"))                 # when >0, overrides transformer_head
V2_SCORE = os.environ.get("V2_SCORE", "f1")                  # f1 | rec (recall priority)
V2_W_REC = float(os.environ.get("V2_W_REC", "0.6"))          # weight of recall in rec mode
V2_PREC_FLOOR = float(os.environ.get("V2_PREC_FLOOR", "70")) # if precision falls below this value, the score is halved

# === v4 architecture single-variable experiment switches (all default to 0; triple softmax unchanged) ===
V4_KCTX    = int(os.environ.get("V4_KCTX", "0"))     # K = Linear([node || mean of incoming edges])
V4_SILU    = int(os.environ.get("V4_SILU", "0"))     # FFN ReLU -> SiLU
V4_PRELN   = int(os.environ.get("V4_PRELN", "0"))    # post-LN -> pre-LN
V4_UNSHARE = int(os.environ.get("V4_UNSHARE", "0"))  # 8 layers with independent weights (weights shared by default)
V4_RWSE    = int(os.environ.get("V4_RWSE", "0"))     # order of the multi-hop structural signature (0=off)
# === v5: identity/zero-initialized incremental component changes (triple softmax unchanged) ===
V5_GATE     = int(os.environ.get("V5_GATE", "0"))      # attention/FFN residual gating, init=1 equivalent to baseline
V5_EDGEBIAS = int(os.environ.get("V5_EDGEBIAS", "0"))  # zero-initialized additive edge bias on attention logits
V5_FFN2     = int(os.environ.get("V5_FFN2", "0"))      # enable the dead parameter ffn2, lin2 zero-initialized equivalent to baseline


def _rwse_feat(edge_index, N, K):
    """log signature of k-hop reachability mass from random walks (a scalable alternative to RWSE), O(K*E), permutation invariant.

    h_{k+1}[i] = sum_{j->i} h_k[j] / outdeg(j), i.e. (P^T)^k 1.
    Strict diag(P^k) is intractable on large graphs; here per-hop reachability mass is used as a structural fingerprint.
    """
    import torch
    src, dst = edge_index
    E = src.size(0)
    deg_out = torch.zeros(N, device=src.device).scatter_add_(
        0, src, torch.ones(E, device=src.device)).clamp(min=1.0)
    w = 1.0 / deg_out[src]
    h = torch.ones(N, device=src.device)
    cols = []
    for _ in range(K):
        h = torch.zeros(N, device=src.device).scatter_add_(0, dst, h[src] * w)
        cols.append(torch.log1p(h))
    return torch.stack(cols, dim=-1)

ACT_NAME = "leakyrelu"
CLS_DROPOUT = 0.1
FFN2_DROPOUT = 0.2



print(hyperparameter)
all_result = {}

# weights for the composite test score (exactly the same as the weights used for the summary ranking at the end of the old script)
RESULT_WEIGHTS = {
    "Precision": 0.2,
    "TPR": 0.2,
    "FPR": 0.25,
    "F1_score": 0.3,
    "GDR": 0.05,
}


def composite_score(result):
    """Convert the macro-average metrics from one evaluation into a single composite score (higher is better).

    The formula follows the weighted sum at the end of the old script:
        Precision*0.2 + TPR*0.2 + (1-FPR)*0.25 + F1*0.3 + GDR*0.05
    "save by test composite score during training" and "summary ranking after training" share this definition,
    avoiding inconsistency from two separate sets of weights.
    """
    if not result:
        return -1.0
    return (result.get("Precision", 0.0) * RESULT_WEIGHTS["Precision"]
            + result.get("TPR", 0.0) * RESULT_WEIGHTS["TPR"]
            + (1.0 - result.get("FPR", 0.0)) * RESULT_WEIGHTS["FPR"]
            + result.get("F1_score", 0.0) * RESULT_WEIGHTS["F1_score"]
            + result.get("GDR", 0.0) * RESULT_WEIGHTS["GDR"])


# ============================================================================
# Part 2: Statistical evaluation utility functions
# ============================================================================

def statistic_model(pred_list, label_list, file=""):
    trojan_count = sum(label_list)  # number of Trojan gates
    circuit_size = len(label_list)  # total number of circuit nodes
    normal_count = circuit_size - trojan_count
    success_list, fail_list, miss_list = [], [], []
    positive_normal = 0
    # Count correctly predicted, incorrectly predicted, and missed nodes in the prediction results
    for p in range(len(pred_list)):
        if pred_list[p] == label_list[p] and label_list[p] == 1:
            success_list.append(p)  # the predicted label equals the original label and is 1
        elif pred_list[p] == label_list[p] and label_list[p] == 0:
            positive_normal += 1
        else:
            # the predicted label differs from the original label
            if pred_list[p] == 1:  # prediction is 1, so a benign node is misclassified as a Trojan node: failure
                fail_list.append(p)
            elif label_list[p] == 1:  # prediction is 0, so a Trojan node is identified as benign: miss
                miss_list.append(p)
    # success_count, fail_count, miss_count, = len(success_list), len(fail_list), len(miss_list)
    statistic_result = {"success_forecast": success_list, "is_trojan": trojan_count > 0,
                        "fail_forecast": fail_list, "miss_forecast": miss_list,
                        "trojan_count": trojan_count, "circuit_size": (circuit_size - trojan_count)}

    circuit_size = len(label_list)
    if trojan_count > 0:
        success_accuracy = float(len(success_list) / circuit_size)
        miss_accuracy = float(len(miss_list) / trojan_count)
        fail_accuracy = float(len(fail_list) / circuit_size)
        error_pred = float(len(fail_list) / (sum(pred_list) + 1))  # prediction error: the proportion of falsely predicted hardware-Trojan nodes among all predicted hardware-Trojan nodes
        pred_accuracy = float(sum(pred_list) / circuit_size)
        forecast = sum(pred_list)
        fail_count = len(fail_list)
        miss_count = len(miss_list)
        resultStr = (
            f"total nodes: {len(label_list)}, Trojan nodes: {trojan_count}, detected Trojans: {forecast}, detection rate: {success_accuracy:.4f}, misses: {miss_count},"
            f"miss rate: {miss_accuracy:.4f},"
            f"false positives: {fail_count}, false-positive rate: {fail_accuracy}, prediction probability: {pred_accuracy}, prediction error: {error_pred}")
        # print(statistic_result["file"], resultStr)
        statistic_result["result_info"] = resultStr
        statistic_result["miss_accuracy"] = miss_accuracy
        statistic_result["fail_accuracy"] = fail_accuracy
        statistic_result["error_pred"] = error_pred
        TP = len(success_list)
        TN = positive_normal
        FN = len(miss_list)
        FP = len(fail_list)
        # print(TP + TN + FN + FP, circuit_size)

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
        # Node-level standard F1 = 2TP / (2TP + FP + FN), consistent with the definition in sota_eval_align.py.
        # The old form was 2*(node_accuracy*node_precision)/(node_accuracy+node_precision),
        # which mistook recall for accuracy: with TPR only 0.5, accuracy was still on the order of 0.99,
        # so the log showed F1=0.84 while the standard F1 was only 0.61. This has been corrected here.
        f1_denominator = 2 * TP + FP + FN
        statistic_result["f1_score"] = (2.0 * TP / f1_denominator) if f1_denominator > 0 else 0.0
    else:
        accuracy = float(len(fail_list) / circuit_size)
        error = len(fail_list)
        resultStr = f"total nodes: {circuit_size}, nodes falsely detected as Trojan circuit: {error}, false-detection rate on benign circuits: {accuracy:.4f}"
        # print(resultStr)
        TN = positive_normal
        FP = len(fail_list)
        statistic_result["result_info"] = resultStr
        statistic_result["miss_accuracy"] = 0.0
        statistic_result["fail_accuracy"] = accuracy
        statistic_result["error_pred"] = 1.0
        statistic_result["TPR"] = 1.0 - accuracy
        statistic_result["TNR"] = float(TN / (TN + FP))  #
        statistic_result["FPR"] = 1.0 - statistic_result["TPR"]
        statistic_result["ODR"] = 1.0 - statistic_result["TNR"]
        statistic_result["node_accuracy"] = float(positive_normal / circuit_size)
        statistic_result["node_precision"] = 0.0
        statistic_result["recall"] = statistic_result["TPR"] / (statistic_result["TPR"] + 1 - statistic_result["TNR"])
        # F1 - score = 2 * (accuracy * precision) / (accuracy + precision)
        statistic_result["f1_score"] = 0.0
    # success_forecast: set of successfully predicted Trojan-gate nodes
    # fail_forecast: set of benign nodes falsely identified as Trojan nodes
    # miss_forecast: set of Trojan nodes mistaken for benign nodes
    # is_trojan: boolean indicating whether the current circuit is a Trojan circuit
    return statistic_result


def trojan_detector(test_model, dataset, is_correct=True, local_rank=5):
    predRecordDir = {}
    nodePrimDir = {}
    # test_model = test_model.to(local_rank)
    true_positive, true_negative, false_positive, false_negative = 0, 0, 0, 0
    fail_accuracy, miss_accuracy, error_accuracy = 0, 0, 0
    all_node = 0
    evaluation = {
        "TPR": 0.0,
        "TNR": 0.0,
        "ODR": 0.0,
        "FPR": 0.0,
        "node_accuracy": 0.0,
        "node_precision": 0.0,
        "recall": 0.0,
        "f1_score": 0.0,
        "all_node": 0,
        "all_trojan": 0,
        "normal_count": 0,
        "infected_count": 0,
        "GDR": 0
    }

    def forcast(seg_data):
        file = seg_data.file
        file = file[file.find("trojan_netlist", 1) - 1:]
        test_model.eval()
        result = test_model(seg_data)  # Forward pass to get the logits
        out, graph_out, edge_out, = None, None, None
        if len(result) > 1:
            out, graph_out, edge_out = result
        else:
            out = result[0]
        pred_result = out.argmax(dim=1).tolist()
        result = statistic_model(pred_result, seg_data.y, file)
        # success_forecast: set of successfully predicted Trojan-gate nodes
        # fail_forecast: set of benign nodes falsely identified as Trojan nodes
        # miss_forecast: set of Trojan nodes mistaken for benign nodes
        # is_trojan: boolean indicating whether the current circuit is a Trojan circuit
        # file: filename of the current circuit
        # prediction_result: model prediction for the current circuit
        nodePrimDir[file] = seg_data.y.tolist()
        result["file"] = file.split("/")[-1]
        result["prediction_result"] = pred_result
        # print(pred_result)
        return result

    for i in range(len(dataset)):
        # One could consider splitting large graphs into smaller ones here
        data = dataset[i]
        data = data.to(local_rank)

        statistic_result = forcast(data)
        print(statistic_result["file"], statistic_result["result_info"])
        # success_forecast: set of successfully predicted Trojan-gate nodes
        # fail_forecast: set of benign nodes falsely identified as Trojan nodes
        # miss_forecast: set of Trojan nodes mistaken for benign nodes
        # is_trojan: boolean indicating whether the current circuit is a Trojan circuit
        # file: filename of the current circuit
        # prediction_result: model prediction for the current circuit

        pred_accuracy = sum(statistic_result["prediction_result"]) / len(statistic_result["prediction_result"])
        threshold = 0.00000
        if statistic_result["is_trojan"]:
            evaluation["infected_count"] += 1
            # The current circuit is a hardware Trojan circuit
            if pred_accuracy > threshold:
                true_positive += 1
            else:
                false_negative += 1
            if statistic_result["node_precision"] != 0:  # if no Trojan node is detected, FD+1
                evaluation["GDR"] += 1
        else:
            # The current circuit is benign
            evaluation["normal_count"] += 1
            if statistic_result["TNR"] == 1.0:  # if any Trojan node is detected, GDR+1
                evaluation["GDR"] += 1
            if pred_accuracy <= threshold:
                true_negative += 1
            else:
                false_positive += 1

        predRecordDir[statistic_result["file"]] = statistic_result["prediction_result"]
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
        # print(
        #     f'TPR:{statistic_result["TPR"]},TNR:{statistic_result["TNR"]},node_accuracy:{statistic_result["node_accuracy"]},node_precision:{statistic_result["node_precision"]}')
        # print("-----------------------------------------------------------------------")
    TPR, TNR, FPR, FNR = 0, 0, 0, 0
    m = true_negative + true_positive + false_negative + false_positive
    if true_positive + false_negative != 0:
        TPR = float(true_positive / (true_positive + false_negative))  # true positive rate, recall
    if true_negative + false_positive != 0:
        TNR = float(true_negative / (true_negative + false_positive))  # true positive rate, recall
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
        precision = float(true_positive / (true_positive + false_positive))  # precision
    if precision + accuracy == 0:
        F1_score = 0
    else:
        F1_score = 2 * (precision * accuracy) / (precision + accuracy)
    evaluateScore = (1 - fail_accuracy) * (TPR + TNR) / (
            1 + FPR + abs(TNR - TPR) / (TNR + TPR + 1))  # both TPR and TNR should be as high as possible, and their gap should not be too large
    print("average node count:", evaluation["all_node"] // len(dataset))
    print("average Trojan node count:", evaluation["all_trojan"] // (evaluation["infected_count"] + 1e-9))

    # if evaluation["normal_count"] != 0:
    #     evaluation["TPR"] = evaluation["TPR"] / evaluation["normal_count"]
    # if evaluation["infected_count"] != 0:
    #     evaluation["FDR"] = evaluation["FDR"] / evaluation["infected_count"]

    resultInfo = f"\nTPR: {TPR}\nTNR: {TNR}\nFPR: {FPR}\nFNR: {FNR}\nprecision: {precision}\naccuracy: {accuracy}\nbalanced score: {F1_score}\nmean false-positive rate: {fail_accuracy}\nmean miss rate: {miss_accuracy}\nmean prediction error: {error_accuracy}"
    print("average node classification results:")
    for key, value in evaluation.items():
        if key != "TPR" or key != "FDR":
            print(f'{key}:{float(value / len(dataset))}')
        else:
            print(f'{key}:{value}')
    return nodePrimDir, predRecordDir, resultInfo, evaluateScore


# Average_Best_Result = {
#     "epoch": 0.0,
#     "TPR": 0.0,
#     "FPR": 0.0,
#     "Precision": 0.0,
#     "F1_score": 0.0,
#     "GDR": 0.0,
# }


# ============================================================================
# Part 3: GNN model architecture definitions
# ============================================================================

# ============================================================================
# Architecture definitions have been moved to rnt_gnn_clean.py (cleaned version, bit-for-bit equivalent to the old default configuration)
# This file retains only training, evaluation, and data-splitting logic.
# ============================================================================
_TS_ARCH = os.environ.get("TS_ARCH", "clean")
_MULTI_K = 0
if _TS_ARCH == "exp":
    from core.rnt_gnn_exp import rnt_GNN
    from core.rnt_gnn_exp import EXP_CLS_MULTI as _MULTI_K
    if _MULTI_K:
        print("[multi] EXP_CLS_MULTI=%d multi-classifier readout enabled (equal-weight CE across heads)" % _MULTI_K, flush=True)
elif _TS_ARCH.startswith("bl_"):
    # Six generic aggregation-operator baselines: the input side is verbatim identical to CAG-Net,
    # only the operator stack is replaced. See core/rnt_gnn_bl.py.
    from core.rnt_gnn_bl import build as _bl_build
    rnt_GNN = _bl_build(_TS_ARCH[3:])
else:
    from core.rnt_gnn_clean import rnt_GNN

from torch_scatter import scatter_mean, scatter_max, scatter_min


BAL = False        # per-graph equal-weight loss
# === High-precision training switches (train_sota_hp) ===
DIFF_K = 0          # number of neighborhood max-diffusion steps after the output layer (0=off)
DIFF_A = 0.5        # diffusion strength s <- (1-a)s + a*max_nb(s)
CMREG_W = 0.0       # anti-common-mode regularization weight (0=off)
CMREG_TAU = 0.5     # only penalize benign nodes whose neighborhood maximum exceeds this threshold
BEN_VAL_FRAC = 0.40   # fraction of benign graphs placed in the validation set
HP_FPR = 0.05       # benign FPR target used for model selection (%)
HP_KMIN = 4         # minimum connected-component size for cluster-level decisions
HP_PROP_A = 0.7     # propagation strength during scoring (used when the model has no built-in diffusion)
HP_PROP_R = 4       # number of propagation rounds during scoring

PAUC_A = 0.0       # weight of the hard-negative term
STD_MODE = "log"   # log | sqrt | raw
HET = "none"       # none | cv | frac | diff
V3_RANK_W = float(os.environ.get("V3_RANK_W", "0.0"))   # in-graph pairwise ranking loss weight
V3_RANK_N = int(os.environ.get("V3_RANK_N", "2048"))     # number of sampled pairs per step
V3_FP_W = float(os.environ.get("V3_FP_W", "0.0"))        # penalty weight for high-scoring benign nodes within a graph
V3_FP_TOPF = float(os.environ.get("V3_FP_TOPF", "0.05")) # only penalize the top-f fraction of highest-scoring nodes
COST_FP = 1.0      # false-positive (FP) cost; Bayesian decision threshold tau* = COST_FP/(COST_FP+COST_FN)
COST_FN = 1.0      # false-negative (FN) cost
NCEIL = 0.0        # penalty weight for the upper bound on negative-sample scores (0=off)
NCEIL_TAU = 0.95   # upper-bound threshold: penalize negative samples only when p>tau
NCEIL_TOPF = 0.001 # only take the top-f fraction of highest-scoring negative samples per batch for penalty
V3_ISO_W = float(os.environ.get("V3_ISO_W", "0.0"))   # isolated-spike penalty weight
V3_ISO_NEGONLY = int(os.environ.get("V3_ISO_NEGONLY", "0"))  # 1=penalize negative nodes only


class EarlyStopping:
    """Early stopping + a watchdog that "saves checkpoints at the best validation loss".

    Two differences from the old implementation:
      1. in the old implementation, torch.save in save_checkpoint() was commented out, so even after training finished
         no weight file was left on disk; here saving is restored.
      2. the old implementation wrote the epoch into the filename every round, so 100 epochs produced 100 copies of ~15MB each.
         Here a fixed filename is used: overwrite only when the validation loss reaches a new low, so only one copy ever exists on disk.
    """

    def __init__(self, patience=10, verbose=False, epoch=0, delta=0, save_path=None):
        """
        Args:
            patience (int): number of epochs without improvement before stopping training
            verbose (bool): if True, print a message whenever the validation loss improves
            delta (float): minimum change in the monitored quantity required to count as an improvement
            save_path (str): fixed path for the best-validation-loss checkpoint (None means no disk write)
        """
        self.patience = patience
        self.verbose = verbose
        self.counter = 0
        self.best_score = None
        self.early_stop = False
        self.val_loss_min = np.Inf
        self.delta = delta
        self.epoch = epoch
        self.save_path = save_path

    def __call__(self, val_loss, model, path=None):
        path = path if path is not None else self.save_path
        score = -val_loss
        if self.best_score is None:
            self.best_score = score
            self.save_checkpoint(val_loss, model, path)
        elif score < self.best_score + self.delta:
            self.counter += 1
            if self.verbose:
                print(f'early-stopping counter: {self.counter} / {self.patience}')
            if self.counter >= self.patience:
                self.early_stop = True
        else:
            self.best_score = score
            self.save_checkpoint(val_loss, model, path)
            self.counter = 0

    def save_checkpoint(self, val_loss, model, path):
        """Overwrite-save when the validation loss reaches a new low (fixed path, no accumulating copies)"""
        if path is None:
            self.val_loss_min = val_loss
            return
        torch.save(model.state_dict(), path)
        if self.verbose:
            print(f'validation loss decreased ({self.val_loss_min:.6f} --> {val_loss:.6f}), overwritten and saved {os.path.basename(path)}')
        self.val_loss_min = val_loss


# ============================================================================
# Part 5: Evaluation and testing flow
# ============================================================================

def recordDir(base):
    import datetime
    import pytz
    import os
    date = datetime.date.today()
    print(date)
    new_path = base + str(date) + "/"
    # At concurrent startup there is a TOCTOU race between exists()/mkdir(): multiple processes see the path as missing at once,
    # one succeeds in creating it, the rest raise FileExistsError and crash the whole training. Use idempotent creation.
    os.makedirs(new_path, exist_ok=True)
    # Select the timezone and create a timezone object: Shanghai timezone
    tz = pytz.timezone('Asia/Shanghai')
    now_time = datetime.datetime.now(tz).strftime('%Hh-%Mm-%Ss')
    return new_path, now_time


# def calculateMetric(statistic_result):
#     predRecordDir = {}
#     nodePrimDir = {}
#     # test_model = test_model.to(local_rank)
#     true_positive, true_negative, false_positive, false_negative = 0, 0, 0, 0
#     fail_accuracy, miss_accuracy, error_accuracy = 0, 0, 0
#     all_node = 0
#     evaluation = {
#         "TPR": 0.0,
#         "TNR": 0.0,
#         "ODR": 0.0,
#         "FPR": 0.0,
#         "node_accuracy": 0.0,
#         "node_precision": 0.0,
#         "recall": 0.0,
#         "f1_score": 0.0,
#         "all_node": 0,
#         "all_trojan": 0,
#         "normal_count": 0,
#         "infected_count": 0,
#         "GDR": 0
#     }
#     pred_accuracy = sum(statistic_result["prediction_result"]) / len(statistic_result["prediction_result"])
#     threshold = 0.00000
#     if statistic_result["is_trojan"]:
#         evaluation["infected_count"] += 1
#         # The current circuit is a hardware Trojan circuit
#         if pred_accuracy > threshold:
#             true_positive += 1
#         else:
#             false_negative += 1
#         if statistic_result["node_precision"] != 0:  # if no Trojan node is detected, FD+1
#             evaluation["GDR"] += 1
#     else:
#         # The current circuit is benign
#         evaluation["normal_count"] += 1
#         if statistic_result["TNR"] == 1.0:  # if any Trojan node is detected, GDR+1
#             evaluation["GDR"] += 1
#         if pred_accuracy <= threshold:
#             true_negative += 1
#         else:
#             false_positive += 1
#
#     predRecordDir[statistic_result["file"]] = statistic_result["prediction_result"]
#     fail_accuracy += statistic_result["fail_accuracy"]
#     miss_accuracy += statistic_result["miss_accuracy"]
#     error_accuracy += statistic_result["error_pred"]
#     evaluation["all_node"] += statistic_result["circuit_size"]
#     evaluation["TNR"] += statistic_result["TNR"]
#     evaluation["TPR"] += statistic_result["TPR"]
#     evaluation["ODR"] += statistic_result["ODR"]
#     evaluation["FPR"] += statistic_result["FPR"]
#     evaluation["node_accuracy"] += statistic_result["node_accuracy"]
#     evaluation["node_precision"] += statistic_result["node_precision"]
#     evaluation["recall"] += statistic_result["recall"]
#     evaluation["f1_score"] += statistic_result["f1_score"]
#     evaluation["all_trojan"] += statistic_result["trojan_count"]


def cross_evaluate(node_result, edge_result, edge_hash):
    # print(len(edge_result),)
    cross_node_result = [0 for _ in range(len(node_result))]
    for i in range(len(edge_result)):
        edge = edge_hash[0][i]
        # print(edge)
        start, end = map(int, edge.split('_'))
        # print(indexHashGate[start], label[start], indexHashGate[end], label[end])
        # cross_node_result[start] = node_result[start] * edge_result[i]
        if edge_result[i] == 1:
            cross_node_result[start] = 1
            cross_node_result[end] = 1
    return cross_node_result


def summarize_datasets(all_evaluation):
    """Aggregate per-dataset results into one set of macro-average metrics and write a concise summary.

    - Trojan sets (all except normal_*, including Attrition_*): TPR / FPR / Precision / F1 / GDR are averaged across datasets;
    - Pure benign sets (normal_*): only FPR and GDR matter.

    Note: the old implementation bucketed with `if "HT" in key`, which matched only 8 TC + 4 TS,
    and 5 `Attrition_*` were missed into the benign bucket (this is why HT_num=12 had to be hard-coded historically).
    The reference baseline in this repository (sota_eval_align.py) computes the macro average over 17 Trojan sets containing positive samples,
    so this is changed to "anything not normal_ is a Trojan set", keeping the two definitions consistent.
    """
    groups = {"HT": {}, "normal": {}}
    for name, ev in all_evaluation.items():
        groups["normal" if name.startswith("normal_") else "HT"][name] = ev

    def _mean(bucket, field):
        if not bucket:
            return 0.0
        return sum(ev[field] for ev in bucket.values()) / len(bucket)

    ht, normal = groups["HT"], groups["normal"]
    summary = {
        "epoch": 0,
        "TPR": _mean(ht, "TPR"),
        "FPR": _mean(ht, "FPR"),
        "Precision": _mean(ht, "node_precision"),
        "F1_score": _mean(ht, "f1_score"),
        "GDR": _mean(ht, "GDR"),
        "normal_FPR": _mean(normal, "FPR"),
        "normal_GDR": _mean(normal, "GDR"),
        "n_HT": len(ht),
        "n_normal": len(normal),
    }
    print("[macro average] %d Trojan sets / %d benign sets -> TPR=%.4f FPR=%.2e Prec=%.4f F1=%.4f GDR=%.4f"
          % (summary["n_HT"], summary["n_normal"], summary["TPR"], summary["FPR"],
             summary["Precision"], summary["F1_score"], summary["GDR"]))
    return summary


@torch.no_grad()
def start_evaluate(evaluate_model, evaluate_loader, local_rank=None, is_verify=True, record=None, epoch=0, return_detail=False):
    evaluate_model.eval()
    correct = 0  # number of correctly predicted graphs
    allnode = 0
    pred_list = []
    if is_verify:
        for graph_data in evaluate_loader:
            graph_data = graph_data.to(local_rank)
            node_out, text_out, edge_out = None, None, None
            out = evaluate_model(graph_data)

            # out, graph_out, edge_out = train_model(graph_data)
            # out = cluster(out)
            if len(out) == 2:
                node_out, edge_out = out
            elif len(out) == 3:
                node_out, text_out, edge_out = out
                # text_pred = text_out.argmax(dim=1)  #
                # text_statistic_result = statistic_model(text_pred.tolist(), graph_data.y.tolist())
                # print("*****text:", text_statistic_result["result_info"])
                # text_node_out = node_out + text_out  #
                # text_node_pred = text_node_out.argmax(dim=1)
                # text_node_statistic_result = statistic_model(text_node_pred.tolist(), graph_data.y.tolist())
                # print("*****text+node:", text_node_statistic_result["result_info"])
                edge_pred = edge_out.argmax(dim=1)
                edge_result = statistic_model(edge_pred.tolist(), graph_data.edge_y.tolist())
                print("======================================================================\nedge:",
                      edge_result["result_info"])
            else:
                node_out = out[0]
            # out, graph_out, edge_out = evaluate_model(graph_data)  # model output
            pred = node_out.argmax(dim=1)  #
            # node_out = evaluate_model(graph_data)
            # pred = torch.sigmoid(node_out)
            # threshold = 0.7
            # pred = torch.where(pred[:, 1] > threshold, 1, 0)
            # print(pred)
            # pred = pred.argmax(dim=1)

            statistic_result = statistic_model(pred.tolist(), graph_data.y.tolist())
            print("*****node:", statistic_result["result_info"])

            # cat_pred = cat_result_out.argmax(dim=1)  #
            # cat_statistic_result = statistic_model(cat_pred.tolist(), graph_data.y.tolist())
            # print("*****cat(text-node):", cat_statistic_result["result_info"])

            correct += pred.eq(graph_data.y).sum()
            allnode += len(graph_data.y)
            pred_list.append([p for p, x in enumerate(pred.tolist()) if x == 1])
        return correct / allnode, pred_list  # return accuracy
    else:
        all_evaluation = {}
        index = 0
        dataset_index = {
            0: "HT_TC_c2670",
            1: "HT_TC_c3540",
            2: "HT_TC_c5315",
            3: "HT_TC_c6288",
            4: "HT_TC_s13207",
            5: "HT_TC_s1423",
            6: "HT_TC_s15850",
            7: "HT_TC_s35932",
            8: "HT_TS_s13207",
            9: "HT_TS_s1423",
            10: "HT_TS_s15850",
            11: "HT_TS_s35932",
            12: "HT_RS232",
            13: "Attrition_s15850",
            14: "Attrition_s13207",
            15: "Attrition_c6288",
            16: "Attrition_c7552",
            17: "Attrition_aes",
            18: "normal_ISCAS_IWLS_dc",
            19: "normal_EFPL_dc", }
        for loader in evaluate_loader:
            print(loader)
            predRecordDir = {}
            nodePrimDir = {}
            # test_model = test_model.to(local_rank)
            true_positive, true_negative, false_positive, false_negative = 0, 0, 0, 0
            fail_accuracy, miss_accuracy, error_accuracy = 0, 0, 0
            miss_count,failed_count = 0,0
            all_node = 0
            evaluation = {
                "TPR": 0.0,
                "TNR": 0.0,
                "ODR": 0.0,
                "FPR": 0.0,
                "node_accuracy": 0.0,
                "node_precision": 0.0,
                "recall": 0.0,
                "f1_score": 0.0,
                "all_node": 0,
                "all_trojan": 0,
                "normal_count": 0,
                "infected_count": 0,
                "miss_count": 0,
                "failed_count": 0,
                "GDR": 0
            }
            start_time = time.time()
            for graph_data in loader:
                # print(graph_data)
                graph_data = graph_data.to(local_rank)
                node_out, text_out, edge_out = None, None, None
                out = evaluate_model(graph_data)
                indexHashGate = graph_data.indexHashGate[0]
                switchFreq = graph_data.switchFreq.tolist()
                # print(switchFreq)
                # out, graph_out, edge_out = train_model(graph_data)
                # out = cluster(out)
                y = graph_data.y.tolist()
                if len(out) == 2:
                    node_out, edge_out = out
                elif len(out) == 3:
                    node_out, text_out, edge_out = out
                    edge_pred = edge_out.argmax(dim=1)
                    edge_result = statistic_model(edge_pred, graph_data.edge_y.tolist())
                else:
                    node_out = out[0]
                file = graph_data.file[0]
                pred = node_out.argmax(dim=1)  #

                candidate_nodes = torch.nonzero(pred, as_tuple=True)[0]
                pred_list = pred.tolist()
                current_circuit = file.split("/")[-1]
                # target = "s13207_T213"
                # gate = graph_data.indexHashGate[0]
                # if target in current_circuit:
                #     node_class = {i: f'{y[i]}_{pred_list[i]}' for i in range(len(pred_list))}
                #     visualizer = CircuitGraphVisualizer(edge_index=graph_data.edge_index, node_classes=node_class,
                #                                         node_name=gate,
                #                                         graph_name="circuit netlist classification result")
                #     visualizer.visualize(output_file="./circuit_classification_result_" + target, view=False)
                statistic_result = statistic_model(pred_list, graph_data.y.tolist())
                # print("===========================================================")
                if sum(pred_list) > 0:
                    print("*****node:", current_circuit, statistic_result["result_info"])
                # if len(candidate_nodes) > 1:
                #     # find_common_successor(edge_index, candidate_nodes, max_distance)
                #     pred_list_pro = find_common_successor(graph_data.edge_index,
                #                                           candidate_nodes.tolist(), max_distance=5)
                #     statistic_result_pro = statistic_model(pred_list_pro, graph_data.y.tolist())
                #     print("#####node:", file.split("/")[-1], statistic_result_pro["result_info"])
                if record:
                    record.write(f'{file.split("/")[-1]}:{statistic_result["result_info"]}\n')

                statistic_result["file"] = file.split("/")[-1]
                statistic_result["prediction_result"] = pred
                # print(len(indexHashGate), len(switchFreq), len(pred_list))
                # for i in range(len(pred_list)):
                #     if pred_list[i] == 1:
                #         print(f'{indexHashGate[i]}:{i}', end=" ")
                # print()

                pred_accuracy = sum(statistic_result["prediction_result"]) / len(statistic_result["prediction_result"])
                threshold = 0.00000
                if statistic_result["is_trojan"]:
                    evaluation["infected_count"] += 1
                    # The current circuit is a hardware Trojan circuit
                    if pred_accuracy > threshold:
                        true_positive += 1
                    else:
                        false_negative += 1
                    if statistic_result["node_precision"] != 0:  # if no Trojan node is detected, FD+1
                        evaluation["GDR"] += 1
                else:
                    # The current circuit is benign
                    evaluation["normal_count"] += 1
                    if statistic_result["TNR"] == 1.0:  # if any Trojan node is detected, GDR+1
                        evaluation["GDR"] += 1
                    if pred_accuracy <= threshold:
                        true_negative += 1
                    else:
                        false_positive += 1
                # statistic_result = {"success_forecast": success_list, "is_trojan": trojan_count > 0,
                #                     "fail_forecast": fail_list, "miss_forecast": miss_list,
                #                     "trojan_count": trojan_count, "circuit_size": (circuit_size - trojan_count)}
                # "miss_count": 0,
                # "failed_count": 0,
                predRecordDir[statistic_result["file"]] = statistic_result["prediction_result"]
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

                # edge_result = statistic_model(edge_pred.tolist(), graph_data.edge_y.tolist())
                # print(">>>edge classification:", edge_result["result_info"])
                # correct += pred.eq(graph_data.y).sum()
                # allnode += len(graph_data.y)
                # pred_list.append([p for p, x in enumerate(pred.tolist()) if x == 1])

            TPR, TNR, FPR, FNR = 0, 0, 0, 0
            m = true_negative + true_positive + false_negative + false_positive
            if true_positive + false_negative != 0:
                TPR = float(true_positive / (true_positive + false_negative))  # true positive rate, recall
            if true_negative + false_positive != 0:
                TNR = float(true_negative / (true_negative + false_positive))  # true positive rate, recall
            if false_positive + true_negative != 0:
                FPR = float(false_positive / (false_positive + true_negative))
            if true_positive + false_negative != 0:
                FNR = float(false_negative / (true_positive + false_negative))

            accuracy = float((true_negative + true_positive) / m)
            fail_accuracy = float(fail_accuracy / m)
            miss_accuracy = float(miss_accuracy / m)
            error_accuracy = float(error_accuracy / m)
            miss_count = float(miss_count/m)
            failed_count = float(failed_count/m)

            if true_positive == 0 and false_positive == 0:
                precision = 0
            else:
                precision = float(true_positive / (true_positive + false_positive))  # precision
            # Graph-level F1 is also computed with the standard formula (the old form used accuracy in place of recall, the same typo as at node level)
            graph_f1_denom = 2 * true_positive + false_positive + false_negative
            F1_score = (2.0 * true_positive / graph_f1_denom) if graph_f1_denom else 0.0
            evaluateScore = (1 - fail_accuracy) * (TPR + TNR) / (
                    1 + FPR + abs(TNR - TPR) / (TNR + TPR + 1))  # both TPR and TNR should be as high as possible, and their gap should not be too large

            print("average node count:", evaluation["all_node"] // len(loader))

            print("average Trojan node count:", evaluation["all_trojan"] // (evaluation["infected_count"] + 1e-9))
            # if evaluation["normal_count"] != 0:
            #     evaluation["TPR"] = evaluation["TPR"] / evaluation["normal_count"]
            # if evaluation["infected_count"] != 0:
            #     evaluation["FDR"] = evaluation["FDR"] / evaluation["infected_count"]
            resultInfo = f"\nTPR: {TPR}\nTNR: {TNR}\nFPR: {FPR}\nFNR: {FNR}\nprecision: {precision}\naccuracy: {accuracy}\nbalanced score: {F1_score}\nmean false-positive count:{failed_count}\nmean false-positive rate:{fail_accuracy}\nmean miss count:{miss_count}\nmean miss rate:{miss_accuracy}\nmean prediction error:{error_accuracy}"
            print("average node classification results:")
            # The old code here had `if key != "TPR" or key != "FDR"`, always true, making the two branches equivalent;
            # Directly unify to normalization "divide by the number of graphs", preserving semantics with clearer logic.
            n_graph = max(len(loader), 1)
            for key in list(evaluation.keys()):
                evaluation[key] = float(evaluation[key]) / n_graph
                print(f'{key}:{evaluation[key]}')
                if record:
                    record.write(f'{key}:{evaluation[key]}' + "\n")
            end_time = time.time()
            print(resultInfo)
            run_time = (end_time - start_time) / len(loader)
            print(f'average detection time: {run_time}')
            if record:
                record.write(f'average detection time: {run_time}\n')
                record.write(f'{"average graph classification results:"}: {resultInfo}\n')
            if index != 12:
                all_evaluation[dataset_index[index]] = evaluation
            index += 1
        # Compute the mean of evaluation results for each dataset, mainly TPR, FPR, Precision, F1, GDR
        Average_Result = summarize_datasets(all_evaluation)
        Average_Result["epoch"] = epoch
        all_result[epoch] = Average_Result
        if record:
            record.write(f'[macro average][epoch:{epoch}] {Average_Result}\n')
        if return_detail:
            return Average_Result, all_evaluation
        return Average_Result
        # if average_F1 > Average_Best_Result["F1_score"] and average_Precision > Average_Best_Result["Precision"]:
        #     Average_Best_Result["epoch"] = epoch
        #     Average_Best_Result["TPR"] = average_TPR
        #     Average_Best_Result["FPR"] = average_FPR
        #     Average_Best_Result["F1_score"] = average_F1
        #     Average_Best_Result["Precision"] = average_Precision
        #     Average_Best_Result["GDR"] = average_GDR
        # return correct / allnode, pred_list  # return accuracy
    # else:
    #     for graph_data in evaluate_loader:
    #         graph_data = graph_data.to(local_rank)
    #         print(graph_data.file)


def start_test(test_model, data_list, local_rank=0, is_correct=False):
    print("correct:", is_correct)
    # result_file = open(modelName + ".txt", "w")
    for i in data_list:
        start_time = time.time()
        print("========================================================================")
        nodeTestData = trojanNodeData_creator.gateNetlistDataset(i)
        print(nodeTestData)
        primLabel, predRecord, Info, score = trojan_detector(test_model, nodeTestData, local_rank=local_rank)
        end_time = time.time()
        print(Info)
        run_time = (end_time - start_time) / len(nodeTestData)
        print(f'average detection time: {run_time}')


# ============================================================================
# Part 6: Main training flow
# ============================================================================


def split_by_circuit(ds, val_frac=0.18, seed=1234, ben_val_frac=0.40):
    """Infected variants are split in whole groups by base circuit; benign graphs are independently sampled by circuit into the validation set.

    Infected side: all variants of the same base circuit (TjIn1/TjIn2/TjFree...) must fall on the same side,
    otherwise near-duplicate samples of the same netlist would appear in both training and validation.

    Benign side: there are only 31 real benign graphs; if split along with the infected groups, validation would get only 5,
    insufficient to support threshold inversion at the 0.05% level (one extra false positive per circuit changes FPR by 0.03%).
    Therefore benign graphs are sampled separately by ben_val_frac, bringing validation benign graphs to the order of 12.
    Benign graphs and infected variants with the same name are different netlists, so no leakage occurs.

    All synthetic arithmetic arrays (syn_*) go into training: their measured FPR curves differ greatly from real EPFL circuits
    (theta inversion bias 2.5%, FPR 0.05%->0.71% on EPFL), so they serve only as training coverage, not for threshold calibration.
    """
    import re as _re

    def base(f):
        nm = f[0] if isinstance(f, (list, tuple)) else f
        nm = str(nm).split("/")[-1]
        nm = _re.sub(r"_TjIn\d+.*$", "", nm)
        nm = _re.sub(r"_TjFree.*$", "", nm, flags=_re.I)
        nm = _re.sub(r"_tjfree.*$", "", nm)
        nm = _re.sub(r"\.v$", "", nm)
        return nm

    n_all = len(ds)
    is_ben = np.zeros(n_all, dtype=bool)
    for i in range(n_all):
        try:
            is_ben[i] = int(torch.as_tensor(ds[i].y).reshape(-1).sum()) == 0
        except Exception:
            is_ben[i] = False

    groups = {}
    for i in range(n_all):
        if is_ben[i]:
            continue
        groups.setdefault(base(ds[i].file), []).append(i)

    keys = sorted(groups)
    rng = np.random.RandomState(seed)
    rng.shuffle(keys)
    n_val = max(1, int(round(len(keys) * val_frac)))
    tr, va = [], []
    for j, k in enumerate(keys):
        (va if j < n_val else tr).extend(groups[k])

    bens = [i for i in range(n_all) if is_ben[i] and not base(ds[i].file).startswith("syn_")]
    syns = [i for i in range(n_all) if is_ben[i] and base(ds[i].file).startswith("syn_")]
    rng2 = np.random.RandomState(seed + 1)
    rng2.shuffle(bens)
    nb = max(1, int(round(len(bens) * ben_val_frac)))
    va.extend(bens[:nb])
    tr.extend(bens[nb:])
    tr.extend(syns)
    assert not (set(tr) & set(va)), "split overlap"
    print("[hp] split composition: val benign %d / infected %d; train benign %d (including synthetic %d) / infected %d"
          % (int(is_ben[va].sum()), len(va) - int(is_ben[va].sum()),
             int(is_ben[tr].sum()), len(syns), len(tr) - int(is_ben[tr].sum())))
    return tr, va



def subsample_train(ds, tr_idx, seed, frac, host_cap):
    """Randomly sample a training subset from the large augmented pool by host circuit.

    Key point: sample by ``base(file)`` groups rather than uniformly per graph; otherwise near-duplicate variants of the same host circuit
    would be randomly scattered and host-circuit coverage would be uncontrollable. No benign graphs are sampled.
    ``host_cap`` removes the gradient variance caused by "246 graphs all crammed into 11 small host circuits".
    """
    if frac >= 1.0 and host_cap <= 0:
        return list(tr_idx)

    import re as _re

    def base(f):
        nm = f[0] if isinstance(f, (list, tuple)) else f
        nm = str(nm).split("/")[-1]
        nm = _re.sub(r"_TjIn\d+.*$", "", nm)
        nm = _re.sub(r"_TjFree.*$", "", nm, flags=_re.I)
        nm = _re.sub(r"_tjfree.*$", "", nm)
        nm = _re.sub(r"\.v$", "", nm)
        return nm

    rng = np.random.RandomState(seed + 7919)
    ben, groups = [], {}
    for i in tr_idx:
        try:
            is_ben = int(torch.as_tensor(ds[i].y).reshape(-1).sum()) == 0
        except Exception:
            is_ben = False
        if is_ben:
            ben.append(i)
        else:
            groups.setdefault(base(ds[i].file), []).append(i)

    out = list(ben)
    for k in sorted(groups):
        idx = list(groups[k])
        rng.shuffle(idx)
        n = len(idx)
        if frac < 1.0:
            n = max(1, int(round(n * frac)))
        if host_cap > 0:
            n = min(n, host_cap)
        out.extend(idx[:n])

    n_inf_all = sum(len(v) for v in groups.values())
    print("[sub] seed=%d frac=%.3f host_cap=%d -> infected %d/%d, benign %d (kept all), "
          "hosts %d/%d" % (seed, frac, host_cap, len(out) - len(ben), n_inf_all,
                           len(ben), len(groups), len(groups)), flush=True)
    return out



def _epoch_rng(seed, epoch):
    """RNG for batch order at each epoch.

    By default (TS_SAMPLER_SEEDSEQ=0), the legacy ``RandomState(seed + epoch)`` is preserved bit-for-bit.
    With TS_SAMPLER_SEEDSEQ=1, use ``SeedSequence([seed, epoch])`` instead, removing additive aliasing:
    In the legacy form, (seed=s, epoch=e+1) and (seed=s+1, epoch=e) are the same stream, so batch order across seeds
    is not independent samples but a shift of the same family of sequences.
    """
    if os.environ.get("TS_SAMPLER_SEEDSEQ", "0") == "1":
        st = np.random.SeedSequence([int(seed) & 0xFFFFFFFF,
                                     int(epoch) & 0xFFFFFFFF])
        return np.random.RandomState(st.generate_state(4))
    return np.random.RandomState(int(seed) + int(epoch))


class _BucketBatchSampler(torch.utils.data.Sampler):
    """Spread large graphs evenly across batches by node count, avoiding OOM from 16 large graphs clustering together.

    batch_size is unchanged (still 16); only "which graphs share a batch" changes; each epoch shuffles
    batch order and within-batch order, preserving training randomness.
    """

    def __init__(self, items, batch_size, seed, shuffle_epochs=True):
        super().__init__(None)
        n = len(items)
        nb = max(1, (n + batch_size - 1) // batch_size)
        order = sorted(range(n), key=lambda i: int(items[i].num_nodes), reverse=True)
        buckets = [[] for _ in range(nb)]
        for rank, i in enumerate(order):
            buckets[rank % nb].append(i)
        self.buckets = [b for b in buckets if b]
        self.seed = int(seed)
        self.shuffle_epochs = shuffle_epochs
        self.epoch = 0
        sizes = [sum(int(items[i].num_nodes) for i in b) for b in self.buckets]
        print("[bucket] batches=%d totalN min/med/max=%d/%d/%d (cap=%d)" %
              (len(self.buckets), min(sizes), sorted(sizes)[len(sizes) // 2],
               max(sizes), max(sizes)), flush=True)

    def __iter__(self):
        self.epoch += 1
        order = list(range(len(self.buckets)))
        rng = _epoch_rng(self.seed, self.epoch)
        if self.shuffle_epochs:
            rng.shuffle(order)
        for j in order:
            b = list(self.buckets[j])
            if self.shuffle_epochs:
                rng.shuffle(b)
            yield b

    def __len__(self):
        return len(self.buckets)


class _AppendBucketBatchSampler(torch.utils.data.Sampler):
    """Strict single-variable append: base batch composition/order/RNG are bit-for-bit identical to the no-extra-data case.

    Extra graphs do not participate in base's size-based bucketing, nor consume base's np.random.RandomState;
    they form their own batches in a fixed order, appended at the end of each epoch.
    """

    def __init__(self, items, n_base, batch_size, seed, shuffle_epochs=True):
        super().__init__(None)
        self.base = _BucketBatchSampler(items[:n_base], batch_size, seed,
                                        shuffle_epochs=shuffle_epochs)
        n_extra = len(items) - n_base
        self.extra = [list(range(n_base + s,
                                 min(n_base + s + batch_size, len(items))))
                      for s in range(0, n_extra, batch_size)]
        print("[aluht] base batches=%d extra batches=%d (n_base=%d n_extra=%d)"
              % (len(self.base), len(self.extra), n_base, n_extra), flush=True)

    def __iter__(self):
        for b in self.base:          # The single base.__iter__ call, same as the control arm
            yield b
        for b in self.extra:
            yield list(b)

    def __len__(self):
        return len(self.base) + len(self.extra)


def _nbr_max_np(s, ei, n, a):
    src = torch.from_numpy(np.concatenate([ei[0], ei[1]]).astype(np.int64))
    dst = torch.from_numpy(np.concatenate([ei[1], ei[0]]).astype(np.int64))
    st = torch.from_numpy(s.astype(np.float32))
    for _ in range(1):
        nm = torch.zeros(n, dtype=torch.float32).scatter_reduce_(
            0, src, st[dst], reduce="amax", include_self=True)
        st = (1.0 - a) * st + a * nm
    return st.numpy()


def _clusters_keep(idx, ei, k_min):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = idx.size
    remap = -np.ones(int(max(ei[0].max(), ei[1].max())) + 1, dtype=np.int64)
    remap[idx] = np.arange(n)
    aa, bb = remap[ei[0]], remap[ei[1]]
    ok = (aa >= 0) & (bb >= 0)
    m = coo_matrix((np.ones(int(ok.sum()), dtype=np.int8), (aa[ok], bb[ok])), shape=(n, n))
    _, lab = connected_components(m, directed=False)
    size = np.bincount(lab)[lab]
    return idx[size >= k_min]


def hp_val_score(model, loader, device, target=0.05, k_min=4):
    """Invert the threshold on an independent validation set under "mean per-circuit benign FPR <= target", returning cluster-level macro-average F1."""
    model.eval()
    recs = []
    with torch.no_grad():
        for batch in loader:
            g = batch.to(device)
            out = model(g)
            logit = out[0] if isinstance(out, tuple) else out
            s = torch.softmax(logit, dim=1)[:, 1].detach().cpu().numpy().astype(np.float64)
            y = g.y.detach().cpu().numpy().astype(np.int8)
            ei = g.edge_index.detach().cpu().numpy().astype(np.int64)
            f = g.file[0] if isinstance(g.file, (list, tuple)) else g.file
            recs.append((str(f), s, y, ei))
    if not recs:
        return None, 0.0, 1.0

    # If the model has no built-in diffusion, propagate during scoring with HP_PROP_A/HP_PROP_R to stay consistent with deployment
    if DIFF_K == 0 and HP_PROP_R > 0:
        for i, (f, s, y, ei) in enumerate(recs):
            cur = s.copy()
            n = cur.size
            src = np.concatenate([ei[0], ei[1]]).astype(np.int64)
            dst = np.concatenate([ei[1], ei[0]]).astype(np.int64)
            st = torch.from_numpy(cur.astype(np.float32))
            srct = torch.from_numpy(src)
            dstt = torch.from_numpy(dst)
            for _ in range(HP_PROP_R):
                nm = torch.zeros(n, dtype=torch.float32).scatter_reduce_(
                    0, srct, st[dstt], reduce="amax", include_self=True)
                st = (1.0 - HP_PROP_A) * st + HP_PROP_A * nm
            recs[i] = (f, st.numpy().astype(np.float64), y, ei)

    def grade(thr):
        """Return (mean per-circuit benign FPR %, macro-average F1)"""
        gmap = {}
        for f, s, y, ei in recs:
            gmap.setdefault(f, []).append((s, y, ei))
        fprs, f1s, r_list, p_list = [], [], [], []
        for f, items in gmap.items():
            TP = FP = POS = N = 0
            for s, y, ei in items:
                hit = np.flatnonzero(s >= thr)
                keep = _clusters_keep(hit, ei, k_min) if hit.size else hit
                m = np.zeros(y.size, dtype=bool)
                m[keep] = True
                TP += int((m & (y == 1)).sum())
                FP += int((m & (y == 0)).sum())
                POS += int((y == 1).sum())
                N += y.size
            if POS == 0:
                # Synthetic arithmetic arrays do not participate in threshold calibration (non-transferable distribution), training only
                if "syn_" in os.path.basename(f):
                    continue
                fprs.append(100.0 * FP / N if N else 0.0)
            else:
                r = 100.0 * TP / POS
                p = 100.0 * TP / (TP + FP) if (TP + FP) else 0.0
                f1s.append(2 * r * p / (r + p) if (r + p) else 0.0)
                r_list.append(r); p_list.append(p)
        f1 = float(np.mean(f1s)) if f1s else 0.0
        rec = float(np.mean(r_list)) if r_list else 0.0
        prec = float(np.mean(p_list)) if p_list else 0.0
        if V2_SCORE == "rec":
            sc = (1.0 - V2_W_REC) * f1 + V2_W_REC * rec
            if prec < V2_PREC_FLOOR:
                sc *= 0.5
        else:
            sc = f1
        return (float(np.mean(fprs)) if fprs else 0.0, sc, rec, prec)

    lo, hi = 0.0, 1.0
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        if grade(mid)[0] > target:
            lo = mid
        else:
            hi = mid
    thr = hi
    fpr, sc, rec, prec = grade(thr)
    return sc, fpr, thr


def _bind_seeds(seed):
    """TS_SEED_BIND=1: init / split / subsampling / batch order share the same seed.

    A seed only ensures "reproducibility", not "randomness": one experiment samples a single seed's random stream,
    and the reported sd is the total variation including both initialization and sampling (not decomposable, must be stated in the paper).
    """
    if os.environ.get("TS_SEED_BIND", "0") != "1":
        return int(seed), False
    if int(os.environ.get("TS_INIT_SEED_STEP", "0")):
        raise SystemExit("TS_SEED_BIND=1 and TS_INIT_SEED_STEP>0 are mutually exclusive:"
                         "the former requires a single seed, the latter requires per-fold derived initialization values")
    for k in ("TS_SPLIT_SEED", "TS_SUB_SEED", "TS_BUCKET_SEED"):
        os.environ[k] = str(int(seed))
    return int(seed), True


def single_train(args, is_batch=True):
    # Set the seed
    SEED = args.seed
    # ---- init domain: derive different initial weights by (rep, fold) (default step=0 => unchanged) ----
    _istep = int(os.environ.get("TS_INIT_SEED_STEP", "0"))
    if _istep:
        _f0 = int(os.environ.get("TS_FOLD", "0"))
        _nf0 = int(os.environ.get("TS_N_FOLDS", "5"))
        _rep0 = int(os.environ.get("TS_INIT_REP", "0"))
        _base0 = int(os.environ.get("TS_INIT_SEED_BASE", str(SEED)))
        SEED = _base0 + _istep * (_rep0 * _nf0 + _f0)
        args.seed = SEED
        print("[seed] init derived: base=%d step=%d rep=%d fold=%d -> %d"
              % (_base0, _istep, _rep0, _f0, SEED), flush=True)
    SEED, _bound = _bind_seeds(SEED)
    if _bound:
        print("[seed] BIND init/split/sub/bucket -> %d" % SEED, flush=True)
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)          # already covers CPU + all GPUs
    torch.cuda.manual_seed(SEED)     # kept for redundancy: compatibility with older torch
    torch.cuda.manual_seed_all(SEED)
    if os.environ.get("TS_DETERMINISTIC", "0") == "1":
        # Only disable cudnn's algorithm selection; the atomic order of scatter/index_add remains nondeterministic
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False

    # Set the path for storing models
    model_basePath, now_time = recordDir(args.model_basePath)
    recordFile = open(f'{model_basePath}{now_time}{args.base_file}_record.txt', 'a')
    loader_file = open(model_basePath + "loader.txt", "w")
    # Initialize data
    # Training-set indices: controlled by --train-data on the command line; default [253,231,232]
    # 253 = newly generated OpenCores dataset; 231,232 = historical trusthub / rnt datasets
    train_data_index = args.train_data
    Dataset, seq_path = trojanNodeData_creator.get_mergeData(merge_list=train_data_index)
    # ===== probability-ablation injection (default OFF) =====
    _TS_PROB_INJECT_TRAIN = True
    try:
        import sys as _sys_pb
        _sys_pb.path.insert(0, '/home/xzj/TrojanScope/paper_src/trojanScope_code')
        from ablation.prob_ablation.prob_inject import maybe_inject as _ts_maybe_inj
        _st = _ts_maybe_inj(Dataset)
        if _st:
            for _r in _st:
                print('[probablation][train]', _r, flush=True)
    except Exception as _e:
        print('[probablation] train inject skipped:', repr(_e), flush=True)
    recordFile.write(now_time + "\n")
    recordFile.write(str(hyperparameter) + "\n")
    Dataset.shuffle()
    # Exclude evaluation-overlapping host circuits (e.g. c7552) from the training pool.
    # This switch shares its name and semantics with the build-time switch in dataset/trojanNodeData_creator.py:
    # any netlist of host circuit c7552 in the training pool (c7552_tjfree_TjIn*.v etc.) is skipped entirely.
    _excl = os.environ.get("TS_EXCLUDE_HOSTS", "").strip()
    if os.environ.get("TS_EXCLUDE_C7552") == "1" and not _excl:
        _excl = "c7552"
    if _excl:
        class _FilteredDataset(list):
            """List-style filtering view: preserves original dataset attributes such as num_features."""

            def __init__(self, items, base):
                super().__init__(items)
                self._base = base

            def __getattr__(self, name):
                return getattr(self._base, name)

        _keys = [k.strip().lower() for k in _excl.split(",") if k.strip()]
        _n0 = len(Dataset)
        _keep = [i for i in range(_n0)
                 if not any(k in str(Dataset[i].file).lower() for k in _keys)]
        Dataset = _FilteredDataset([Dataset[i] for i in _keep], Dataset)
        print("[leak] removed host circuit %s: %d -> %d graphs" % (_excl, _n0, len(Dataset)))
    # Optional: filter oversized graphs (d2_full's oc30_multi/vga_lcd with 124k nodes would trigger a 140GiB allocation)
    _maxn = int(os.environ.get("TS_MAX_NODES", "0"))
    if _maxn > 0:
        _n1 = len(Dataset)
        _keep2 = [i for i in range(_n1) if Dataset[i].x.size(0) <= _maxn]
        Dataset = _FilteredDataset([Dataset[i] for i in _keep2], Dataset)
        print("[leak] filtered oversized graphs N>%d: %d -> %d graphs" % (_maxn, _n1, len(Dataset)))
        recordFile.write("[leak] max_nodes %d: %d -> %d\n" % (_maxn, _n1, len(Dataset)))
        recordFile.write("[leak] exclude %s: %d -> %d\n" % (_excl, _n0, len(Dataset)))
    # Optional: replacement-based data augmentation (user scheme, disabled by default)
    # Only replace the Data of specified graphs; filenames/graph counts/host-circuit groups are all unchanged => split and subsampling remain bit-for-bit identical.
    _repl_path = os.environ.get("TS_REPLACE_MAP", "").strip()
    if _repl_path:
        class _ReplacedDataset(list):
            def __init__(self, items, base):
                super().__init__(items)
                self._base = base

            def __getattr__(self, name):
                return getattr(self._base, name)

        _rmap = torch.load(_repl_path, map_location="cpu")
        _items = [Dataset[i] for i in range(len(Dataset))]
        _hit = 0
        for _i, _d in enumerate(_items):
            _key = "/".join(str(_d.file).split("/")[-3:])
            if _key in _rmap:
                _nd = _rmap[_key]
                _nd.file = _d.file
                _items[_i] = _nd
                _hit += 1
        Dataset = _ReplacedDataset(_items, Dataset)
        print("[repl] replaced %d/%d graphs (map keys=%d, %s)" %
              (_hit, len(_items), len(_rmap), _repl_path), flush=True)
        recordFile.write("[repl] %d/%d %s\n" %
                         (_hit, len(_items), _repl_path))
    _split_seed = int(os.environ.get("TS_SPLIT_SEED", "1234"))
    _fold = int(os.environ.get("TS_FOLD", "0"))
    _nfolds = int(os.environ.get("TS_N_FOLDS", "5"))
    _seedline = ("[seed] init=%s split=%d bucket=%s split_mode=%s fold=%d/%d"
                 % (args.seed, _split_seed,
                    os.environ.get("TS_BUCKET_SEED", "1234"),
                    os.environ.get("TS_SPLIT_MODE", "legacy"), _fold, _nfolds))
    print(_seedline, flush=True)
    recordFile.write(_seedline + "\n")
    _frac = float(os.environ.get("TS_TRAIN_FRAC", "1.0"))
    _cap = int(os.environ.get("TS_HOST_CAP", "0"))
    if os.environ.get("TS_SAMPLING_V3", "0") == "1":
        from train.sampling_v3 import (split_by_circuit_v3, subsample_train_v3,
                                       write_manifest)
        _order_raw = os.environ.get("TS_V3_SEED_ORDER", "")
        _order = [int(x) for x in _order_raw.split(",") if x.strip()] or None
        _vf = float(os.environ.get("TS_VAL_FRAC", "0.18"))
        _tr_idx, _va_idx, _sman = split_by_circuit_v3(
            Dataset, val_frac=_vf, ben_val_frac=BEN_VAL_FRAC, seed=_split_seed,
            seed_order=_order,
            difficulty_mode=os.environ.get("TS_V3_DIFF_MODE", "static"),
            probe_json=os.environ.get("TS_V3_PROBE_JSON") or None,
            w_size=float(os.environ.get("TS_V3_W_SIZE", "0.4")),
            w_rare=float(os.environ.get("TS_V3_W_RARE", "0.4")),
            w_var=float(os.environ.get("TS_V3_W_VAR", "0.2")),
            node_tol=float(os.environ.get("TS_V3_NODE_TOL", "0.12")),
            n_bands=int(os.environ.get("TS_V3_N_BANDS", "3")))
        _tr_idx = subsample_train_v3(Dataset, _tr_idx, _split_seed, _frac, _cap,
                                     manifest=_sman)
        _mdir = os.environ.get("TS_SAMPLING_MANIFEST_DIR", "train/runs/sampling_v3")
        write_manifest(_sman, os.path.join(_mdir, "manifest_v3_s%d.json" % _split_seed))
    elif os.environ.get("TS_SAMPLING_V2", "0") == "1":
        from train.sampling_v2 import (split_by_circuit_v2, subsample_train_v2,
                                       write_manifest)
        _tr_idx, _va_idx, _sman = split_by_circuit_v2(
            Dataset, val_frac=0.18, ben_val_frac=BEN_VAL_FRAC, seed=_split_seed)
        _tr_idx = subsample_train_v2(Dataset, _tr_idx, _split_seed, _frac, _cap,
                                     manifest=_sman)
        _mdir = os.environ.get("TS_SAMPLING_MANIFEST_DIR", "train/runs/sampling_v2")
        write_manifest(_sman, os.path.join(_mdir, "manifest_s%d.json" % _split_seed))
    elif os.environ.get("TS_SPLIT_MODE", "") == "folds":
        from train.split_folds import split_folds as _split_folds
        from train.sampling_v2 import write_manifest as _write_manifest
        _tr_idx, _va_idx, _sman = _split_folds(
            Dataset, fold=_fold, n_folds=_nfolds, ben_val_frac=BEN_VAL_FRAC,
            mode=os.environ.get("TS_FOLD_PACKING", "hybrid"))
        # Subsampling decoupled from the init seed: fix TS_SUB_SEED, and only the host name determines which graphs are sampled
        _tr_idx = subsample_train(Dataset, _tr_idx,
                                  int(os.environ.get("TS_SUB_SEED", "1234")),
                                  _frac, _cap)
        _mdir = os.environ.get("TS_SAMPLING_MANIFEST_DIR", "train/runs/folds")
        _write_manifest(_sman, os.path.join(
            _mdir, "manifest_f%dof%d.json" % (_fold, _nfolds)))
    else:
        _tr_idx, _va_idx = split_by_circuit(Dataset, val_frac=0.18, seed=_split_seed,
                                           ben_val_frac=BEN_VAL_FRAC)
        _tr_idx = subsample_train(Dataset, _tr_idx, _split_seed, _frac, _cap)
    verify_list = [Dataset[i] for i in _va_idx]
    train_loader = [Dataset[i] for i in _tr_idx]
    verify_loader = verify_list
    # ==== Strict single-variable: append small-scale ALU Trojan training graphs after split (disabled by default) ========
    # Not entered into the merge pool => merge cache / Dataset.shuffle() / split / subsampling / val /
    # bestloss location all unchanged; the only variable is that the train sample set gains these graphs.
    _alu_add = os.environ.get("TS_ALU_HT_ADD", "0") == "1"
    _alu_n_base = len(train_loader)
    if _alu_add:
        _alu_did = int(os.environ.get("TS_ALU_HT_DID", "273"))
        _alu_max = int(os.environ.get("TS_ALU_HT_MAX", "0"))
        # Dataset loading must not perturb the torch random stream (model initialization happens after this)
        _rng_cpu = torch.get_rng_state()
        try:
            _rng_cuda = torch.cuda.get_rng_state_all()
        except Exception:
            _rng_cuda = None
        _ads = trojanNodeData_creator.gateNetlistDataset(_alu_did)
        _extra = [_ads[i] for i in range(len(_ads))]
        # Optionally filter appended graphs by host name: add only specified hosts, avoiding stuffing the whole additional DID into training.
        _host_key = os.environ.get("TS_ALU_HT_HOST", "").strip().lower()
        if _host_key:
            _before_n = len(_extra)
            _extra = [d for d in _extra
                      if _host_key in str(getattr(d, "file", "")).lower()]
            print("[aluht] host filter %s: %d -> %d" %
                  (_host_key, _before_n, len(_extra)), flush=True)
        torch.set_rng_state(_rng_cpu)
        if _rng_cuda is not None:
            try:
                torch.cuda.set_rng_state_all(_rng_cuda)
            except Exception:
                pass
        if _alu_max > 0:
            _extra = _extra[:_alu_max]
        assert all(hasattr(d, "file") and d.file for d in _extra), "extra graph missing .file"
        train_loader = train_loader + _extra
        print("[aluht] APPEND did=%d +%d graphs: train %d -> %d (val=%d UNCHANGED)"
              % (_alu_did, len(_extra), _alu_n_base, len(train_loader),
                 len(verify_list)), flush=True)
        recordFile.write("[aluht] did=%d extra=%d n_base=%d\n"
                         % (_alu_did, len(_extra), _alu_n_base))
    # =======================================================================
    print("[hp] split by circuit: train=%d val=%d" % (len(train_loader), len(verify_list)))
    recordFile.write(f'training set : test set = {len(train_loader)}:{len(verify_loader)}\n')
    print(len(train_loader), len(verify_loader))
    recordFile.write(str(train_data_index) + "\n")
    check_data_index = hyperparameter["testData"]
    test_loader_list = []
    for value in check_data_index:
        # if value == 44:
        #     continue
        test_Dataset = trojanNodeData_creator.gateNetlistDataset(value)
        test_loader = DataLoader(test_Dataset, batch_size=1, shuffle=False)
        test_loader_list.append(test_loader)

    # data_index = 4
    # Dataset = trojanNodeData_creator.gateNetlistDataset(data_index)
    # train_loader = Dataset
    # test_data_index = 5
    # test_loader = trojanNodeData_creator.gateNetlistDataset(test_data_index)

    edge_size = len(Dataset[0].edge_attr[0])
    print(edge_size)
    if is_batch:
        batch_size = 16
        _bucket = int(os.environ.get("TS_BATCH_BUCKET", "0"))
        _bseed = int(os.environ.get("TS_BUCKET_SEED", "1234"))
        if _alu_add:
            if not _bucket:
                raise RuntimeError("[aluht] TS_ALU_HT_ADD=1 requires TS_BATCH_BUCKET=1")
            train_loader = DataLoader(
                train_loader,
                batch_sampler=_AppendBucketBatchSampler(
                    train_loader, _alu_n_base, batch_size, _bseed))
            print("[bucket] train: base batches UNCHANGED + ALU extra appended")
        elif _bucket:
            train_loader = DataLoader(
                train_loader,
                batch_sampler=_BucketBatchSampler(train_loader, batch_size, _bseed))
            print("[bucket] train: node-balanced batches enabled")
        else:
            train_loader = DataLoader(train_loader,
                                      batch_size=batch_size,
                                      shuffle=True)
        loader_file.write("train_loader\n")
        for d in train_loader:
            loader_file.write("==========================\n")
            for v in d.file:
                loader_file.write(v + "\n")
        if _bucket:
            verify_loader = DataLoader(
                verify_loader,
                batch_sampler=_BucketBatchSampler(verify_loader, batch_size,
                                                  _bseed + 1, shuffle_epochs=False))
        else:
            verify_loader = DataLoader(verify_loader,
                                       batch_size=batch_size,
                                       shuffle=False)
        loader_file.write("verify_loader\n")
        for d in verify_loader:
            loader_file.write("**********************************\n")
            for v in d.file:
                loader_file.write(v + "\n")
    num = 0
    for data in Dataset:
        if sum(data.y) == 0:
            num += 1
    print("benign circuits:", num)
    print(len(train_loader), len(verify_loader))
    gnn_model = rnt_GNN(in_features=Dataset.num_features,
                        hidden_features=args.hidden,
                        edge_channel=edge_size,
                        out_features=Dataset.num_classes,
                        layer_num=args.transformer_layer,
                        res_layer=args.encoder_layer,
                        transformer_head=args.transformer_head,
                        dim_feedforward=args.dim_feedforward,
                        add_noise=True
                        )
    # from model import CAG4RNT2
    # gnn_model = CAG4RNT2(
    #     raw_node_dim=Dataset.num_features,
    #     raw_edge_dim=edge_size,
    #     text_dim=384,
    #     hidden_dim=args.hidden,
    #     num_layers=args.transformer_layer,
    #     n_heads=args.transformer_layer,
    #     out_dim=Dataset.num_classes,
    #     dropout=0.1
    # )
    # gnn_model = NET4RNT(node_in_dim=Dataset.num_features,
    #                     edge_static_dim=edge_size,
    #                     hidden_dim=args.hidden,
    #                     num_layers=args.transformer_layer,
    #                     num_head=hyperparameter["transformer_head"],
    #                     num_classes=Dataset.num_classes)
    print(args.device, gnn_model)
    gnn_model = gnn_model.to(args.device)
    # ---- M1 frozen backbone: initialize from A0 ckpt, freeze non-exp_moe_ parameters, train only the expert heads ----
    _moe_ckpt = os.environ.get("TS_MOE_INIT_CKPT", "").strip()
    if _moe_ckpt and args.is_train:
        _st = torch.load(_moe_ckpt, map_location=args.device)
        gnn_model.load_state_dict(_st, strict=False)  # new exp_moe_* use designed initial values (last layer zero)
        print("[moe] init from A0 ckpt=%s" % os.path.basename(_moe_ckpt), flush=True)
    if args.is_train and int(os.environ.get("TS_MOE_FREEZE", "0") or "0") == 1:
        _tr = []
        for _n, _p in gnn_model.named_parameters():
            if "exp_moe_" in _n:
                _tr.append(_n)
            else:
                _p.requires_grad_(False)
        print("[moe] FROZEN backbone; trainable=%d %s" % (len(_tr), _tr), flush=True)
    # modelName = f'{args.base_file}_{type(gnn_model).__name__}_data{str(train_data_index)}_{now_time}.pth'
    test_list = hyperparameter["testData"]
    # test_list = list(range(62, 80))
    recordFile.write("Network setup 2: the initial activation of the node feature matrix is leakeyRelu, and node attention and gated attention share the same Q and K, i.e. Q[src] and K[dst] are used for both node attention and gated attention, "
                     "plus the leakeyRelu of gated attention\n")
    recordFile.write(str(gnn_model) + "\n")
    if not args.is_train:
        gnn_model.load_state_dict(torch.load(args.model_basePath))
        print(gnn_model)
        # start_test(gnn_model, test_list, local_rank=args.device)
        start_evaluate(gnn_model, test_loader_list, args.device, is_verify=False, record=recordFile)
        # cleanup()
        return

    print(next(gnn_model.parameters()).device)  # check the device holding model parameters

    recordFile.write(
        f'{now_time}:{str(args)}\n===============\n')
    # ------------------------------------------------------------------
    # Checkpoint policy: keep only two weight files with fixed names, overwrite on hit, no accumulation across epochs
    #   1) best-loss: the epoch with the lowest validation loss (same criterion as early stopping, overwrite)
    #   2) best-test: the epoch with the highest composite test score (evaluated every 5 epochs, overwrite)
    # The old implementation put the epoch in the filename every round, leaving ~1.5GB of redundant copies after 100 epochs.
    # ------------------------------------------------------------------
    ckpt_prefix = f'{args.base_file}_{type(gnn_model).__name__}_data{str(train_data_index)}_{now_time}'
    best_loss_path = model_basePath + f'{ckpt_prefix}_bestloss_{args.device}.pth'
    best_test_path = model_basePath + f'{ckpt_prefix}_besttest_{args.device}.pth'
    early_stopping = EarlyStopping(patience=10, epoch=0, verbose=True, save_path=best_loss_path)
    best_test_score = -1.0
    best_test_epoch = -1
    # [TEST-TRACE] Test-set upper-bound reference (not used for checkpoint selection; main-table selection still uses validation AUPRC)
    _test_every = int(os.environ.get("TS_TEST_EVERY", "5"))
    _test_trace_dir = os.environ.get("TS_TEST_TRACE_DIR", "").strip()
    _test_trace = (os.path.join(_test_trace_dir, "test_trace_%s.jsonl" % ckpt_prefix)
                   if _test_trace_dir else "")
    _oracle_path = model_basePath + f'{ckpt_prefix}_oracletest_{args.device}.pth'
    _oracle_score = -1.0
    _oracle_epoch = -1
    val_eval_loader = DataLoader(verify_list, batch_size=1, shuffle=False)
    print("[hp] validation single-graph loader: %d graphs" % len(verify_list))

    SWA_N = int(os.environ.get("TS_SWA_N", "0"))
    _swa_snaps = []
    # [EP-CKPT] save snapshots every N epochs (disabled by default): for the test-vs-epoch curve,
    # written to disk only when TS_CKPT_EVERY>0 and a directory is given, without affecting the two original ckpts.
    _ckpt_every = int(os.environ.get("TS_CKPT_EVERY", "0"))
    _ckpt_dir = os.environ.get("TS_CKPT_DIR", "").strip()
    if _ckpt_every > 0:
        print("[epckpt] every %d epochs -> %s" % (_ckpt_every, _ckpt_dir), flush=True)
    if SWA_N > 0:
        print("[swa] collecting weight snapshots from the last %d epochs of the same trajectory" % SWA_N)

    for epoch in range(1, args.epoch):
        # Initialize the early-stopping object
        early_stopping.epoch = epoch
        start_time = time.time()
        loss = start_train(gnn_model, train_loader, epoch, args.device)
        if SWA_N > 0 and epoch >= args.epoch - SWA_N:
            _swa_snaps.append({k: v.detach().cpu().clone()
                               for k, v in gnn_model.state_dict().items()})
        # Early stopping and checkpointing no longer rely on training loss: it decreases monotonically and is uninformative for high-precision operating points.
        # best-loss serves only as a late-training snapshot; selection is entirely driven by the validation score.
        if epoch == args.epoch - 1:
            torch.save(gnn_model.state_dict(), best_loss_path)

        # [EP-CKPT] save a weight snapshot every N epochs (disabled by default, see TS_CKPT_EVERY above)
        if _ckpt_every > 0 and _ckpt_dir and (epoch % _ckpt_every == 0):
            os.makedirs(_ckpt_dir, exist_ok=True)
            torch.save(gnn_model.state_dict(),
                       os.path.join(_ckpt_dir, "%s_ep%03d.pth" % (ckpt_prefix, epoch)))
            print("[epckpt] saved epoch %d" % epoch, flush=True)

        _eval_every = int(os.environ.get("TS_EVAL_EVERY", "5") or 5)
        if _eval_every > 0 and epoch % _eval_every == 0:
            if os.environ.get("TS_BETA_TRACE", "").strip() not in ("", "0"):
                _bv = None
                for _bn, _bp in gnn_model.named_parameters():
                    if _bn.endswith("beta"):
                        _bv = float(_bp.detach().reshape(-1)[0])
                        break
                if _bv is not None:
                    print("[betatrace] epoch=%d beta=%.6f" % (epoch, _bv),
                          flush=True)
            end_time = time.time()
            run_time = end_time - start_time
            train_acc, _ = start_evaluate(gnn_model, train_loader, args.device)
            print("=======================================")
            test_acc, test_pred = start_evaluate(gnn_model, verify_loader, args.device)
            print(
                f'device:{args.device},Epoch: {epoch}, Loss: {loss},train_acc:{train_acc},test_acc:{test_acc},time:{run_time}')
            print("******************************Testing*********************************")
            recordFile.write(
                f'\n******************************epoch:{epoch}_loss:{loss}*********************************\n')
            # Use only the independent validation set for model selection: never touch testData, avoiding test-set leakage
            hp_f1, hp_fpr, hp_thr = hp_val_score(gnn_model, val_eval_loader, args.device,
                                                 target=HP_FPR, k_min=HP_KMIN)
            score = hp_f1 if hp_f1 is not None else -1.0
            if score > best_test_score:
                prev = best_test_epoch
                best_test_score = score
                best_test_epoch = epoch
                torch.save(gnn_model.state_dict(), best_test_path)
                print(f'[hp] epoch {epoch} val F1@{HP_FPR}% = {hp_f1:.2f} '
                      f'(FPR {hp_fpr:.4f}%, thr {hp_thr:.7f}) reached a new high (previous best {prev}), saved')
            recordFile.write(f'epoch{epoch} val_F1@{HP_FPR}%={score:.3f} '
                             f'FPR={hp_fpr:.5f} thr={hp_thr:.7f}\n')

            # [TEST-TRACE] compute an upper-bound reference on the test set every _test_every epochs
            if _test_every > 0 and epoch % _test_every == 0:
                _t_sc, _t_ep, _oracle_score, _t_saved = test_trace_step(
                    gnn_model, test_loader_list, args.device, epoch, args.tag,
                    _test_trace, _oracle_path, _oracle_score, recordFile)
                if _t_saved:
                    _oracle_epoch = _t_ep

    if _test_every > 0:
        print("[test] test-set upper bound: epoch=%d composite=%.4f (upper-bound reference only, not used for the main table)"
              % (_oracle_epoch, _oracle_score), flush=True)
        recordFile.write("\n[TEST upper-bound summary] epoch=%d composite=%.4f -> %s (upper-bound reference only)\n"
                         % (_oracle_epoch, _oracle_score, _oracle_path))

    if SWA_N > 0 and len(_swa_snaps) > 0:
        _avg = {}
        for _k in _swa_snaps[-1]:
            _vs = [_s[_k] for _s in _swa_snaps]
            if _vs[0].is_floating_point():
                _avg[_k] = torch.stack(_vs).mean(0)
            else:
                _avg[_k] = _vs[-1].clone()
        _swa_path = best_loss_path.replace("_bestloss_", "_swa_")
        torch.save(_avg, _swa_path)
        print("[swa] n=%d snapshots -> %s" % (len(_swa_snaps), _swa_path))

    recordFile.write(f'\nbest-validation-loss checkpoint:{best_loss_path}\n')
    recordFile.write(f'best-test-composite-score checkpoint:{best_test_path}(epoch {best_test_epoch}, composite score {best_test_score:.4f})\n')
    print(f'best-validation-loss checkpoint:{best_loss_path}')
    print(f'best-test-composite-score checkpoint:{best_test_path}(epoch {best_test_epoch}, composite score {best_test_score:.4f})')

    # After training, write all evaluated epochs into the record file in descending composite-score order
    ranked = sorted(all_result.values(), key=composite_score, reverse=True)
    for item in ranked:
        line = f'composite {composite_score(item):.4f} | {item}'
        recordFile.write(line + "\n")
        print(line)
    # start_test(gnn_model, test_list, local_rank=args.device)
    recordFile.close()
    # print(gnn_model.state_dict())



class AdaptivePenaltyLoss(nn.Module):
    def __init__(self, base_loss_weight=1.0, fp_init_penalty=1.0, fn_init_penalty=1.0):
        super().__init__()
        self.base_loss_weight = base_loss_weight
        self.fp_penalty = nn.Parameter(torch.tensor(fp_init_penalty))
        self.fn_penalty = nn.Parameter(torch.tensor(fn_init_penalty))

    def forward(self, outputs, targets):
        # Base cross-entropy loss
        # ce_loss = torch.nn.CrossEntropyLoss(outputs, targets)
        ce_loss = F.cross_entropy(outputs, targets)

        # Dynamic false-positive penalty
        with torch.no_grad():
            fp_rate = ((targets == 0) & (outputs.argmax(1) == 1)).float().mean()  # increase the penalty when benign nodes are detected as anomalous

        # Dynamic false-negative penalty
        with torch.no_grad():
            fn_rate = ((targets == 1) & (outputs.argmax(1) == 0)).float().mean()  # also increase the penalty when anomalous nodes are detected as benign

        # Penalty terms adjust automatically with FP and FN rates
        fp_loss = F.softplus(self.fp_penalty * fp_rate)
        fn_loss = F.softplus(self.fn_penalty * fn_rate)

        return self.base_loss_weight * ce_loss + fp_loss + fn_loss


# ============================================================================
# Part 7: Edge consistency loss and weight scheduling
# ============================================================================

def get_edge_weight(epoch, max_epochs=400):
    if epoch < max_epochs // 3:
        return hyperparameter["edge_initial_loss"]
    elif epoch < max_epochs * 2 // 3:
        return hyperparameter["edge_final_loss"]
    else:
        return hyperparameter["edge_initial_loss"]


def get_edge_consistency_weight(epoch, max_epoch):
    """
    Compute the weight of the edge consistency loss using a sigmoid curve

    Parameters:
    - epoch: current training epoch
    - initial_weight: initial weight value, default 0.0001
    - final_weight: final stable weight value, default 0.1
    - start_epoch: epoch at which the weight starts changing, default 40
    - end_epoch: epoch at which the weight stops changing and stabilizes, default 160
    - center_epoch: center of the sigmoid curve, default 100 (where change is fastest)
    """
    start_epoch = max_epoch // 5
    end_epoch = max_epoch * 4 // 5
    center_epoch = max_epoch // 2
    initial_weight = hyperparameter["edge_initial_loss"]
    final_weight = hyperparameter["edge_final_loss"]

    # Keep the initial weight for the first start_epoch epochs
    if epoch <= start_epoch:
        return 0.0001

    # Keep the final weight after end_epoch
    if epoch >= end_epoch:
        return final_weight

    # Compute sigmoid curve parameters
    # Adjust k to control steepness; here it is computed automatically from the epoch range
    epoch_range = end_epoch - start_epoch
    k = 2.0 / epoch_range  # this value can be tuned for a more suitable rate of change

    # Map the current epoch into the sigmoid input range (0,1)
    x = (epoch - start_epoch) / epoch_range

    # Sigmoid curve formula
    # An adjusted formula is used so the curve starts at initial_weight and ends at final_weight
    weight = initial_weight + (final_weight - initial_weight) / (
            1 + np.exp(-k * (x * epoch_range - (center_epoch - start_epoch))))

    return weight


def calculate_weight(epoch, total_epochs):
    """
    Compute the dynamic weight, slowly rising from the initial value to a peak, then slowly decaying back to the initial value

    Parameters:
    - epoch: current training epoch
    - total_epochs: total number of training epochs
    - init_weight: initial weight value
    - peak_weight: peak weight value
    - peak_ratio: relative position of the peak in the total epochs (0.5 means the middle)
    - width_factor: controls curve width; smaller means narrower and more abrupt change
    """
    peak_ratio = 0.5
    width_factor = 0.3
    init_weight = hyperparameter["edge_initial_loss"]
    peak_weight = hyperparameter["edge_final_loss"]
    # Compute the peak position
    peak_epoch = total_epochs * peak_ratio

    # Compute the weight-change factor with a Gaussian function
    sigma = total_epochs * width_factor

    # Base Gaussian function: value 1 at peak_epoch, near 0 at epoch=1 and epoch=total_epochs
    weight_factor = np.exp(-0.5 * ((epoch - peak_epoch) / sigma) ** 2)

    # Compute curve values at the start and end points (usually near 0 but not exactly 0)
    start_factor = np.exp(-0.5 * ((1 - peak_epoch) / sigma) ** 2)
    end_factor = np.exp(-0.5 * ((total_epochs - peak_epoch) / sigma) ** 2)

    # Adjustment factor so the curve equals init_weight exactly at epoch=1 and epoch=total_epochs
    adjusted_factor = (weight_factor - start_factor) / (1 - start_factor)

    # Final weight computation: start at init_weight, increase to peak_weight, then decay back to init_weight
    return init_weight + (peak_weight - init_weight) * adjusted_factor


def edge_consistency_loss(preds, edge_index, clip_value=10.0):
    """
    Compute the edge consistency loss, encouraging adjacent nodes to have similar predictions

    Parameters:
    - preds: node probabilities predicted by the model (batch_size * num_nodes_per_graph, 2)
    - edge_index: edge indices (2, total_num_edges)
    - batch: batch index of the graph each node belongs to (batch_size * num_nodes_per_graph,)
    """
    # Get predictions of source and target nodes for each edge
    src, dst = edge_index
    pred_src = preds[src]
    pred_dst = preds[dst]

    # # 1. Logit clipping (prevent extreme values)
    # pred_src = torch.clamp(pred_src, -clip_value, clip_value)
    # pred_dst = torch.clamp(pred_dst, -clip_value, clip_value)
    # #
    # # 2. Layer normalization (stabilize the numeric range)
    # pred_src_norm = F.layer_norm(pred_src, pred_src.shape[1:])
    # pred_dst_norm = F.layer_norm(pred_dst, pred_dst.shape[1:])
    # Convert logits to probabilities
    pred_src_norm = torch.sigmoid(pred_src)
    pred_dst_norm = torch.sigmoid(pred_dst)

    # Compute the binary cross-entropy loss between adjacent nodes' predictions
    edge_loss = F.binary_cross_entropy_with_logits(
        pred_src_norm[:, 1],  # only consider predictions for class 1 (Trojan nodes)
        pred_dst_norm[:, 1].detach()  # use the target node's prediction as supervision
    )

    # # A symmetric loss could also be computed (bidirectional consistency)
    symmetric_loss = F.binary_cross_entropy_with_logits(
        pred_dst_norm[:, 1],
        pred_src_norm[:, 1].detach()
    )

    # return (edge_loss+symmetric_loss)/2
    return edge_loss


def symmetric_edge_loss(preds, edge_index):
    """Edge consistency loss with symmetric gradient propagation"""
    src, dst = edge_index
    pred_src = preds[src]
    pred_dst = preds[dst]

    # Convert logits to probabilities
    prob_src = torch.sigmoid(pred_src[:, 1])
    prob_dst = torch.sigmoid(pred_dst[:, 1])

    # Use MSE loss (more stable)
    mse_loss = F.mse_loss(prob_src, prob_dst)

    # Symmetric BCE could also be used, but numerical stability must be ensured
    bce_loss = F.binary_cross_entropy(prob_src, prob_dst) + F.binary_cross_entropy(prob_dst, prob_src)

    return bce_loss + mse_loss


from torch_geometric.utils import subgraph


def connected_subgraph_loss(logit, edge_index, threshold=0.5):
    """
    Compute the connected-subgraph loss, compatible with different PyG versions
    """
    preds = logit.argmax(dim=1)
    # Identify nodes predicted as Trojan
    malware_nodes = (preds > threshold).nonzero(as_tuple=True)[0]

    # Handle edge cases
    if len(malware_nodes) == 0:
        return torch.tensor(0.0, device=preds.device)
    if len(malware_nodes) == 1:
        return torch.tensor(1.0, device=preds.device)

    # Extract the subgraph of Trojan nodes
    sub_edge_index, _ = subgraph(malware_nodes, edge_index, relabel_nodes=True)

    # Compute connected components
    num_components, component = custom_connected_components(sub_edge_index, len(malware_nodes))

    # Compute the subgraph-size distribution
    unique_components, component_counts = torch.unique(component, return_counts=True)
    num_subgraphs = len(unique_components)

    # Compute the entropy penalty
    component_probs = component_counts.float() / component_counts.sum()
    entropy = -torch.sum(component_probs * torch.log(component_probs + 1e-8))

    # Compute the connectivity penalty
    connectivity_penalty = (num_subgraphs - 1) / max(1, len(malware_nodes) - 1)

    # Compute the density penalty
    if sub_edge_index.size(1) > 0:
        max_possible_edges = len(malware_nodes) * (len(malware_nodes) - 1)
        density = sub_edge_index.size(1) / max(max_possible_edges, 1)
        density_penalty = 1 - density
    else:
        density_penalty = 1.0

    # Combined loss
    loss = connectivity_penalty + density_penalty + 0.5 * entropy

    return loss


def custom_connected_components(edge_index, num_nodes):
    """Compute connected components using BFS"""
    component = torch.full((num_nodes,), -1, dtype=torch.long, device=edge_index.device)
    num_components = 0

    for node in range(num_nodes):
        if component[node] == -1:
            # BFS traversal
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


# ============================================================================
# Part 8: Single-epoch training entry point
# ============================================================================

def hard_neg_loss(node_out, y, ratio=1.0):
    """Compute CE only on "the k highest-scoring negative samples + all positive samples", where k = ratio * number of positive samples.

    In ordinary CE, 99.3% of negatives are easy samples that occupy almost the entire gradient;
    what determines success in the low-FPR regime is precisely that small subset of highest-scoring negatives.
    """
    p = torch.softmax(node_out.detach(), dim=-1)[:, 1]
    neg = y == 0
    pos = y == 1
    n_neg = int(neg.sum())
    n_pos = int(pos.sum())
    if n_neg == 0 or n_pos == 0:
        return torch.zeros((), device=node_out.device)
    k = max(1, min(n_neg, int(round(ratio * n_pos))))
    neg_idx = neg.nonzero().squeeze(1)
    top = neg_idx[torch.topk(p[neg], k).indices]
    sel = torch.zeros_like(neg)
    sel[top] = True
    sel |= pos
    return F.cross_entropy(node_out[sel], y[sel])


def neg_ceiling_loss(node_out, y, tau=0.95):
    """Negative-score upper-bound penalty: push benign nodes' predicted probabilities below tau.

    The common pathology of collapsed seeds is benign nodes pushed to p≈1.000: once the benign right tail saturates,
    the global threshold inverted at equal FPR is forced up to 0.99+, cutting off entire swaths of TC/TS positives.
    Cross-entropy cannot help here — it only requires negative probabilities to be near 0, not distinguishing "near"
    from "overtaking", and the 99.9% easy negatives dilute this small subset's gradient by a factor of 100,000.

    Here we directly penalize the portion by which negative samples exceed the margin corresponding to tau in logit space,
    averaging only over saturated nodes (denominator floored at 16 to avoid gradient explosions from a few saturated points).
    """
    neg = (y == 0)
    n_neg = int(neg.sum())
    if n_neg == 0:
        return node_out.new_zeros(())
    # d is monotonically equivalent to softmax(node_out)[:, 1], so the threshold can be given directly in logit space
    d = (node_out[:, 1] - node_out[:, 0])[neg]
    t = math.log(tau / (1.0 - tau))
    over = F.relu(d - t)
    n_over = (over > 0).sum()
    if int(n_over) == 0:
        return node_out.new_zeros(())
    return over.sum() / n_over.to(over.dtype).clamp(min=16.0)



# ============================================================================
# P0: training-time cluster-level auxiliary supervision (disabled by default)
# ----------------------------------------------------------------------------
# §45 diagnosis: high-scoring clusters with thr=0.99 / size>=4 have 5-fold AUC=1.0000 on **input features**,
# but on node-level scalar logits the two cluster classes have AUC≈0.077, meaning the cluster-level compositional pattern is compressed away per node.
# This loss uses "nodes within the same GT connected component share a representation prototype" as auxiliary supervision,
# making the latent representation carry patch-level structure; GT is used only during training, inference remains a single-model forward pass + node scores.
# ============================================================================
CL_W = float(os.environ.get("TS_CL_W", "0.0"))
CL_TAU = float(os.environ.get("TS_CL_TAU", "0.07"))
CL_A = int(os.environ.get("TS_CL_ANCHORS", "256"))
CL_NEG = int(os.environ.get("TS_CL_NEGS", "1024"))
CL_K = int(os.environ.get("TS_CL_K", "8"))
_cl_logged = [0]


def _gt_cluster_labels(y, edge_index, k=8):
    """Compute connected-component labels within positive subgraphs: scatter_reduce_(amin) on GPU propagates the minimum node index.

    PyG 2.5 has no connected_components; k rounds of bidirectional iteration (true cluster diameter <=10) suffice to converge.
    Different graphs are already disconnected in the concatenated batch, so no explicit split by graph_data.batch is needed.
    """
    n = y.numel()
    pos = (y == 1)
    lab = torch.arange(n, device=y.device, dtype=torch.long)
    src, dst = edge_index
    m = pos[src] & pos[dst]
    s, d = src[m], dst[m]
    if s.numel() == 0:
        return lab, pos
    INF = n
    for _ in range(k):
        t = torch.full((n,), INF, device=y.device, dtype=torch.long)
        t = t.scatter_reduce_(0, d, lab[s], reduce="amin", include_self=True)
        t = torch.minimum(lab, t)
        u = torch.full((n,), INF, device=y.device, dtype=torch.long)
        u = u.scatter_reduce_(0, s, t[d], reduce="amin", include_self=True)
        u = torch.minimum(t, u)
        if torch.equal(u, lab):
            lab = u
            break
        lab = u
    return lab, pos


def cluster_contrastive_loss(emb, y, edge_index):
    """Node latent representation -> predict which GT true-Trojan cluster prototype it belongs to (instance discrimination).

    Positive class = the prototype of the node's own cluster; negative classes = other cluster prototypes + randomly sampled benign nodes.
    No new modules/parameters are introduced; the gradient flows directly back to emb (i.e. the blocks output).
    """
    if CL_W <= 0:
        return emb.sum() * 0.0
    lab, pos = _gt_cluster_labels(y, edge_index, CL_K)
    pidx = pos.nonzero(as_tuple=False).view(-1)
    npos = int(pidx.numel())
    negi = (~pos).nonzero(as_tuple=False).view(-1)
    if npos < 2 or negi.numel() == 0:
        return emb.sum() * 0.0
    z = F.normalize(emb, dim=1)
    cid = lab[pidx]
    _, inv = torch.unique(cid, return_inverse=True)
    C = int(inv.max().item()) + 1
    H = z.size(1)
    cnt = torch.zeros(C, device=emb.device).index_add_(
        0, inv, torch.ones(npos, device=emb.device))
    psum = torch.zeros(C, H, device=emb.device).index_add_(0, inv, z[pidx])
    proto = F.normalize(psum / cnt.clamp(min=1.0).unsqueeze(1), dim=1)
    A = min(CL_A, npos)
    perm = torch.randperm(npos, device=emb.device)[:A]
    ai = pidx[perm]
    BN = min(CL_NEG, int(negi.numel()))
    nsel = negi[torch.randperm(int(negi.numel()), device=emb.device)[:BN]]
    logits = torch.cat([z[ai] @ proto.t(), z[ai] @ z[nsel].t()], dim=1) / CL_TAU
    return F.cross_entropy(logits, inv[perm])


def test_trace_step(model, test_loader_list, device, epoch, tag, trace_path,
                    oracle_path, best_score, record=None):
    """Test-set upper-bound reference: evaluate once, write details to disk, and save oracle weights when needed.

    This is an "upper-bound" definition: weights are selected by the composite test score, answering only "how good can the test set get"
    along the same training trajectory"; it must not replace validation-based selection. The upper bound is an optional artifact; any exception (including CUDA
    OOM) only prints a skip message and never interrupts training.

    Return (composite, epoch, best_score_after, saved_new_oracle)
    """
    try:
        _t0 = time.time()
        avg, detail = start_evaluate(model, test_loader_list, device,
                                     is_verify=False, record=None, epoch=epoch,
                                     return_detail=True)
        sec = time.time() - _t0
        try:
            torch.cuda.empty_cache()
        except Exception:
            pass
    except Exception as _e:
        print("[test] upper-bound evaluation failed, skipping (training continues): %r" % (_e,), flush=True)
        try:
            torch.cuda.empty_cache()
        except Exception:
            pass
        return -1.0, epoch, best_score, False

    sc = composite_score(avg)
    print("[test] epoch=%d macroF1=%.4f TPR=%.4f FPR=%.5f composite=%.4f (%.0fs) [upper-bound reference]"
          % (epoch, avg.get("F1_score", 0.0), avg.get("TPR", 0.0),
             avg.get("FPR", 0.0), sc, sec), flush=True)
    if record:
        record.write("[TEST upper bound][epoch:%d] %s\n" % (epoch, avg))
    if trace_path:
        try:
            os.makedirs(os.path.dirname(trace_path) or ".", exist_ok=True)
            with open(trace_path, "a", encoding="utf-8") as _f:
                _f.write(json.dumps({"tag": tag, "epoch": epoch, "macro": avg,
                                     "detail": detail, "sec": round(sec, 1)},
                                    ensure_ascii=False, default=float) + "\n")
        except Exception as _e:
            print("[test] failed to write details: %r" % (_e,), flush=True)
    if sc > best_score:
        torch.save(model.state_dict(), oracle_path)
        print("[test] new upper-bound high epoch=%d composite=%.4f -> %s"
              % (epoch, sc, os.path.basename(oracle_path)), flush=True)
        return sc, epoch, sc, True
    return sc, epoch, best_score, False


def start_train(train_model, train_loader, epoch, local_rank=None):
    # Initial learning rate
    lr_init = float(os.environ.get("TS_LR_INIT", "0.0005") or "0.0005")
    # Final learning rate
    lr_final = 0.0001
    # Total number of training epochs
    n = hyperparameter["epoch"] - 1
    weight_init = 1.5
    weight_final = 1
    # Compute the decay rate
    decay_rate = ((lr_init / lr_final) ** 2 - 1) / n
    weight_decay_rate = ((weight_init / weight_final) ** 2 - 1) / n

    weight_step = weight_init / np.sqrt(1 + weight_decay_rate * epoch)
    lr = lr_init / np.sqrt(1 + decay_rate * epoch)
    # lr = 0.0001
    # Cost-sensitive weighting: FP penalty >> FN penalty. Normalization makes mean(w)=1, keeping the loss scale consistent with the original CE.
    # The Bayesian decision threshold under these costs is tau* = c_fp/(c_fp+c_fn), given in closed form with no test-set probing needed.
    _cfp = float(os.environ.get("TS_FP_COST", "1.0"))
    _cfn = float(os.environ.get("TS_FN_COST", "1.0"))
    _csum = _cfp + _cfn
    weight = [2.0 * _cfp / _csum, 2.0 * _cfn / _csum]
    print("[cost] fp_cost=%.3f fn_cost=%.3f -> w=[%.4f, %.4f]  tau*=%.4f"
          % (_cfp, _cfn, weight[0], weight[1], _cfp / _csum))
    edge_weight = [1, 1]
    # print(lr, edge_weight)

    # params = [
    #     {'params': [], 'weight_decay': 1e-4},  # convolution layer weights
    #     {'params': [], 'weight_decay': 0}  # all biases
    # ]
    # for name, param in train_model.named_parameters():
    #     if 'bias' in name:
    #         params[1]['params'].append(param)
    #     else:
    #         params[0]['params'].append(param)
    # print(train_model.parameters())

    # ==== Optimizer switches (default Adam, verbatim equivalent to before patching) =========================
    # With TS_OPT=sgd, use SGD+Momentum; learning rate = TS_SGD_LR * (lr/lr_init),
    # i.e. follow the same sqrt decay curve as the Adam arm, changing only the scale and update rule.
    _wd = float(os.environ.get("TS_WEIGHT_DECAY", "0.0") or "0.0")
    _opt_name = os.environ.get("TS_OPT", "adam").strip().lower()
    if _opt_name == "sgd":
        _sgd_lr = float(os.environ.get("TS_SGD_LR", "0.1"))
        _sgd_mom = float(os.environ.get("TS_SGD_MOM", "0.9"))
        _nesterov = os.environ.get("TS_SGD_NESTEROV", "1") != "0"
        _scale = lr / lr_init
        _persist = os.environ.get("TS_SGD_PERSIST", "0") == "1"
        _cache = globals().setdefault("_TS_OPT_CACHE", {})
        if _persist and "sgd" in _cache:
            optimizer = _cache["sgd"]
            for _g in optimizer.param_groups:
                _g["lr"] = _sgd_lr * _scale
        else:
            optimizer = torch.optim.SGD(train_model.parameters(), lr=_sgd_lr * _scale,
                                        momentum=_sgd_mom, nesterov=_nesterov, weight_decay=_wd)
            if _persist:
                _cache["sgd"] = optimizer
        if int(epoch) <= 1:
            print("[opt] SGD lr0=%.4g mom=%.2f nesterov=%s persist=%s (epoch lr=%.6g)"
                  % (_sgd_lr, _sgd_mom, _nesterov, _persist, _sgd_lr * _scale), flush=True)
    else:
        _beta_lr_env = os.environ.get("TS_BETA_LR", "").strip()
        _beta_lr = float(_beta_lr_env) if _beta_lr_env else 0.0
        # ---- beta optimizer ablation switches (all off by default => verbatim equivalent to before patching) ----
        _beta_opt_name = os.environ.get("TS_BETA_OPT", "adam").strip().lower()
        _opt_persist = os.environ.get("TS_OPT_PERSIST", "0") == "1"
        _beta_lr_sched = os.environ.get("TS_BETA_LR_SCHED", "0") == "1"
        _ocache = globals().setdefault("_TS_OPT_CACHE", {})
        globals()["_BETA_OPT"] = None
        if _beta_lr > 0 and hasattr(train_model, "feature_expander"):
            _bp = train_model.feature_expander.beta
            _blr = _beta_lr * (lr / lr_init) if _beta_lr_sched else _beta_lr
            _backbone = [pp for pp in train_model.parameters() if pp is not _bp]
            if _beta_opt_name == "sgd":
                # Backbone remains Adam (excluding beta); beta uses separate SGD+momentum with step size proportional to |g|
                optimizer = torch.optim.Adam(
                    [{"params": _backbone, "lr": lr}],
                    lr=lr, weight_decay=_wd)
                if _opt_persist and "beta_sgd" in _ocache:
                    _bo = _ocache["beta_sgd"]
                    _bo.param_groups[0]["lr"] = _blr
                else:
                    _bo = torch.optim.SGD(
                        [_bp], lr=_blr,
                        momentum=float(os.environ.get("TS_BETA_SGD_MOM", "0.9")))
                    if _opt_persist:
                        _ocache["beta_sgd"] = _bo
                globals()["_BETA_OPT"] = _bo
            else:
                if _opt_persist and "adam_beta" in _ocache:
                    optimizer = _ocache["adam_beta"]
                    optimizer.param_groups[0]["lr"] = lr
                    optimizer.param_groups[1]["lr"] = _blr
                else:
                    optimizer = torch.optim.Adam([
                        {"params": _backbone, "lr": lr},
                        {"params": [_bp], "lr": _blr},
                    ], lr=lr, weight_decay=_wd)
                    if _opt_persist:
                        _ocache["adam_beta"] = optimizer
            if int(epoch) <= 1:
                if _beta_opt_name == "adam" and not _opt_persist and not _beta_lr_sched:
                    print("[opt] beta independent lr=%.6g (backbone lr=%.6g)" % (_beta_lr, lr), flush=True)
                else:
                    print("[opt] beta opt=%s lr=%.6g sched=%s persist=%s (backbone lr=%.6g)"
                          % (_beta_opt_name, _blr, _beta_lr_sched, _opt_persist, lr), flush=True)
        else:
            _OptCls = torch.optim.AdamW if _opt_name == "adamw" else torch.optim.Adam
            optimizer = _OptCls(train_model.parameters(), lr=lr, weight_decay=_wd)
            if int(epoch) <= 1:
                print("[reg] opt=%s weight_decay=%.4g ffn_drop=%s cls_drop=%s"
                      % (_opt_name, _wd,
                         os.environ.get("TS_FFN_DROPOUT", "0.1") or "0.1",
                         os.environ.get("TS_CLS_DROPOUT", "0.1") or "0.1"), flush=True)
    # =========================================================================
    weight = torch.from_numpy(np.array(weight)).float().to(local_rank)
    edge_weight = torch.from_numpy(np.array(edge_weight)).float().to(local_rank)
    graph_weight = torch.from_numpy(np.array([1, 1])).float().to(local_rank)
    # print(weight)
    _ls = float(os.environ.get("TS_LABEL_SMOOTHING", "0.0"))
    if _ls > 0:
        print("[ls] label_smoothing=%.4f" % _ls)
    criterion = torch.nn.CrossEntropyLoss(weight=weight, label_smoothing=_ls).to(local_rank)  # define a loss function using cross-entropy
    edge_criterion1 = torch.nn.CrossEntropyLoss().to(local_rank)  # define a loss function using cross-entropy
    edge_criterion2 = torch.nn.CrossEntropyLoss().to(local_rank)  # define a loss function using cross-entropy
    # text_criterion = torch.nn.CrossEntropyLoss().to(local_rank)  # define a loss function using cross-entropy
    Adaptive_criterion = AdaptivePenaltyLoss(base_loss_weight=1.0, fp_init_penalty=0.01, fn_init_penalty=0.01).to(
        local_rank)
    # edge_Adaptive_criterion = AdaptivePenaltyLoss(base_loss_weight=0.001, fp_init_penalty=0.1,fn_init_penalty=0.001).to(local_rank)

    train_model.train()
    total_loss = 0
    _sat_cnt = 0          # number of negative samples with p>tau in this epoch
    _neg_cnt = 0          # total number of negative samples in this epoch
    for graph_data in train_loader:
        graph_data = graph_data.to(local_rank)
        node_out, text_out, edge_out = None, None, None,

        out = train_model(graph_data)
        # out, graph_out, edge_out = train_model(graph_data)
        # out = cluster(out)
        _aux_outs = ()
        if _MULTI_K and isinstance(out, tuple) and len(out) >= 5:
            node_out, _aux_outs = out[0], tuple(out[1:])
        elif len(out) == 2:
            node_out, edge_out = out
        elif len(out) == 3:
            node_out, text_out, edge_out = out
        else:
            node_out = out[0]

        optimizer.zero_grad()
        if globals().get("_BETA_OPT", None) is not None:
            globals()["_BETA_OPT"].zero_grad()

        if BAL and hasattr(graph_data, "batch") and graph_data.batch is not None:
            # Average CE per graph, then average over graphs: each circuit is equally weighted
            _nll = -F.log_softmax(node_out, dim=1).gather(
                1, graph_data.y.view(-1, 1)).view(-1)
            _b = graph_data.batch
            _ng = int(_b.max()) + 1
            _sum = torch.zeros(_ng, device=_nll.device).index_add_(0, _b, _nll)
            _cnt = torch.zeros(_ng, device=_nll.device).index_add_(
                0, _b, torch.ones_like(_nll))
            loss = (_sum / _cnt.clamp(min=1.0)).mean()
        else:
            loss = criterion(node_out, graph_data.y)
        if _aux_outs:
            # Multi-classifier readout: all heads supervise each node with equal weight; the backbone receives the average of the heads' gradients.
            _aux_loss = sum(criterion(_h, graph_data.y) for _h in _aux_outs) / float(len(_aux_outs))
            loss = loss + _aux_loss
        if PAUC_A > 0:
            loss = loss + PAUC_A * hard_neg_loss(node_out, graph_data.y)
        if NCEIL > 0:
            loss = loss + NCEIL * neg_ceiling_loss(node_out, graph_data.y, tau=NCEIL_TAU)
            with torch.no_grad():
                _p1 = torch.softmax(node_out.detach(), dim=1)[:, 1]
                _neg = graph_data.y == 0
                _neg_cnt += int(_neg.sum())
                _sat_cnt += int((_p1[_neg] > NCEIL_TAU).sum())
        # Compute the KL divergence loss
        # pred_node = F.softmax(node_out,dim=1)
        # kl_loss = F.kl_div(pred_node.log(), graph_data.y, reduction='batchmean')

        # if epoch > 2:
        #     loss = Hybrid_criterion(node_out, graph_data.y)
        # loss = Adaptive_criterion(node_out, graph_data.y)
        # l1_reg = sum(p.abs().sum() for p in train_model.parameters())  # L1 regularization
        # # loss = loss + self.hyperparameter['l1_lambda'] * l1_norm
        # l2_reg = sum(p.pow(2.0).sum() for p in train_model.parameters())  # L2 regularization

        # struct_loss = batch_structural_consistency_loss(node_out, graph_data.edge_index, batch=graph_data.batch)
        # laplacian_loss = batch_laplacian_smoothing_loss(node_out, graph_data.edge_index, batch=graph_data.batch)

        # # Compute the L1 regularization term
        l1_reg = torch.tensor(0., requires_grad=True)
        for name, param in train_model.named_parameters():
            if 'weight' in name:
                l1_reg = l1_reg + torch.norm(param, 1)
        l1_reg = hyperparameter["l1_lambda"] * l1_reg
        #
        # # Compute the L2 regularization term
        l2_reg = torch.tensor(0., requires_grad=True)
        for name, param in train_model.named_parameters():
            if 'weight' in name:
                l2_reg = l2_reg + torch.norm(param, 2) ** 2
        l2_reg = hyperparameter["l2_lambda"] * l2_reg
        # 2. Compute the edge consistency loss
        # edge_loss = edge_consistency_loss(node_out, graph_data.edge_index)
        src, dst = graph_data.edge_index
        pred_src = node_out[src]
        pred_dst = node_out[dst]
        y_src = graph_data.y[src]
        y_dst = graph_data.y[dst]
        edge_loss = edge_criterion1(pred_src, y_src) + edge_criterion2(pred_dst, y_dst)
        # edge_loss2 = edge_consistency_loss(node_out, graph_data.edge_index)
        # edge_loss2 = symmetric_edge_loss(node_out, graph_data.edge_index)
        # subgraph_loss = connected_subgraph_loss(node_out, graph_data.edge_index)
        edge_weight = (math.sin(epoch / 10 - math.pi / 2) + 2) * hyperparameter[
            "edge_initial_loss"]  # get_edge_weight(epoch, hyperparameter["epoch"])
        # edge_weight = (1.0 / sum(graph_data.y.tolist()))
        if CMREG_W > 0:
            # Anti-common-mode: if a benign node has high-scoring neighbors, false positives are clustering (snowballing), so penalize directly
            _p1 = torch.softmax(node_out, dim=1)[:, 1]
            _src, _dst = graph_data.edge_index
            _nb = torch.zeros_like(_p1).scatter_reduce(
                0, _src, _p1[_dst], reduce="amax", include_self=True)
            _nb = _nb.scatter_reduce(
                0, _dst, _p1[_src], reduce="amax", include_self=True)
            _ben = (graph_data.y == 0)
            if int(_ben.sum()) > 0:
                loss = loss + CMREG_W * F.relu(_nb[_ben] - CMREG_TAU).mean()
        if V3_RANK_W > 0:
            _m = node_out[:, 1] - node_out[:, 0]
            _posm = (graph_data.y == 1)
            if int(_posm.sum()) > 0 and int((~_posm).sum()) > 0:
                _sp = _m[_posm]
                _sn = _m[~_posm]
                _gi = torch.randint(0, _sp.numel(), (V3_RANK_N,), device=_sp.device)
                _gj = torch.randint(0, _sn.numel(), (V3_RANK_N,), device=_sn.device)
                loss = loss + V3_RANK_W * F.softplus(_sn[_gj] - _sp[_gi]).mean()
        if V3_FP_W > 0:
            _p1v = torch.softmax(node_out, dim=1)[:, 1]
            _posv = (graph_data.y == 1)
            if int(_posv.sum()) > 0 and int((~_posv).sum()) > 0:
                _neg = _p1v[~_posv]
                _kk = max(1, int(_neg.numel() * V3_FP_TOPF))
                _neg = torch.topk(_neg, _kk).values
                loss = loss + V3_FP_W * _neg.pow(2).mean()
        if V3_ISO_W > 0:
            _pi = torch.softmax(node_out, dim=1)[:, 1]
            _ei = graph_data.edge_index
            _nn = _pi.numel()
            _one = torch.ones(_ei.shape[1], device=_pi.device, dtype=_pi.dtype)
            _deg = torch.zeros(_nn, device=_pi.device, dtype=_pi.dtype)
            _deg = _deg.index_add_(0, _ei[0], _one).index_add_(0, _ei[1], _one)
            _nb = torch.zeros(_nn, device=_pi.device, dtype=_pi.dtype)
            _nb = _nb.index_add_(0, _ei[0], _pi[_ei[1]]).index_add_(0, _ei[1], _pi[_ei[0]])
            _near = _nb / _deg.clamp(min=1.0)
            _iso = F.relu(_pi - _near)
            if V3_ISO_NEGONLY:
                _nm = (graph_data.y == 0)
                if int(_nm.sum()) > 0:
                    _iso = _iso[_nm]
            loss = loss + V3_ISO_W * _iso.mean()
        loss = loss + edge_loss * hyperparameter[
            "edge_initial_loss"] + l1_reg + l2_reg  # edge_loss2 * hyperparameter["edge_initial_loss"]  # Add L1 and L2 regularization to the loss function
        # if hyperparameter["graph_loss"] > 0:
        #     graph_loss = text_criterion(text_out, graph_data.textLabel)
        #     loss += graph_loss * hyperparameter["graph_loss"]
        # if hyperparameter["edge_loss"] > 0:
        #     edge_loss = edge_criterion(edge_out, graph_data.edge_y)
        #     # loss += edge_loss * hyperparameter["edge_loss"]
        #     loss += edge_loss
        # + graph_regularization(data.edge_index, data.x))
        if CL_W > 0 and hasattr(train_model, "_last_emb"):
            _cl_aux = cluster_contrastive_loss(
                train_model._last_emb, graph_data.y, graph_data.edge_index)
            loss = loss + CL_W * _cl_aux
            if epoch == 1 and _cl_logged[0] == 0:
                _cl_logged[0] = 1
                print("[cl] W=%.4g tau=%.4g A=%d neg=%d K=%d | first aux=%.5f" %
                      (CL_W, CL_TAU, CL_A, CL_NEG, CL_K, float(_cl_aux.detach())))
        loss.backward()
        optimizer.step()
        if globals().get("_BETA_OPT", None) is not None:
            globals()["_BETA_OPT"].step()
        total_loss += loss.item()
    # print(len(train_data))
    if NCEIL > 0 and epoch % 5 == 0 and _neg_cnt > 0:
        print("[nceil] epoch=%d sat=%d/%d (%.4f%%)" %
              (epoch, _sat_cnt, _neg_cnt, 100.0 * _sat_cnt / _neg_cnt))
    return total_loss / len(train_loader)


def manual_intervention(pred_list, edge_input: dict, edge_output: dict):
    # More accurate expert knowledge should also be considered to improve model accuracy
    # edge_input: dict where each node is a key and the value is the set of sources of all edges pointing to that key
    # edge_output: dict where each node is a key and the value is the set of targets of all edges outgoing from that key
    pred_tensor = torch.tensor(pred_list)
    trojan_pred = torch.nonzero(pred_tensor).squeeze()
    # If the result is a scalar, convert it to a list
    # if trojan_pred.dim() == 0:
    #     trojan_pred = [trojan_pred.item()]
    # else:
    #     trojan_pred = trojan_pred.tolist()

    # print(trojan_pred)
    for i in range(len(trojan_pred)):
        left = edge_input[trojan_pred[i]]
        right = edge_output[trojan_pred[i]]
        left = tensor(left)
        right = tensor(right)
        if sum(pred_tensor[left]) == 0 and sum(pred_tensor[right]) == 0:
            pred_tensor[trojan_pred[i]] = 0  # correction
    return pred_tensor


def single(train=True, path=None):
    # Result root directory: prefer TS_RESULT_DIR, then <project root>/train/runs
    if path is None:
        path = os.environ.get("TS_RESULT_DIR") or os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs")
    if not path.endswith("/"):
        path += "/"
    # os.environ['CUDA_VISIBLE_DEVICES'] = '0,1,2,3,4,5,6'
    parser = argparse.ArgumentParser()
    parser.add_argument('--seed', type=int)
    parser.add_argument('--nproc_per_node', type=int)
    parser.add_argument('--nnode', type=int)
    parser.add_argument('--node_rank', type=int)
    parser.add_argument('--hidden', type=int)
    parser.add_argument('--encoder_layer', type=int)
    parser.add_argument('--transformer_layer', type=int)
    parser.add_argument('--transformer_head', type=int)
    parser.add_argument('--dim_feedforward', type=int)
    parser.add_argument('--k', type=int)
    parser.add_argument('--device', type=int, default=3, help='GPU index used for training/evaluation (cuda:N)')
    parser.add_argument('--train-data', type=int, nargs='+', default=[253, 231, 232],
                        help='Training-set index list, default [253,231,232] (253= newly generated OC + historical 231,232)')
    parser.add_argument('--ffn_dropout', type=float, default=None)
    parser.add_argument('--ffn2_dropout', type=float, default=None)
    parser.add_argument('--cls_dropout', type=float, default=None)
    parser.add_argument('--act', type=str, default=None,
                        help='attention/projection activation: leakyrelu|relu|gelu|silu|none')
    parser.add_argument('--tag', type=str, default='')
    parser.add_argument('--epochs', type=int, default=None)
    parser.add_argument('--bal', type=int, default=0)
    parser.add_argument('--paucl', type=float, default=0.0)
    parser.add_argument('--stdv', type=str, default='log')
    parser.add_argument('--het', type=str, default='none')
    parser.add_argument('--nceil', type=float, default=0.0,
                        help='Penalty weight for the upper bound on negative-sample scores, 0=off')
    parser.add_argument('--nceil_tau', type=float, default=0.95,
                        help='Upper-bound threshold; penalize negative samples only when p>tau')
    parser.add_argument('--diff_k', type=int, default=0, help='Number of neighborhood max-diffusion steps after the output layer')
    parser.add_argument('--diff_a', type=float, default=0.5, help='Diffusion strength')
    parser.add_argument('--cmreg', type=float, default=0.0, help='Anti-common-mode regularization weight')
    parser.add_argument('--cmreg_tau', type=float, default=0.5)
    parser.add_argument('--hp_fpr', type=float, default=0.05, help='Benign FPR target used for model selection (%%)')
    parser.add_argument('--hp_kmin', type=int, default=4)
    parser.add_argument('--prop_a', type=float, default=0.7)
    parser.add_argument('--prop_r', type=int, default=4)
    # Get the full path of the current Python file
    file_path = os.path.abspath(__file__)
    # Get the filename
    # file_name = os.path.basename(file_path[:-3])
    args = parser.parse_args()
    device = torch.device(f'cuda:{args.device}')
    args.seed = args.seed if args.seed is not None else hyperparameter["seed"]
    args.device = device
    args.is_train = train
    args.base_file = os.path.basename(file_path[:-3])
    if getattr(args, 'tag', ''):
        args.base_file = args.base_file + "_" + args.tag
    global ACT_NAME, CLS_DROPOUT, FFN2_DROPOUT
    if args.hidden is not None: hyperparameter["initial_hidden"] = args.hidden
    if args.encoder_layer is not None: hyperparameter["encoder_layer"] = args.encoder_layer
    if args.transformer_layer is not None: hyperparameter["transformer_layer"] = args.transformer_layer
    if args.transformer_head is not None: hyperparameter["transformer_head"] = args.transformer_head
    if args.dim_feedforward is not None: hyperparameter["dim_feedforward"] = args.dim_feedforward
    if args.ffn_dropout is not None: hyperparameter["ffn_dropout"] = args.ffn_dropout
    if args.epochs is not None: hyperparameter["epoch"] = args.epochs
    if args.act is not None: ACT_NAME = args.act
    global BAL, PAUC_A, STD_MODE
    BAL = bool(args.bal)
    # env fallback: _run_band8's CLI is fixed, so ablations can only be injected via --env
    if os.environ.get("TS_PAUCL"):
        args.paucl = float(os.environ["TS_PAUCL"])
    PAUC_A = float(args.paucl)
    STD_MODE = args.stdv
    global HET
    HET = args.het
    print("[het] HET=%s" % HET)
    print("[tail] BAL=%s PAUC_A=%s STD=%s" % (BAL, PAUC_A, STD_MODE))
    global NCEIL, NCEIL_TAU
    if os.environ.get("TS_NCEIL"):
        args.nceil = float(os.environ["TS_NCEIL"])
    if os.environ.get("TS_NCEIL_TAU"):
        args.nceil_tau = float(os.environ["TS_NCEIL_TAU"])
    NCEIL = float(args.nceil)
    NCEIL_TAU = float(args.nceil_tau)
    global DIFF_K, DIFF_A, CMREG_W, CMREG_TAU, HP_FPR, HP_KMIN, HP_PROP_A, HP_PROP_R
    DIFF_K = int(args.diff_k)
    DIFF_A = float(args.diff_a)
    CMREG_W = float(args.cmreg)
    CMREG_TAU = float(args.cmreg_tau)
    HP_FPR = float(args.hp_fpr)
    HP_KMIN = int(args.hp_kmin)
    HP_PROP_A = float(args.prop_a)
    HP_PROP_R = int(args.prop_r)
    print("[hp] diff_k=%d a=%.2f cmreg=%.3f tau=%.2f | selection criterion FPR<=%.3f%% k>=%d | scoring propagation a=%.2f r=%d"
          % (DIFF_K, DIFF_A, CMREG_W, CMREG_TAU, HP_FPR, HP_KMIN, HP_PROP_A, HP_PROP_R))
    print("[nceil] weight=%.4f tau=%.3f" % (NCEIL, NCEIL_TAU))
    print("[v2] beta=%.2f clamp[%.1f,%.1f] feat=%d vstruct=%d attn=%d head=%d score=%s w_rec=%.2f"
          % (V2_BETA_INIT, V2_BETA_MIN, V2_BETA_MAX, V2_FEAT, V2_VSTRUCT,
             V2_ATTN, V2_HEAD, V2_SCORE, V2_W_REC))
    if args.cls_dropout is not None: CLS_DROPOUT = args.cls_dropout
    if args.ffn2_dropout is not None: FFN2_DROPOUT = args.ffn2_dropout
    args.hidden = hyperparameter["initial_hidden"]
    args.encoder_layer = hyperparameter["encoder_layer"]
    args.transformer_layer = hyperparameter["transformer_layer"]
    args.transformer_head = hyperparameter["transformer_head"]
    args.dim_feedforward = hyperparameter["dim_feedforward"]
    args.epoch = hyperparameter["epoch"]
    args.model_basePath = path
    # print(path)
    single_train(args)


def find_common_successor(edge_index, candidate_nodes, max_distance=3):
    """
    Find common successors of candidate nodes and filter out false positives

    Parameters:
    edge_index: directed-graph adjacency matrix [2, E]
    candidate_nodes: list of nodes initially classified as 1
    max_distance: maximum allowed structural distance (shortest-path length threshold)

    Returns:
    common_successor: common successor node (if it exists and is unique)
    true_positives: list of true-positive nodes after filtering
    """
    import networkx as nx
    from torch_geometric.utils import to_networkx
    import matplotlib.pyplot as plt

    # Build the directed graph
    # G = to_networkx(edge_index, to_undirected=False)
    # Create a simple directed graph
    G = nx.DiGraph()
    # Add nodes
    # G.add_nodes_from(list(range(node_num)))
    # Convert to the list of (source, target) tuples required by NetworkX
    edges = list(zip(edge_index[0].tolist(), edge_index[1].tolist()))
    # for e in edge_tuples:
    #     print(e, g_node[e[0]], '->', g_node[e[1]])
    # Add edges
    G.add_edges_from(edges)
    # print("all nodes:", list(G.nodes()))  # output: [0, 1, 2, 100, 200]
    # print(G)
    # # Print basic graph information
    # print(f"node count: {G.number_of_nodes()}")
    # print(f"edge count: {G.number_of_edges()}")
    # print(f"node list: {list(G.nodes()).sort()}")

    # Visualize the graph (optional)
    # plt.figure(figsize=(12, 10))
    # pos = nx.spring_layout(G, k=0.15, iterations=20)  # layout algorithm
    # nx.draw_networkx_nodes(G, pos, node_size=500, node_color='lightblue')
    # nx.draw_networkx_edges(G, pos, arrows=True, arrowsize=20, width=1.0, edge_color='gray')
    # nx.draw_networkx_labels(G, pos, font_size=10, font_family='sans-serif')
    # plt.title("directed graph structure")
    # plt.axis('off')
    # plt.tight_layout()
    # plt.show()

    # candidate_nodes = list(set(candidate_nodes))  # deduplicate

    if not candidate_nodes:
        return None, []

    # Initial candidate node set
    current_nodes = set(candidate_nodes)
    trace = [list(current_nodes)]  # record the iteration process

    merge_result = {}  # record the set of nodes that can be merged by each common successor
    result_merge = {}  # record the ... corresponding to each node
    successor = {}
    for i in range(max_distance):
        # Iteratively compute the direct successors of nodes at each level
        # print("current_nodes:", current_nodes)
        next_node = set()
        for node in current_nodes:
            if node not in successor:
                # merge_result[node] = {node}
                successor[node] = {node}
                successor[node].update(set(G.successors(node)))
        # print("successor:", successor)
        # Determine whether any duplicate sets exist among the current successor-node sets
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
        # print(merge_result)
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
    # print(merge_set)
    pred = [0 for _ in range(len(G.nodes))]
    for value in merge_set:
        pred[value] = 1
    return pred


import graphviz
# import random
# import os
from typing import Dict, List, Tuple, Optional, Union


if __name__ == "__main__":
    single(train=True)
