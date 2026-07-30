"""
trojanNodeData_creator - Gate-Level Netlist GNN Dataset Construction Module
============================================================================

Overview:
    Parses Verilog gate-level netlist files into PyTorch Geometric graph data
    structures, supporting batch construction and text embedding encoding for
    multiple hardware Trojan datasets.

Core Components:
    - DatasetConfig         : Dataset path configuration (centralized path constants)
    - TextEmbeddingEncoder  : Text embedding encoder (LLM model loading and inference)
    - GraphDataBuilder      : Graph data builder (netlist -> PyG Data)
    - gateNetlistDataset    : PyG InMemoryDataset subclass (dataset entry point)

Dependencies:
    This module depends on parseNetlist for low-level netlist parsing.

Usage Example:
    >>> dataset = gateNetlistDataset(root=1)  # Load DynamicHT_trusthub dataset
    >>> print(len(dataset), dataset.num_features)
"""

import random
import os
from typing import List, Tuple, Optional

import torch
from torch_geometric.data import Data, InMemoryDataset
from scipy.sparse import csr_matrix
from torch_geometric.utils import from_scipy_sparse_matrix

import parseNetlist


# ==============================================================================
# Part 1: Global Configuration
# ==============================================================================

class DatasetConfig:
    """Dataset path configuration class.

    Centralizes all dataset-related path constants to avoid hardcoded paths
    scattered throughout the codebase.
    Note: All paths point to actual storage locations on the remote GPU server.

    Attributes:
        BASE_PATH: Root directory for processed datasets.
        LLM_MODEL_PATH_GPU: LLM model path for GPU environment.
        LLM_MODEL_PATH_CPU: LLM model path for CPU fallback environment.
        LLM_DEVICE_ID: GPU device ID for text encoding.
    """

    # Root directory for processed datasets (dataset3: added switching activity for new aggregation algorithm)
    BASE_PATH = "/home/xzj/GNN_xzj/NET4RNT/Dataset/"

    # LLM text embedding model paths
    LLM_MODEL_PATH_GPU = "/home/xzj/GNN_xzj/Paper3_LLM4HS/llm/models"
    LLM_MODEL_PATH_CPU = "/home/xzj/GNN_xzj/CCS2025/llm/models"
    LLM_DEVICE_ID = 6

    # Dataset ID -> Name mapping
    DATASET_NAMES = {
        # --- DynamicHT series (complete dynamic Trojans, with text embeddings) ---
        0: "DynamicHTall_rnt_insertThreshold(0.15_0.25)",
        1: "DynamicHTall_old_insertThreshold(0.15_0.25)",
        2: "DynamicHT_trusthub",
        3: "DynamicHT_rnt",
        4: "DynamicHT_TC_c2670",
        5: "DynamicHT_TC_c3540",
        6: "DynamicHT_TC_c5315",
        7: "DynamicHT_TC_c6288",
        8: "DynamicHT_TC_s13207",
        9: "DynamicHT_TC_s1423",
        10: "DynamicHT_TC_s15850",
        11: "DynamicHT_TC_s35932",
        12: "DynamicHT_TS_s13207",
        13: "DynamicHT_TS_s1423",
        14: "DynamicHT_TS_s15850",
        15: "DynamicHT_TS_s35932",
        16: "DynamicHT_RS232",
        17: "DynamicHT_Attrition_s15850",
        18: "DynamicHT_Attrition_s13207",
        19: "DynamicHT_Attrition_c6288",
        20: "DynamicHT_Attrition_c7552",
        21: "DynamicHT_Attrition_aes",
        22: "DynamicHT_ISCAS_IWLS_dc",
        23: "DynamicHT_EFPL_dc",
    }

    # Dataset name -> Raw Verilog netlist directory mapping (used during process phase)
    RAW_NETLIST_PATHS = {
        # --- DynamicHT series raw paths ---
        "DynamicHTall_rnt_insertThreshold(0.15_0.25)": "/home/xzj/TrojanScope/data/rnt",
        "DynamicHTall_old_insertThreshold(0.15_0.25)": "/home/xzj/TrojanScope/data/old",
        "DynamicHT_trusthub": "/home/xzj/GNN_xzj/NET4RNT/data/trusthubHT2",
        "DynamicHT_rnt": "/home/xzj/GNN_xzj/NET4RNT/data/newRareHT/",
        "DynamicHT_ISCAS_IWLS_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
        "DynamicHT_EFPL_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",
        "DynamicHT_Attrition_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
        "DynamicHT_Attrition_c7552": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
        "DynamicHT_Attrition_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
        "DynamicHT_Attrition_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
        "DynamicHT_Attrition_aes": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/aes_final_set1",
        "DynamicHT_TC_c2670": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
        "DynamicHT_TC_c3540": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
        "DynamicHT_TC_c5315": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
        "DynamicHT_TC_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
        "DynamicHT_TC_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
        "DynamicHT_TC_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
        "DynamicHT_TC_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
        "DynamicHT_TC_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
        "DynamicHT_TS_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
        "DynamicHT_TS_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
        "DynamicHT_TS_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
        "DynamicHT_TS_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
        "DynamicHT_RS232": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",
    }

    @classmethod
    def get_dataset_name(cls, dataset_id: int) -> str:
        """Get dataset name by ID."""
        return cls.DATASET_NAMES[dataset_id]

    @classmethod
    def get_raw_path(cls, dataset_name: str) -> str:
        """Get raw netlist directory path by dataset name."""
        return cls.RAW_NETLIST_PATHS[cls.BASE_PATH + dataset_name]


# Backward compatibility: retain original module-level variables
path = DatasetConfig.BASE_PATH
new_dataPath = DatasetConfig.DATASET_NAMES


# ==============================================================================
# Part 2: Graph Structure Utility Functions
# ==============================================================================

def _build_k_order_edges(edge: torch.Tensor, edge_feature: list, index_edge: list,
                         node_embedding: torch.Tensor) -> tuple:
    """Build supplementary edge set from the 3-order reachability matrix.

    Based on the cube of the original adjacency matrix, identifies all node pairs
    that are 3-hop reachable but not in the original first-order edge set,
    and constructs edge features (source/target gate type one-hot encoding + zero padding).

    Args:
        edge: Original edge index tensor, shape (2, num_edges).
        edge_feature: Edge feature list (appended in-place).
        index_edge: Edge index string list (appended in-place).
        node_embedding: Node embedding tensor, shape (num_nodes, feature_dim).

    Returns:
        (edge_set, edge_feature_tensor): Updated edge index and edge feature tensors.
    """
    node_size = len(node_embedding)
    edge_feature = edge_feature.tolist()
    edge_set = edge.t().tolist()

    # Build sparse adjacency matrix and compute 3-order reachability matrix
    value = torch.ones(len(edge[0])).numpy()
    row_array, col_array = edge.cpu().numpy()
    adj_csr = csr_matrix((value, (row_array, col_array)), shape=(node_size, node_size))
    k_adj = (adj_csr ** 3).transpose()  # 3-order reachability matrix (transposed to match direction)
    k_edge, _ = from_scipy_sparse_matrix(k_adj)
    k_edge = k_edge.t().tolist()

    # Filter new edges not in the original edge set and construct corresponding edge features
    new_edge = []
    for e in k_edge:
        if e not in edge_set:
            new_edge.append(e)
            edge_feature.append(
                node_embedding[e[0]][:5].tolist()
                + [0] * (len(edge_feature[0]) - 10)
                + node_embedding[e[1]][:5].tolist()
            )
            index_edge.append(f'{e[0]}_{e[1]}')

    edge_set = edge_set + new_edge
    edge_set = torch.tensor(edge_set, dtype=torch.long)
    edge_feature = torch.tensor(edge_feature, dtype=torch.float)
    return edge_set.t(), edge_feature


# ==============================================================================
# Part 3: Text Embedding Encoding
# ==============================================================================

class TextEmbeddingEncoder:
    """Text embedding encoder.

    Uses a pretrained language model (HuggingFace) to perform Mean Pooling encoding
    on gate-level text descriptions, generating fixed-dimensional sentence vectors
    as text features for graph nodes.

    Encoding Pipeline:
        Gate-level text -> Tokenize -> Forward -> Mean Pooling -> L2 Normalize -> Sentence vector

    Fault Tolerance:
        If GPU loading fails, automatically falls back to CPU mode (using backup model path).
    """

    @staticmethod
    def _mean_pooling(model_output, attention_mask: torch.Tensor) -> torch.Tensor:
        """Mean Pooling - Weighted average of token embeddings using attention_mask."""
        token_embeddings = model_output[0]
        input_mask_expanded = attention_mask.unsqueeze(-1).expand(token_embeddings.size()).float()
        return torch.sum(token_embeddings * input_mask_expanded, 1) / torch.clamp(
            input_mask_expanded.sum(1), min=1e-9)

    @classmethod
    def encode(cls, gate_str_list: list) -> torch.Tensor:
        """Encode a list of gate-level text descriptions.

        Args:
            gate_str_list: List of gate-level text descriptions (each element describes one logic gate instance).

        Returns:
            Text embedding tensor, shape (len(gate_str_list), embedding_dim), L2 normalized.
        """
        from transformers import AutoTokenizer, AutoModel
        import torch.nn.functional as F

        try:
            # Attempt GPU inference
            device = torch.device(f'cuda:{str(DatasetConfig.LLM_DEVICE_ID)}')
            model_save_path = DatasetConfig.LLM_MODEL_PATH_GPU
            model = AutoModel.from_pretrained(model_save_path, local_files_only=True).to(device)
            tokenizer = AutoTokenizer.from_pretrained(model_save_path, local_files_only=True)

            result = []
            for gate in gate_str_list:
                encoded_input = tokenizer(gate, padding=True, truncation=True, return_tensors='pt').to(device)
                with torch.no_grad():
                    model_output = model(**encoded_input)
                sentence_embeddings = cls._mean_pooling(model_output, encoded_input['attention_mask'])
                result.append(sentence_embeddings)

            sentence_embeddings = torch.cat(tuple(result), dim=0)
            sentence_embeddings = F.normalize(sentence_embeddings, p=2, dim=1)
            print(sentence_embeddings)
            return sentence_embeddings.to("cpu")

        except Exception as e:
            # GPU failed, fall back to CPU
            print(f'Error occurred: {e}, falling back to CPU')
            model_save_path = DatasetConfig.LLM_MODEL_PATH_CPU
            model = AutoModel.from_pretrained(model_save_path, local_files_only=True)
            tokenizer = AutoTokenizer.from_pretrained(model_save_path, local_files_only=True)

            encoded_input = tokenizer(gate_str_list, padding=True, truncation=True, return_tensors='pt')
            with torch.no_grad():
                model_output = model(**encoded_input)
            sentence_embeddings = cls._mean_pooling(model_output, encoded_input['attention_mask'])
            sentence_embeddings = F.normalize(sentence_embeddings, p=2, dim=1)
            print(sentence_embeddings)
            return sentence_embeddings.to("cpu")


# Backward compatibility: retain original function interface
def _text2embedding(gate_str_list: list) -> torch.Tensor:
    """Backward-compatible interface, delegates to TextEmbeddingEncoder.encode()."""
    return TextEmbeddingEncoder.encode(gate_str_list)


# ==============================================================================
# Part 4: Graph Data Construction
# ==============================================================================

class GraphDataBuilder:
    """Graph data builder.

    Responsible for parsing a single Verilog netlist file into a PyG Data object.
    Encapsulates the complete pipeline from netlist parsing to graph data assembly.
    """

    @staticmethod
    def build_from_netlist(filepath: str, data_list: list) -> None:
        """Parse a single Verilog netlist file, build a PyG Data object and append to data_list.

        Pipeline:
            1. Call parseNetlist.circuitParser2 to parse the netlist
            2. Build node/edge tensors
            3. Generate LLM text embeddings
            4. Assemble PyG Data object

        Args:
            filepath: Full path to the Verilog netlist file.
            data_list: Graph data list (appended in-place).
        """
        # Step 1: Call low-level parser to obtain circuit topology and features
        dict_res = parseNetlist.circuitParser2(filepath)

        # Step 2: Build tensors
        graph_label = [1] if sum(dict_res["node_label"]) > 0 else [0]
        graph_label = torch.tensor(graph_label, dtype=torch.long)
        edge_index = torch.tensor(dict_res["edge_index"], dtype=torch.long)
        x = torch.tensor(dict_res["node_feature"], dtype=torch.float)
        y = torch.tensor(dict_res["node_label"], dtype=torch.long)
        switchFreq = torch.tensor(dict_res["switch_frequency_list"], dtype=torch.float)
        level = torch.tensor(dict_res["level"], dtype=torch.long)
        edge_feature = torch.tensor(dict_res["edge_feature"], dtype=torch.float)
        indexHashGate = dict_res["index_hash_gate"]
        indexHashEdge = dict_res["index_hash_edge"]
        gateStrList = dict_res["gate_str_list"]

        # Handle NaN/Inf values (some circuits may produce numerical anomalies)
        x = torch.nan_to_num(x, nan=0.0, posinf=1.0, neginf=-1.0)
        edge_feature = torch.nan_to_num(edge_feature, nan=0.0, posinf=1.0, neginf=-1.0)
        edge_y = torch.tensor(dict_res["edge_label"], dtype=torch.long)
        print("Trojan net count:", sum(edge_y))

        # Step 3: Assemble PyG Data object
        data = Data(x=x, edge_index=edge_index, y=y, edge_attr=edge_feature)
        data.file = filepath
        data.level = level
        data.graph_y = graph_label
        data.edge_y = edge_y
        data.indexHashGate = indexHashGate
        data.indexHashEdge = indexHashEdge
        data.switchFreq = switchFreq

        # Step 4: Generate text embedding features
        data.gateText = TextEmbeddingEncoder.encode(gateStrList)

        data_list.append(data)
        random.shuffle(data_list)


# Backward compatibility: retain original function interface
def _create_graph_data(filepath: str, data_list: list) -> None:
    """Backward-compatible interface, delegates to GraphDataBuilder.build_from_netlist()."""
    GraphDataBuilder.build_from_netlist(filepath, data_list)


# ==============================================================================
# Part 5: PyG Dataset Class
# ==============================================================================

class gateNetlistDataset(InMemoryDataset):
    """Gate-level netlist PyG dataset.

    Parses the Verilog netlist directory corresponding to a given dataset ID
    into a graph data collection. Each graph contains node features, edge features,
    level information, labels, and other attributes.

    Dataset ID Convention:
        - 1~30   : HT series (static Trojan benchmarks)
        - 31~60  : newHT series (new feature scheme)
        - 131~160: DynamicHT_noText series (without text embeddings)
        - 229+   : DynamicHT series (complete dynamic Trojans)

    Args:
        root: Dataset ID, corresponding to keys in DatasetConfig.DATASET_NAMES.
        transform: Data augmentation transform, default None.
        pre_transform: Preprocessing transform, default None.

    Usage Example:
        >>> dataset = gateNetlistDataset(1)  # Load DynamicHT_trusthub
        >>> print(len(dataset), dataset.num_features)
    """

    def __init__(self, root: int, transform=None, pre_transform=None):
        super(gateNetlistDataset, self).__init__(
            path + new_dataPath[root], transform, pre_transform)
        self.data, self.slices = torch.load(self.processed_paths[0])
        print(new_dataPath[root])

    @property
    def raw_file_names(self):
        """Raw file name list (placeholder, triggers download check)."""
        return ['file_1', 'file_2']

    @property
    def processed_file_names(self):
        """Processed file name list."""
        return ["VerilogDataSet.dataset"]

    def download(self):
        """No download required."""
        pass

    def process(self):
        """Iterate over the netlist directory, parse each Verilog file and build graph data.

        Pipeline:
            1. Determine raw netlist directory based on dataset ID
            2. Iterate over all .v/.sv files in the directory
            3. Call GraphDataBuilder for each file to build graph data
            4. Merge all graph data and save
        """
        data_list = []

        # Build full path mapping (BASE_PATH + dataset name -> raw netlist directory)
        new_filePath = {
            path + name: raw_path
            for name, raw_path in DatasetConfig.RAW_NETLIST_PATHS.items()
        }

        random.seed(123456)
        for root, dirs, files in os.walk(new_filePath[self.root]):
            random.shuffle(files)
            for file in files:
                print(file)
                ext = os.path.splitext(file)[1]
                if ext in ['.v', '.sv']:
                    filepath = os.path.join(root, file)
                    print("------->", filepath)
                    GraphDataBuilder.build_from_netlist(filepath, data_list)

        data, slices = self.collate(data_list)
        torch.save((data, slices), self.processed_paths[0])


class MergedDataset(InMemoryDataset):
    """Merged dataset that combines multiple gateNetlistDataset instances.

    Args:
        datasets: List of datasets to merge.
        root: Root directory for saving the merged dataset.
        transform: Data augmentation transform.
        pre_transform: Preprocessing transform.
    """

    def __init__(self, datasets, root, transform=None, pre_transform=None):
        self.datasets = datasets
        super().__init__(root, transform, pre_transform)
        self.data, self.slices = torch.load(self.processed_paths[0])
        print(root)

    @property
    def raw_file_names(self):
        """Return empty list since no raw files are needed."""
        return []

    @property
    def processed_file_names(self):
        """Return processed file name for saving merged data."""
        return ['merged_data.pt']

    def download(self):
        """No download required."""
        pass

    def process(self):
        """Merge all datasets into a single collection.

        Pipeline:
            1. Concatenate data from all datasets
            2. Shuffle the combined data list
            3. Collate into a single Data object
            4. Save to file
        """
        data_list = []
        for dataset in self.datasets:
                data_list.extend(dataset)
        random.shuffle(data_list)
        self.data, self.slices = self.collate(data_list)
        torch.save((self.data, self.slices), self.processed_paths[0])


def get_mergeData(merge_list: list, merge_path="/home/xzj/GNN_xzj/NET4RNT/Dataset/merge/",
                  label="_meg"):
    """Create a merged dataset from multiple dataset IDs.

    Args:
        merge_list: List of dataset IDs to merge.
        merge_path: Base path for saving the merged dataset.
        label: Suffix label for the merged dataset directory.

    Returns:
        (MergedDataset, merge_path): The merged dataset and its storage path.
    """
    mergeData_list = []
    merge = ""
    for index in merge_list:
        mergeData_list.append(gateNetlistDataset(index))
        merge += new_dataPath[index] + "+"
    merge_path += merge[:-1]
    return MergedDataset(datasets=mergeData_list, root=merge_path + label), merge_path


# ==============================================================================
# Part 6: Main Entry Point (for standalone dataset construction testing)
# ==============================================================================

if __name__ == "__main__":
    # Batch build DynamicHT series datasets
    for i in list(range(0, 23)):
        train_dataset = gateNetlistDataset(i)
        print(len(train_dataset), train_dataset, len(train_dataset.x[1]), train_dataset.x[1])
