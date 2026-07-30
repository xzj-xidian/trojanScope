"""
parseNetlist - Gate-Level Verilog Netlist Parsing Module (OOP Refactored)
=========================================================================

Overview:
    This module is the low-level core of the TrojanScope framework, responsible for
    converting Verilog gate-level netlists into graph-structured data suitable for
    GNN processing, and computing rich node/edge features.

Class Structure:
    - GateInstance       : Encapsulates attributes of a single gate instance (replaces legacy 5-tuple)
    - NetlistGraph       : Encapsulates parsed netlist graph data (replaces legacy 10-tuple return)
    - NetlistParser      : Main netlist parser class (consolidates circuitParser2/3 common logic)
    - TrojanSampler      : Trojan template sampler (extracted from circuitParser2 sample>0 branch)
    - TrojanInjector     : Trojan injector (extracted from circuitParser2 generate>0 branch)

Module Structure (by functional partition):
    Part 1 - Data Class Definitions:
        - GateInstance           : Gate instance dataclass
        - NetlistGraph           : Netlist graph dataclass

    Part 2 - Verilog File Reading & Preprocessing:
        - readVerilogLines()     : Read Verilog content line by line
        - process_assigns()      : Process assign continuous assignment statements
        - lineFormation()        : Format Verilog lines
        - parseline()            : Extract input/output/wire signals
        - parseInstance()        : Parse gate instances and port connections

    Part 3 - Netlist Parser:
        - NetlistParser          : Main parser class
        - TrojanSampler          : Trojan template sampling
        - TrojanInjector         : Trojan injection

    Part 4 - Backward-Compatible Interfaces:
        - circuitParser2()       : Main parser (delegates to NetlistParser)
        - circuitParser3()       : Lightweight parser (delegates to NetlistParser)
        - netlist2Graph()        : Netlist to graph conversion

    Part 5 - Graph Algorithms & Feature Computation:
        - topological_sorting_with_levels() : Topological sorting with level computation
        - calculateLevel()       : BFS level computation
        - calculateGraphFeature(): Graph structural feature computation

    Part 6 - Signal Probability Computation:
        - project_pb()           : Probability projection function
        - calculateProbabilityOfEachGate() : SCOAP recursive probability computation
        - calculateSCOAP()       : SCOAP testability analysis (placeholder)

    Part 7 - Text Embedding & Trojan Tools:
        - text2Embedding()       : Gate-level text to vector encoding
        - writeVerilog()         : Write Verilog file
        - insert_trojan2()       : Automatic trojan insertion
        - creat_trojan()         : Extract trojan template from instances

    Part 8 - Utility Functions:
        - kOrderMatrix()         : K-order reachability matrix construction
        - checkPath()            : Node reachability detection
        - read_json_file()       : JSON file reading
        - filter_json_by_trigger(): JSON filtering
        - merge_and_save_filtered_data() : JSON merging

Node Feature Dimensions (12-dim):
    - Type one-hot (5-dim): input / simple_combine / complex_combine / sequence_dff / sequence_sdff
    - In-degree + Out-degree (2-dim)
    - Graph structural features (3-dim): clustering coefficient + degree centrality + PageRank
    - Probability features (3-dim): pb1 + pb0 + switching frequency

Dependencies:
    - torch, networkx, scipy, transformers (optional)
"""
import collections
import copy
import json
import math
import os
import random
import re
from dataclasses import dataclass, field
from typing import Generator, List, Dict, Tuple, Optional, Union, Any

import torch
import networkx as nx


# ==============================================================================
# Module-Level Constants
# ==============================================================================

# Gate type mapping: maps specific gate names to unified 5 categories
GATE_TYPE_MAP = {
    'input': 'input',
    'and': 'simple_combine', 'isolorx': 'complex_combine', 'or': 'simple_combine', 'bufx': 'simple_combine',
    'ibuffx': 'simple_combine', 'clkbufx': "simple_combine", 'nbuffx': 'simple_combine', 'nb': 'simple_combine',
    'buf': 'simple_combine',
    'invx': 'simple_combine',
    "not": "simple_combine", 'inv_x': 'simple_combine', 'hi': 'simple_combine', 'ib': 'simple_combine',
    'i': 'simple_combine', 'inv': 'simple_combine',

    'dffarx': 'sequence_dff', 'tlatx': "sequence_dff", 'dffnx': 'sequence_dff', 'dffx': 'sequence_dff',
    'lsdnenx': 'sequence_dff',
    'lsdnx': 'sequence_dff', 'dffcs': 'sequence_dff', 'dffles': 'sequence_dff', 'dffs': 'sequence_dff',
    'dffp': 'sequence_dff',
    "dffnsrx": "sequence_dff", "dffnrx": "sequence_dff",

    "sdffnsrx": "sequence_sdff", 'sdfftrx': 'sequence_sdff', "sdffnx": "sequence_sdff", "sdffnrx": "sequence_sdff",
    'sdffx': 'sequence_sdff', 'sdffs': 'sequence_sdff', 'dff': 'sequence_dff', 'dffscs': 'sequence_dff',
    'dffsrx': 'sequence_dff',
    'sdffsrx': 'sequence_sdff', 'sdffascs': 'sequence_sdff', 'sdffarx': 'sequence_sdff', 'larx': 'sequence_dff',
    "aldffpp": 'sequence_dff',
    "dlatchn": 'sequence_dff', "sdff": "sequence_sdff", "dffass": "sequence_dff", "sdffss": "sequence_sdff",

    'haddx': 'complex_combine', 'faddx': 'complex_combine', 'addhx': 'complex_combine',
    'isolandx': 'complex_combine',
    'nor': 'complex_combine', 'nori': 'complex_combine', 'xnor': 'complex_combine', 'xor': 'complex_combine',
    'nnd': 'complex_combine', 'nand': 'complex_combine',
    'xnr': 'complex_combine', 'aoai': 'complex_combine', "ao33": 'complex_combine', "aoi33": 'complex_combine',
    "ao222": 'complex_combine',
    "aoi222": 'complex_combine',
    "ao221": 'complex_combine', "aoi221": 'complex_combine', "ao211": 'complex_combine',
    "aoi211": 'complex_combine', "ao21": 'complex_combine',
    "aoi21": 'complex_combine',
    "ao22": 'complex_combine', "oa33": 'complex_combine', "oai33": 'complex_combine', "oa222": 'complex_combine',
    "oai222": 'complex_combine',
    "oa221": 'complex_combine',
    "oai221": 'complex_combine', "oa211": 'complex_combine', "oai211": 'complex_combine', "oa21": 'complex_combine',
    "oai21": 'complex_combine',
    "oa22": 'complex_combine',
    "aoai1112": 'complex_combine', "aoi123": 'complex_combine', "aoi2221": 'complex_combine',
    "aoi4111": 'complex_combine', "oaaoi1123": 'complex_combine',
    "aoai122": 'complex_combine', "oai1112": 'complex_combine', "oai2222": 'complex_combine',
    "oai322": 'complex_combine', "oai321": 'complex_combine',
    "oai32": 'complex_combine',
    "oai13": 'complex_combine', "aoi13": 'complex_combine', "aoi23": 'complex_combine', "oai24": 'complex_combine',
    "aoi42": 'complex_combine',
    "aoi22": 'complex_combine', "oai22": 'complex_combine', "cmpr": "complex_combine",

    'dffhqx': 'sequence_dff', 'dfftrx': 'sequence_dff', 'dfftrxl': 'sequence_dff', 'dffsx': 'sequence_dff',

    "oai31x": 'complex_combine', "oai2bb1x": 'complex_combine', "aoi2bb2x": 'complex_combine',
    "aoi2bb1x": 'complex_combine',
    "aoi31x": 'complex_combine', "aoi32x": 'complex_combine', 'oai2bb2x': 'complex_combine',
    'addfx': 'complex_combine',

    'mux': 'complex_combine', 'mx': 'complex_combine', 'dsmxc': 'complex_combine', 'mxi': 'complex_combine',
}

# Unified gate type category list (for one-hot encoding)
VERILOG_LIB = ["input", "simple_combine", "complex_combine", "sequence_sdff", "sequence_dff"]

# Output port name identifiers (to distinguish gate input/output ports)
OUTPUT_PORT_NAMES = ["Q", "QN", "Y", "SO", "ZN", "Z", "IQ", "CO", "Cout"]


# ==============================================================================
# Part 1: Data Class Definitions
# ==============================================================================

@dataclass
class GateInstance:
    """Encapsulates attributes of a single gate instance.

    Replaces the 5-tuple in gateInstanceInfo list returned by legacy parseInstance()
    [gateType, primType, instancename, portNames, connectionNames].

    Attributes:
        gate_type: Original gate type (e.g., 'AND2X1', 'DFFX1').
        unified_type: Unified gate type (e.g., 'and', 'dff', 'inv').
        instance_name: Gate module instance name (e.g., 'U123').
        port_names: Module port name list (e.g., ['DIN1', 'DIN2', 'Q']).
        connection_names: Module connection signal list, one-to-one with port_names.
        input_nodes: Input node list (input signals extracted from connection_names).
        output_nodes: Output node list (output signals extracted from connection_names).
    """
    gate_type: str
    unified_type: str
    instance_name: str
    port_names: List[str]
    connection_names: List[str]
    input_nodes: List[str] = field(default_factory=list)
    output_nodes: List[str] = field(default_factory=list)

    def to_legacy_tuple(self) -> list:
        """Convert to legacy 5-tuple format for backward compatibility."""
        return [self.gate_type, self.unified_type, self.instance_name,
                self.port_names, self.connection_names]


@dataclass
class NetlistGraph:
    """Encapsulates parsed netlist graph data.

    Replaces the 10 return values of legacy circuitParser2(), providing structured access.

    Attributes:
        edge_index: Edge index list [[src_nodes], [dst_nodes]].
        node_feature: Node feature matrix (list of list).
        edge_feature: Edge feature matrix (list of list).
        node_label: Node label list (0=normal, 1=trojan).
        edge_label: Edge label list.
        level: Node topological level list.
        index_hash_gate: Index-to-gate-instance-name mapping list.
        index_hash_edge: Index-to-edge-name mapping list.
        switch_frequency_list: Switching frequency list for each node.
        gate_str_list: Gate-level text description list for each node.
        node_instance_info: Node instance information dictionary.
        gate_output: Gate instance to output signal mapping.
        output_gate: Signal to producing gate instance mapping.
    """
    edge_index: List[List[int]]
    node_feature: List[List[float]]
    edge_feature: List[List[float]]
    node_label: List[int]
    edge_label: List[int]
    level: List[int]
    index_hash_gate: List[str]
    index_hash_edge: List[str]
    switch_frequency_list: List[float]
    gate_str_list: List[str]
    node_instance_info: Dict = field(default_factory=dict)
    gate_output: Dict = field(default_factory=dict)
    output_gate: Dict = field(default_factory=dict)

    def to_tuple(self) -> tuple:
        """Backward compatible: returns the same 10-tuple as legacy circuitParser2."""
        return (self.edge_index, self.node_feature, self.edge_feature,
                self.node_label, self.level, self.index_hash_gate,
                self.index_hash_edge, self.edge_label,
                self.switch_frequency_list, self.gate_str_list)
    def to_dict(self) -> dict:
        return {
            "edge_index":self.edge_index, "node_feature":self.node_feature, "edge_feature":self.edge_feature,
            "node_label":self.node_label, "level":self.level, "index_hash_gate":self.index_hash_gate,
            "index_hash_edge":self.index_hash_edge, "edge_label":self.edge_label,
            "switch_frequency_list":self.switch_frequency_list, "gate_str_list":self.gate_str_list
        }


# ==============================================================================
# Part 2: Verilog File Reading & Preprocessing
# ==============================================================================

def read_verilog_files(directory: str) -> None:
    """Traverse directory and print all Verilog (.v/.sv) file paths."""
    for root, dirs, files in os.walk(directory):
        for file in files:
            ext = os.path.splitext(file)[1]
            if ext in ['.v', '.sv']:
                path = os.path.join(root, file)
                print("------->", path)


def readVerilogLines(f, newline: str) -> Generator[str, None, None]:
    """Read Verilog content line by line from file object, split by specified newline and remove backslashes.

    Args:
        f: File object.
        newline: Newline separator.

    Yields:
        Verilog code fragments line by line.
    """
    buf = ""
    while True:
        while newline in buf:
            pos = buf.index(newline)
            yield buf[:pos]  # Yield one gate description
            buf = buf[pos + len(newline):]
        chunk = f.read(4096).replace("\\", "")
        if not chunk:
            yield buf
            break
        buf += chunk


def process_assigns(line_list: list, prim_output: list) -> list:
    """Process Verilog assign statements, converting continuous assignments to gate instance format.

    By building multi-level port replacement mappings (d1: many-to-one, d2: one-to-one),
    eliminates assign statement interference with subsequent gate instance parsing.

    Args:
        line_list: Verilog line list.
        prim_output: Primary output signal list.

    Returns:
        Processed Verilog line list.
    """
    verilog = []
    blacklist = []
    for line in line_list:
        line = line.replace("\\", "").strip()
        if "module" in line or "input" in line or "output" in line:
            continue
        if "{" in line:
            continue
        if 'assign' in line:
            temp = line.split(' ', 1)[1].replace(" ", "")  # Remove extra spaces
            left_side, right_side = temp.split('=')
            if "asquared[0]" in left_side:
                print(">>>>>>>>>>>>>>>>>>>>", left_side, right_side)
            blacklist.append([left_side, right_side])
    # Compute effective mappings for multi-level port replacement
    d1 = dict()  # Many-to-one mapping
    d2 = dict()  # One-to-one mapping
    for value in blacklist:
        if value[1] in d2:  # d2 has a mapping that can cover value[1]
            d1[d2[value[1]]].append(value[0])  # Merge current mapping into existing set
            d2[value[0]] = d2[value[1]]  # Update one-to-one mapping
        elif value[0] in d1:  # d1 has a set that can be covered by value[1]
            for m in d1[value[0]]:
                d2[m] = value[1]
            d1[value[0]].append(value[0])
            d1[value[1]] = d1[value[0]]
            d2[value[0]] = value[1]
            del d1[value[0]]

        elif value[1] not in d1:
            d1[value[1]] = [value[0]]
        if value[0] not in d2:
            d2[value[0]] = value[1]

    for line in line_list:
        # Find positions of first and second spaces
        first_space_index = line.find(' ')
        second_space_index = line.find(' ', first_space_index + 1)

        # Keep first and second spaces, remove all others
        if first_space_index != -1 and second_space_index != -1:
            line = line[:second_space_index + 1] + line[second_space_index + 1:].replace(' ', '')

        if "module" in line or "input" in line in line or 'assign' in line or "wire" in line:
            continue
        for key in d2.keys():
            if f"({key})" in line:
                if "asquared[0]" in key:
                    print(key, "------before:", line)
                line = line.replace(f"({key})", f"({d2[key]})")  # Port replacement, eliminate assign statements
                if "asquared[0]" in key:
                    print("------after:", line)

        verilog.append(line)
    return verilog


def lineFormation(verilog_lines):
    """Format Verilog lines: remove extra spaces, handle comments, clean DFF empty ports."""
    for num, line in enumerate(verilog_lines):
        line = re.sub(' +', ' ', line)  # Remove extra spaces in statement
        if 'DFF' in line and '.QN()' in line:
            line = re.sub(',\s*.QN\(\)', '', line)
        if "module" in line or "input" in line or "output" in line:
            continue
        if '//' in line:
            line = " "
        verilog_lines[num] = line.replace('\n', '').strip()
    return verilog_lines


def parseline(trojanBench):
    """Read Verilog file and extract input/output/wire signal lists.

    Args:
        trojanBench: Verilog file path.

    Returns:
        (verilog_lines, primInput, primOutput, wire) 4-tuple.
    """
    verilog_lines = []
    with open(trojanBench) as f:
        pattern = r'/\*.*?\*/'
        for line in readVerilogLines(f, ';'):
            if "//" in line:
                line = re.sub('\n*//[^\n]*\n', '', line).replace("\n", "").strip()
            if "module" in line:
                continue
            line = re.sub(pattern, "", line).replace("\n", "").strip()
            verilog_lines.append(line)
    # Extract input, output, wire signals
    primInput, primOutput, wire = [], [], []
    for line in verilog_lines:
        if "\\" in line:
            line = line.replace("\\", "")
        if 'input' in line or 'output' in line:
            is_numbering = False
            numbering = ""
            line = line.strip()
            temp = line.split(' ', 1)[1]
            if re.match('\[\d*:\d*]', temp):
                is_numbering = True
                numbering, temp = temp.split(' ', 1)
            temp = temp.replace(" ", "").split(',')
            for prim in temp:
                if is_numbering:
                    stop, start = re.findall('\d+', numbering)
                    for i in range(int(start), int(stop) + 1):
                        if 'input' in line:
                            primInput.append(prim + '[' + str(i) + ']')
                        else:
                            primOutput.append(prim + '[' + str(i) + ']')
                else:
                    if 'input' in line:
                        primInput.append(prim.strip())
                    else:
                        primOutput.append(prim.strip())
        elif "wire" in line:
            line = line.replace("wire", "").replace("\n", "").strip()
            line = re.sub(' +', ' ', line)
            line = list(line.split(","))
            for value in line:
                if re.match('\[\d*:\d*]', value):
                    numbering, name = value.split(' ')
                    stop, start = re.findall('\d+', numbering)
                    for i in range(int(start), int(stop) + 1):
                        wire.append(name + '[' + str(i) + ']')
                else:
                    wire.append(value.replace(" ", ""))
    return verilog_lines, primInput, primOutput, wire


def parseInstance(verilog_lines, prim_input, prim_output, wire, output_name):
    """Parse gate instances and port connections.

    Extracts type, instance name, ports and connection info for each gate instance from formatted Verilog lines.

    Args:
        verilog_lines: Formatted Verilog line list.
        prim_input: Primary input signal list.
        prim_output: Primary output signal list.
        wire: Wire signal list.
        output_name: Output port name identifier list.

    Returns:
        (gateInstanceInfo, nodes, gate_output, output_gate, gateInstanceInfoDir) 5-tuple.
        - gateInstanceInfo: [[orig_type, unified_type, instance_name, port_list, connection_list], ...]
        - nodes: All gate instance name list
        - gate_output: {instance_name: [output_signal_list]}
        - output_gate: {signal_name: producing_instance_name}
        - gateInstanceInfoDir: {instance_name: original_Verilog_line}
    """
    lib = {'input': 'input', 'and': 'and',
           'bufx': 'buf', 'ibuffx': 'buf', 'clkbufx': "buf", 'nbuffx': 'buf', 'nb': 'buf', 'buf': 'buf',
           'dffarx': 'dffass', 'tlatx': "tlatx", 'dffnx': 'dff', 'dffx': 'dff', 'lsdnenx': 'dff',
           'lsdnx': 'lsdnx', 'dffcs': 'dffcs', 'dffles': 'dffles', 'dffs': 'dff', 'dffp': 'dff',
           'haddx': 'haddx', 'faddx': 'faddx', 'addhx': 'haddx', 'addfx': 'faddx', 'dffsx': 'dffsx',
           'invx': 'inv', "not": "inv", 'inv_x': 'inv', 'hi': 'inv', 'ib': 'inv', 'i': 'inv',
           'isolandx': 'nand', 'isolorx': 'or', 'or': 'or', 'nor': 'nor', 'nori': 'nori',
           'xnor': 'xnor', 'xor': 'xor', 'nnd': 'nand', 'mux': 'mux', 'mx': 'mux', 'nand': 'nand', 'sdffx': 'sdff',
           'sdffs': 'sdff', 'aoai': 'aoai', 'dsmxc': 'mux', 'mxi': 'mux', 'xnr': 'xnor', 'inv': 'inv',
           'dff': 'dff', 'dffscs': 'dffscs', 'dffsrx': 'dffsrx', 'sdffsrx': 'sdffsrx', 'sdffascs': 'sdffsrx',
           'sdffarx': 'sdffss', 'larx': 'dffass',
           'dffhqx': 'dff', 'dffhqxl': 'dff', "edffx": "edffx", "tlatxl": "tlatx",
           'dfftrx': 'dfftrx', 'dfftrxl': 'dfftrx',
           "dffnrx": "dffnrx", "dffnrxl": "dffnrx", "sdffnsrx": "sdffnsrx", 'sdfftrx': 'sdfftrx', "sdffnx": "sdffnx",
           "sdffnrx": "sdffnrx",
           "dffnsrx": "dffnsrx"
           }
    gate_lib = ["ao33", "aoi33", "ao222", "aoi222", "ao221", "aoi221", "ao211", "aoi211", "ao21", "aoi21", "ao22",
                "oa33", "oai33", "oa222", "oai222", "oa221", "oai221", "oa211", "oai211", "oa21", "oai21", "oa22",
                "aoai1112", "aoi123", "aoi2221", "aoi4111", "oaaoi1123", "aoai122", "oai1112",
                "oai2222", "oai322", "oai321", "oai32", "oai13", "aoi13", "aoi23", "oai24", "aoi42", "aoi22", "oai22",
                "aldffpp", "dlatchn",
                # smic
                "oai31x", "oai2bb1x", "aoi2bb2x", "aoi2bb1x", "aoi31x", "aoi32x", "oai2bb2x",
                "addfx", "cmpr"
                ]

    gateInstanceInfo = []  # Record each gate instance
    gateInstanceInfoDir = {}
    nodes = []
    gate_output = dict()
    output_gate = dict()
    idx = 0
    for num, line in enumerate(verilog_lines):
        if "ADD" in line:
            line = line.replace(".S(", ".ZN(").replace(".S (", ".ZN(").replace(".C1(", ".CO(").replace(".C1 (", ".CO(")
            line = line.replace(".Cl(", ".CO(")
        line = re.sub(' +', ' ', line)  # Remove extra spaces
        line = line.replace("(", " (")
        if "wire" in line:
            continue
        if "\\" in line:
            line = line.replace("\\", "")
        x = re.match(r"\$?(([a-zA-Z0-9_]+))\s*\\?(\w+)[^\s]*\s*(\([\/a-zA-Z0-9\s_\'),.\(\\\\\[\]]+)", line)
        if x:
            gateType, instancename = x.group(0).split(' ', 1)[0], x.group(0).split(' ')[1]
            primType = gateType.lower().replace("$", "").replace("_", "")
            is_special = False
            for value in gate_lib:
                if value in primType:
                    primType = value
                    is_special = True
                    break
            if not is_special:
                for i in range(len(primType)):
                    if primType[i].isdigit():
                        primType = primType[:i]
                        break
                primType = primType.split('BWP')[0].lower()
                if "latch" in primType:
                    primType = "dff"
                elif "mux" in primType:
                    primType = "mux"
                elif "buf" in primType:
                    primType = "buf"
                elif "inv" in primType:
                    primType = "inv"
                else:
                    primType = lib[primType]

            ports = x.group(4)
            ports = ports.split(',')
            ports[0] = ports[0][1:]
            ports[-1] = ports[-1][:-2]
            portNames = []
            connectionNames = []
            gate_output[instancename] = []
            for lin in ports:
                z = lin.replace(' ', '')
                zz = re.match('\.([a-zA-Z0-9_]+)\(([\\\/a-zA-Z-0-9_.\'\/\[\]]+)', z)
                if zz:
                    portName = zz.group(1)
                    portconnection = zz.group(2)
                    portNames.append(portName)
                    connectionNames.append(portconnection)
                    if portName in output_name:
                        output_gate[portconnection] = instancename
                        gate_output[instancename].append(portconnection)

            gateInstanceInfo.append([gateType, primType, instancename, portNames, connectionNames])
            gateInstanceInfoDir[instancename] = line
            nodes.append(instancename)
            idx += 1
    return gateInstanceInfo, nodes, gate_output, output_gate, gateInstanceInfoDir


# ==============================================================================
# Part 3: Netlist Parser Main Class
# ==============================================================================

class NetlistParser:
    """Main netlist parser class.

    Consolidates common logic from legacy circuitParser2() and circuitParser3(),
    providing a structured parsing pipeline.

    Parsing pipeline:
        1. _read_and_preprocess(): Read Verilog + process assigns + parse gate instances
        2. _build_topology(): Build nodeInstanceInfo + topological sorting
        3. _compute_probabilities(): Call calculateProbabilityOfEachGate
        4. _build_features(): Build node/edge feature matrices (used by parse() only)
        5. _generate_text_descriptions(): Generate gate-level text descriptions (used by parse() only)

    Usage:
        parser = NetlistParser("/path/to/netlist.v", threshold=0.5)
        graph = parser.parse()           # Full parsing, returns NetlistGraph
        result = parser.parse_lite()     # Lightweight parsing, returns Qf-related tuple
    """

    def __init__(self, filepath: str, threshold: float = 0.5):
        """Initialize the parser.

        Args:
            filepath: Verilog netlist file path.
            threshold: Rare wire detection threshold.
        """
        self.filepath = filepath
        self.threshold = threshold

        # Preprocessing stage artifacts
        self._verilog_lines: List[str] = []
        self._primInput: List[str] = []
        self._primOutput: List[str] = []
        self._wire: List[str] = []
        self._gateInstanceInfo: List[list] = []
        self._nodes: List[str] = []
        self._gate_output: Dict[str, list] = {}
        self._output_gate: Dict[str, str] = {}
        self._gateInstanceInfoDir: Dict[str, str] = {}

        # Topology construction stage artifacts
        self._nodeInstanceInfo: Dict[str, list] = {}
        self._level_dict: Dict[str, int] = {}
        self._pb1_edge: Dict[str, float] = {"0": 0.0, "1": 1.0, "1x": 0.5}
        self._pb0_edge: Dict[str, float] = {"0": 1.0, "1": 0.0, "1x": 0.5}
        self._effect_input: List[str] = []
        self._effect_output: List[str] = []
        self._edge_instance: Dict[str, list] = {}
        self._indexHashGate: List[str] = []
        self._gateMapIndex: Dict[str, int] = {}
        self._level_list: List[tuple] = []
        self._max_level: int = 0

    def _read_and_preprocess(self) -> None:
        """Read Verilog file and preprocess (common logic).

        Executes: parseline -> lineFormation -> process_assigns -> parseInstance
        """
        self._verilog_lines, self._primInput, self._primOutput, self._wire = parseline(self.filepath)
        self._verilog_lines = lineFormation(self._verilog_lines)
        self._verilog_lines = process_assigns(self._verilog_lines, self._primOutput)
        (self._gateInstanceInfo, self._nodes, self._gate_output,
         self._output_gate, self._gateInstanceInfoDir) = parseInstance(
            self._verilog_lines, self._primInput, self._primOutput,
            self._wire, OUTPUT_PORT_NAMES)

    def _build_topology(self, include_output_nodes: bool = False) -> None:
        """Build nodeInstanceInfo + topological sorting (common logic).

        Converts circuit to directed graph, distinguishes input/output ports, builds adjacency,
        then performs BFS level computation and topological sorting.

        Args:
            include_output_nodes: Whether to include primary output signals in nodeInstanceInfo
                                  (required by circuitParser3, not by circuitParser2).
        """
        self._level_dict = dict()
        self._nodeInstanceInfo = dict()
        effect_input = set()
        effect_output = set()

        # Traverse all gate instances, build nodeInstanceInfo
        for info in self._gateInstanceInfo:
            gate_type, instance_name, ports, connections = info[1], info[2], info[3], info[4]
            input_node, output_node = [], []
            self._nodeInstanceInfo[instance_name] = [gate_type, input_node, output_node]
            for i in range(len(ports)):
                if "clk" == ports[i].lower() or "ck" == ports[i].lower() or "ckn" == ports[i].lower():
                    continue
                # Handle constant inputs
                if "1'b0" in connections[i] or "1'h0" in connections[i]:
                    input_node.append("0")
                    continue
                elif "1'b1" in connections[i] or "1'h1" in connections[i]:
                    input_node.append("1")
                    continue
                elif "1'hx" in connections[i] or "1'bx" in connections[i]:
                    input_node.append("1x")
                    continue

                if ports[i] in OUTPUT_PORT_NAMES:  # Output port
                    if connections[i] in self._primOutput:
                        if include_output_nodes:
                            self._nodeInstanceInfo[connections[i]] = ["output", [], []]
                        self._pb1_edge[connections[i]] = 0.5
                        self._pb0_edge[connections[i]] = 0.5
                        effect_output.add(connections[i])
                    output_node.append(connections[i])
                else:  # Input port
                    if connections[i] in self._primInput or connections[i] not in self._output_gate:
                        self._level_dict[connections[i]] = 1
                        effect_input.add(connections[i])
                        self._nodeInstanceInfo[connections[i]] = ["input", [], []]
                        self._pb1_edge[connections[i]] = 0.5
                        self._pb0_edge[connections[i]] = 0.5
                    input_node.append(connections[i])

        # Add input signals to mapping
        self._effect_input = list(effect_input)
        self._effect_output = list(effect_output)
        for input_wire in self._effect_input:
            self._gate_output[input_wire] = [input_wire]
            self._output_gate[input_wire] = input_wire

        # Build edge adjacency table
        self._edge_instance = {}
        edge_in = {}
        random_node = []
        random_edge = [[], []]
        for ins_name, ins_info in self._nodeInstanceInfo.items():
            random_node.append(ins_name)
            for inp in ins_info[1]:
                if inp == "1" or inp == "0" or inp == "1x":
                    continue
                if inp not in self._output_gate:
                    continue
                if self._output_gate[inp] in self._edge_instance:
                    self._edge_instance[self._output_gate[inp]].append(ins_name)
                else:
                    self._edge_instance[self._output_gate[inp]] = [ins_name]
                random_edge[0].append(self._output_gate[inp])
                random_edge[1].append(ins_name)
                if ins_name in edge_in:
                    edge_in[ins_name].append(self._output_gate[inp])
                else:
                    edge_in[ins_name] = [self._output_gate[inp]]

        # BFS level computation + topological sorting
        calculateLevel(gate_level=self._level_dict, edge=self._edge_instance,
                       prim_input=self._effect_input, g_node=random_node, edges=random_edge)
        level_list = sorted(self._level_dict.items(), key=lambda x: (x[1], x[0]))
        random_node = [value[0] for value in level_list]
        for idx in range(len(random_edge[0])):
            random_edge[0][idx] = random_node.index(random_edge[0][idx])
            random_edge[1][idx] = random_node.index(random_edge[1][idx])
        sorted_nodes, self._level_dict = topological_sorting_with_levels(random_node, random_edge)

        self._level_list = sorted(self._level_dict.items(), key=lambda x: (x[1], x[0]))
        self._max_level = self._level_list[-1][1]
        self._gateMapIndex = dict()
        self._indexHashGate = []
        for index, value in enumerate(self._level_list):
            gate = self._level_list[index][0]
            self._gateMapIndex[gate] = index
            self._indexHashGate.append(gate)

    def _compute_probabilities(self) -> None:
        """Call calculateProbabilityOfEachGate to compute signal probabilities for all nodes."""
        print("Node instances:", len(self._nodeInstanceInfo))
        for key, value in self._nodeInstanceInfo.items():
            calculateProbabilityOfEachGate(pbG_1=self._pb1_edge,
                                           pbG_0=self._pb0_edge,
                                           gateType=value[0],
                                           inputPort=value[1],
                                           output=value[2],
                                           node_type=self._nodeInstanceInfo,
                                           outputgate=self._output_gate,
                                           record={})

    def _generate_text_descriptions(self) -> None:
        """Generate gate-level text descriptions (for LLM encoding).

        Formats each gate instance as a natural language description, e.g.:
        'Driven by logic gates {G3, G4}, the and logic gate G2 can drive gates {G5, G6}.'
        """
        for key, value in self._nodeInstanceInfo.items():
            out_drive = []
            if key in self._edge_instance.keys():
                out_drive = self._edge_instance[key]
                for i in range(len(out_drive)):
                    out_drive[i] = "G" + str(self._gateMapIndex[out_drive[i]])

            if len(value[1]) == 0:
                # Primary input node
                self._gateInstanceInfoDir[key] = (
                    f'The primaryInput signal {"G" + str(self._gateMapIndex[key])} can drive gates '
                    f'{"{"}{",".join(out_drive)}{"}"}.')
                continue
            input_node = []
            output_node = []
            for i in range(len(value[1])):
                if value[1][i] == "0":
                    input_node.append("1b0")
                elif value[1][i] == "1":
                    input_node.append("1b1")
                else:
                    input_node.append("G" + str(self._gateMapIndex[self._output_gate[value[1][i]]]))
            for i in range(len(value[2])):
                output_node.append("G" + str(self._gateMapIndex[self._output_gate[value[2][i]]]))

            self._gateInstanceInfoDir[key] = (
                f'Driven by logic gates {"{"}{", ".join(input_node)}{"}"}, '
                f'the {value[0]} logic gate {output_node[0]} can drive gates '
                f'{"{"}{",".join(out_drive)}{"}"}.')

    def _build_features(self) -> Dict[
        str, Union[List[str], List[List[Any]], List[Any], List[int], List[List[Union[float, Any]]]]]:
        """Build node/edge feature matrices.

        Returns:
            (node_feature, edge_feature, label, edge_label,
             indexHashEdge, switch_Frequency_list, gateStrList)
        """
        pb1_edge = self._pb1_edge
        pb0_edge = self._pb0_edge
        indexHashGate = self._indexHashGate
        gateMapIndex = self._gateMapIndex
        level_list = self._level_list
        max_level = self._max_level

        # Initialize node feature elements
        label = [0 for _ in range(len(indexHashGate))]
        node_type = [[0.0 for _ in range(len(VERILOG_LIB))] for _ in range(len(indexHashGate))]
        rare_input = [0.0 for _ in range(len(indexHashGate))]
        rare_output = [0.0 for _ in range(len(indexHashGate))]

        # Initialize edge feature elements
        edge_list = []
        edgeMapIndex = dict()
        indexHashEdge = []

        # Traverse all nodes, build node types + edge list
        for ins_name, ins_info in self._nodeInstanceInfo.items():
            line = ins_name + str(ins_info)
            ins_index = int(gateMapIndex[ins_name])
            new_type = GATE_TYPE_MAP[ins_info[0]]
            node_type[ins_index][VERILOG_LIB.index(new_type)] = 1
            # Trojan label determination
            if ("troj" in line.lower() or "trig" in line.lower() or "trj" in line.lower()
                    or "tj" in line.lower() or "trigger" in line.lower() or "tmp" in line.lower()):
                if "temp" not in line.lower():
                    pass  # text_label removed
                label[ins_index] = 1
            for inp in ins_info[1]:
                if inp == "1" or inp == "0" or inp == "1x":
                    continue
                if inp not in self._output_gate:
                    print(f'{inp} not in output_gate')
                    continue
                inp_index = int(gateMapIndex[self._output_gate[inp]])
                edge_list.append((inp_index, ins_index, inp))

        edge_list.sort(key=lambda x: (x[0], x[1]))
        edge_index = [[], []]
        pbMapEdge = dict()
        print("Edge count:", len(edge_list))
        edge_label = [0 for _ in range(len(edge_list))]

        for index, edge in enumerate(edge_list):
            edge_index[0].append(edge[0])
            edge_index[1].append(edge[1])
            start, end = indexHashGate[edge[0]], indexHashGate[edge[1]]
            liveness_end = pb0_edge[self._gate_output[end][0]] * pb1_edge[self._gate_output[end][0]]
            liveness_exp_end = project_pb(liveness_end)
            liveness_start = pb0_edge[self._gate_output[start][0]] * pb1_edge[self._gate_output[start][0]]
            liveness_exp_start = project_pb(liveness_start)

            edge_name = f'{edge[0]}_{edge[1]}'
            indexHashEdge.append(edge_name)
            if label[edge[0]] == 1 and label[edge[1]] == 1:
                edge_label[len(indexHashEdge) - 1] = 1

            rare_output[edge[0]] += liveness_exp_start + liveness_exp_end - 1
            rare_input[edge[1]] += liveness_exp_start + liveness_exp_end - 1

            edgeMapIndex[edge_name] = index
            pbMapEdge[edge_name] = edge[2]
        print(len(indexHashEdge))

        # Build node features
        node_feature = []
        in_degree, out_degree, local_clustering_coefficient, degree_centrality, pagerank = calculateGraphFeature(
            indexHashGate, edge_index)
        gateStrList = []
        for i in range(len(indexHashGate)):
            if indexHashGate[i] in self._gateInstanceInfoDir:
                gateStrList.append(self._gateInstanceInfoDir[indexHashGate[i]])
            else:
                gateStrList.append(indexHashGate[i])

            output = self._gate_output[indexHashGate[i]]
            liveness = pb0_edge[output[0]] * pb1_edge[output[0]]
            liveness_exp = project_pb(liveness)
            feature = []
            feature += node_type[i]
            feature += [float(in_degree[i]), float(out_degree[i])]
            feature += [local_clustering_coefficient[i], degree_centrality[i], pagerank[i]]
            feature += [pb0_edge[output[0]], pb1_edge[output[0]], liveness_exp]
            node_feature.append(feature)
            if label[i] == 1:
                print(len(node_feature[i]), indexHashGate[i], "Node features:", node_feature[i])

        # Build edge features
        edge_feature = []
        for i in range(len(indexHashEdge)):
            start, end = map(int, indexHashEdge[i].split('_'))
            liveness = pb0_edge[pbMapEdge[indexHashEdge[i]]] * pb1_edge[pbMapEdge[indexHashEdge[i]]]
            liveness_exp = project_pb(liveness)
            feature = [level_list[start][1] / max_level, level_list[end][1] / max_level,
                       pb0_edge[pbMapEdge[indexHashEdge[i]]], pb1_edge[pbMapEdge[indexHashEdge[i]]], liveness_exp]
            edge_feature.append(feature)
            if edge_label[i] == 1:
                print(len(feature), "Edge features:", start, end, edge_feature[-1])

        # Compute switching frequency
        switch_Frequency_list = []
        for gate in indexHashGate:
            out = self._gate_output[gate][0]
            freq = project_pb(pb0_edge[out] * pb1_edge[out])
            switch_Frequency_list.append(freq)
        res = {
            "node_feature":node_feature,
            "edge_feature":edge_feature,
            "switch_Frequency_list":switch_Frequency_list,
            "label":label,
            "edge_label":edge_label,
            "indexHashEdge":indexHashEdge,
            "gateStrList":gateStrList,
            "edge_index":edge_index,
        }
        return res #node_feature, edge_feature, label, edge_label, indexHashEdge, switch_Frequency_list, gateStrList, edge_index

    def parse(self) -> NetlistGraph:
        """Execute full parsing pipeline, return NetlistGraph object.

        Pipeline: Read -> Instantiate -> Topo sort -> Probability -> Text desc -> Feature build

        Returns:
            NetlistGraph: Structured object encapsulating all graph data.
        """
        print(f"============================={self.filepath}=============================")
        self._read_and_preprocess()
        self._build_topology(include_output_nodes=False)
        self._compute_probabilities()
        self._generate_text_descriptions()
        # res = {
        #     "node_feature": node_feature,
        #     "edge_feature": edge_feature,
        #     "switch_Frequency_list": switch_Frequency_list,
        #     "label": label,
        #     "edge_label": edge_label,
        #     "indexHashEdge": indexHashEdge,
        #     "gateStrList": gateStrList,
        #     "edge_index": edge_index,
        # }
        res = self._build_features()

        level = [value[1] for value in self._level_list]



        return NetlistGraph(
            edge_index=res["edge_index"],
            node_feature=res["node_feature"],
            edge_feature=res["edge_feature"],
            node_label=res["label"],
            edge_label=res["edge_label"],
            level=level,
            index_hash_gate=self._indexHashGate,
            index_hash_edge=res["indexHashEdge"],
            switch_frequency_list=res["switch_Frequency_list"],
            gate_str_list=res["gateStrList"],
            node_instance_info=self._nodeInstanceInfo,
            gate_output=self._gate_output,
            output_gate=self._output_gate,
        )

    def parse_lite(self) -> tuple:
        """Lightweight parsing, computes stealthiness factor Qf only.

        Corresponds to legacy circuitParser3(), does not build full graph features.

        Returns:
            (nodeInstanceInfo, gateInstanceInfoDir, Qf, pb0_edge, gate_output)
        """
        print(f"============================={self.filepath}=============================")
        self._read_and_preprocess()
        self._build_topology(include_output_nodes=True)
        self._compute_probabilities()

        # Compute stealthiness factor Qf = exp(-SP_0 * SP_1)
        Qf = [0.0 for _ in range(len(self._indexHashGate))]
        for i in range(len(self._indexHashGate)):
            output = self._gate_output[self._indexHashGate[i]]
            liveness = self._pb0_edge[output[0]] * (1 - self._pb0_edge[output[0]])
            Qf[i] = math.exp(-liveness)

        return self._nodeInstanceInfo, self._gateInstanceInfoDir, Qf, self._pb0_edge, self._gate_output


class TrojanSampler:
    """Trojan template sampler.

    Extracted from circuitParser2 sample>0 branch, responsible for sampling gate instances
    from parsed circuit graph to generate trojan trigger templates.

    Usage:
        parser = NetlistParser(filepath)
        parser.parse()  # Execute full parsing first
        sampler = TrojanSampler(parser)
        templates = sampler.sample(num_templates=300)
    """

    def __init__(self, parser: NetlistParser):
        """Initialize the sampler.

        Args:
            parser: NetlistParser instance that has completed parse().
        """
        self._parser = parser

    def sample(self, num_templates: int = 300) -> list:
        """Execute trojan template sampling.

        Randomly selects gate instances from the latter half of circuit, backtracks to build trigger templates.

        Args:
            num_templates: Number of templates to sample.

        Returns:
            template_json: [[trigger_str, payload_str], ...] template list.
        """
        parser = self._parser
        indexHashGate = parser._indexHashGate
        gate_output = parser._gate_output
        pb0_edge = parser._pb0_edge
        gateInstanceInfoDir = parser._gateInstanceInfoDir
        effect_output = parser._effect_output
        edge_index_result = parser._build_features()[7]  # edge_index
        node_feature = parser._build_features()[0]

        template_json = []
        record = []
        for t in range(num_templates):
            template = []
            g = random.randint(len(node_feature) // 2, len(node_feature) - 1)
            number = 0
            while (g in record or indexHashGate[g] in effect_output
                   or 0.95 > pb0_edge[gate_output[indexHashGate[g]][0]] > 0.05
                   or "CLKBUF" in gateInstanceInfoDir[indexHashGate[g]]
                   or "INV" in gateInstanceInfoDir[indexHashGate[g]]
                   or "ADD" in gateInstanceInfoDir[indexHashGate[g]]
                   or "DFF" in gateInstanceInfoDir[indexHashGate[g]]):
                g = random.randint(len(node_feature) // 2, len(node_feature) - 1)
                number += 1
                if number >= 300:
                    break
            if number >= 300:
                continue
            record.append(g)
            level = random.randint(2, 5)
            # Build outgoing edge mapping
            out_edges = {i: [] for i in range(len(node_feature))}
            edgeIndex = torch.tensor(edge_index_result, dtype=torch.int32)
            for i, j in edgeIndex.t().tolist():
                out_edges[j].append(i)
            current_input = [g]
            activate_signal = ""
            stop_seed = 4
            for l in range(level):
                next_input = set()
                for j in current_input:
                    if len(out_edges[j]) > 0 and gateInstanceInfoDir[indexHashGate[j]] not in template:
                        instanceName, instanceOut = indexHashGate[j], gate_output[indexHashGate[j]]
                        if l == 0:
                            activate_signal = "trojOut_" + instanceOut[0]
                        template_str = gateInstanceInfoDir[instanceName]
                        template_str = template_str.replace(instanceName, "troj_" + instanceName)
                        template_str = template_str.replace(instanceOut[0], "trojOut_" + instanceOut[0])
                        if len(instanceOut) > 1:
                            template_str = template_str.replace(instanceOut[1], " ")
                        for i in out_edges[j]:
                            instanceInput = gate_output[indexHashGate[i]][0]
                            if "inv" in template_str.lower() or "buf" in template_str.lower():
                                template_str = template_str.replace(instanceInput, "%s")
                                continue
                            elif len(out_edges[i]) > 0 and l < level - 1 and random.randint(1, 10) > stop_seed:
                                template_str = template_str.replace(instanceInput, "trojOut_" + instanceInput)
                                next_input.add(i)
                            else:
                                template_str = template_str.replace(instanceInput, "%s")
                        template.append(template_str)
                current_input = next_input
            templateStr = ""
            for value in template:
                templateStr += value + ";\n"
            payload_gateTemplate = {
                0: "xor2x1 trojanPayload0 (.DIN1(%s),.DIN2(temp%s),.Q(%s));\n",
                1: "or2x1 trojanPayload1 (.DIN1(%s),.DIN2(temp%s),.Q(%s));\n",
            }
            payload = payload_gateTemplate[0].replace("%s", activate_signal, 1)
            if len(template) >= 6:
                template_json.append([templateStr, payload])
        return template_json


class TrojanInjector:
    """Trojan injector.

    Extracted from circuitParser2 generate>0 branch, responsible for calling insert_trojan2()
    to inject trojan circuit into target netlist.

    Usage:
        parser = NetlistParser(filepath)
        graph = parser.parse()
        injector = TrojanInjector(parser, graph)
        injector.inject()
    """

    def __init__(self, parser: NetlistParser, graph: NetlistGraph):
        """Initialize the injector.

        Args:
            parser: NetlistParser instance that has completed parse().
            graph: NetlistGraph object returned by parse().
        """
        self._parser = parser
        self._graph = graph

    def inject(self) -> None:
        """Execute trojan injection.

        Builds NetworkX directed graph and calls insert_trojan2() to complete injection.
        """
        parser = self._parser
        graph = self._graph
        file_name = parser.filepath.split("/")[-1][:-2]
        # Build directed graph
        G = nx.DiGraph()
        G.add_nodes_from(list(range(len(graph.index_hash_gate))))
        edge_tuples = [(src, dst) for src, dst in zip(graph.edge_index[0], graph.edge_index[1])]
        G.add_edges_from(edge_tuples)

        insert_trojan2(parser._primInput, parser._primOutput, parser._wire,
                       parser._pb1_edge, parser._pb0_edge, parser._gateInstanceInfo,
                       parser._output_gate, fileName=file_name + "_TjIn", G=G,
                       indexHashGate=graph.index_hash_gate,
                       switchFactor=graph.switch_frequency_list)


# ==============================================================================
# Part 4: Backward-Compatible Interfaces
# ==============================================================================

def project_pb(ab, k=10):
    """Project a*b to [0,1] range (current implementation returns original value directly)."""
    return ab


def circuitParser2(filepath: str, generate: int = 0, sample: int = 0, threshold: float = 0.5):
    """Parse gate-level Verilog netlist, build node/edge features for circuit graph (backward-compatible).

    Internally delegates to NetlistParser class.

    Args:
        filepath: Verilog netlist file path.
        generate: Whether to perform trojan injection (0=no, 1=yes).
        sample: Whether to perform template sampling (0=no, 1=yes).
        threshold: Rare wire detection threshold.

    Returns:
        When sample>0, returns template_json list;
        otherwise returns (edge_index, node_feature, edge_feature, label, level,
                  indexHashGate, indexHashEdge, edge_label, switch_Frequency_list, gateStrList)
    """
    parser = NetlistParser(filepath, threshold)

    if sample > 0:
        parser._read_and_preprocess()
        parser._build_topology(include_output_nodes=False)
        parser._compute_probabilities()
        parser._generate_text_descriptions()
        sampler = TrojanSampler(parser)
        return sampler.sample(num_templates=300)

    graph = parser.parse()

    if generate > 0:
        injector = TrojanInjector(parser, graph)
        injector.inject()

    return graph.to_dict()


def circuitParser3(filepath):
    """Lightweight parser, computes stealthiness factor Qf only (backward-compatible).

    Internally delegates to NetlistParser.parse_lite().

    Args:
        filepath: Verilog netlist file path.

    Returns:
        (nodeInstanceInfo, gateInstanceInfoDir, Qf, pb0_edge, gate_output)
    """
    parser = NetlistParser(filepath)
    return parser.parse_lite()


def netlist2Graph(filepath, generate=0, sample=0, threshold=0.9):
    """Parse netlist into graph structure (anonymized format for LLM text descriptions).

    Unlike circuitParser2, this function:
    - Uses dict format to store node info ({"type", "input_wire", "output_wire"})
    - Anonymizes gate instances and signals (G0, G1, PI0, PO0, s0, s1...)
    - Does not compute signal probabilities or graph features

    Args:
        filepath: Verilog netlist file path.
        generate: Reserved parameter (unused).
        sample: Reserved parameter (unused).
        threshold: Reserved parameter (unused).

    Returns:
        nodeInstanceInfo: Node name to {"type", "input_wire", "output_wire"} dict.
    """
    print(f"============================={filepath}=============================")

    verilog_lines, primInput, primOutput, wire = parseline(filepath)
    verilog_lines = lineFormation(verilog_lines)
    verilog_lines = process_assigns(verilog_lines, primOutput)

    gateInstanceInfo, nodes, gate_output, output_gate, gateInstanceInfoDir = parseInstance(
        verilog_lines, primInput, primOutput, wire, OUTPUT_PORT_NAMES)

    # Randomize gate instance numbering
    random.shuffle(nodes)
    print(nodes)
    node_dir = {}
    for i in range(len(nodes)):
        node_dir[nodes[i]] = "G" + str(i)
    print(gate_output)

    nodeInstanceInfo = dict()
    primary_input = set()
    primary_output = set()
    all_signal = set()

    # Build node info (dict format)
    for info in gateInstanceInfo:
        gate_type, instance_name, ports, connections = info[1], info[2], info[3], info[4]
        input_node, output_node = [], []
        nodeInstanceInfo[instance_name] = {"type": gate_type, "input_wire": input_node,
                                           "output_wire": output_node}

        for i in range(len(ports)):
            if "clk" == ports[i].lower() or "ck" == ports[i].lower() or "ckn" == ports[i].lower():
                continue
            if "1'b0" in connections[i] or "1'h0" in connections[i]:
                input_node.append("0")
                continue
            elif "1'b1" in connections[i] or "1'h1" in connections[i]:
                input_node.append("1")
                continue
            elif "1'hx" in connections[i] or "1'bx" in connections[i]:
                input_node.append("1x")
                continue

            if ports[i] in OUTPUT_PORT_NAMES:
                if connections[i] in primOutput:
                    nodeInstanceInfo[connections[i]] = {"type": "primary_output", "input_wire": [], "output_wire": []}
                    primary_output.add(connections[i])
                output_node.append(connections[i])
            else:
                if connections[i] in primInput or connections[i] not in output_gate:
                    primary_input.add(connections[i])
                    nodeInstanceInfo[connections[i]] = {"type": "primary_input", "input_wire": [], "output_wire": []}
                input_node.append(connections[i])
            all_signal.add(connections[i])

    # Assign anonymous IDs to primary inputs/outputs
    primary_input = list(primary_input)
    for i in range(len(primary_input)):
        node_dir[primary_input[i]] = "PI" + str(i)

    primary_output = list(primary_output)
    for i in range(len(primary_output)):
        node_dir[primary_output[i]] = "PO" + str(i)

    # Assign anonymous IDs to all signals
    all_signal = list(all_signal)
    random.shuffle(all_signal)
    signal_dir = {}
    for i in range(len(all_signal)):
        if all_signal[i] in primary_input or all_signal[i] in primary_output:
            signal_dir[all_signal[i]] = node_dir[all_signal[i]]
        else:
            signal_dir[all_signal[i]] = "s" + str(i)
    print(signal_dir)

    # Replace signal names with anonymous IDs
    formatInstance = {}
    for key, value in nodeInstanceInfo.items():
        inputWire = value['input_wire']
        for i in range(len(inputWire)):
            inputWire[i] = signal_dir[inputWire[i]]
        outputWire = value['output_wire']
        for i in range(len(outputWire)):
            outputWire[i] = signal_dir[outputWire[i]]
        type = value['type']
        formatInstance[node_dir[key]] = {'type': type, 'input_wire': inputWire, 'output_wire': outputWire}
        print(">>>", node_dir[key], formatInstance[node_dir[key]])

    print(str(formatInstance))
    print(node_dir)

    return nodeInstanceInfo


# ==============================================================================
# Part 5: Graph Algorithms & Feature Computation
# ==============================================================================

def topological_sorting_with_levels(g_node: list, edges: list) -> tuple:
    """Perform topological sorting on circuit directed graph and compute topological levels.

    Algorithm:
    1. Build NetworkX directed graph
    2. Identify and break cycles: iteratively find cycles, remove last edge until acyclic
    3. BFS-style topological sort: start from in-degree-0 nodes, propagate levels layer by layer

    Args:
        g_node: Node name list.
        edges: Edge index list, shape (2, num_edges).

    Returns:
        (sorted_nodes, level_dir): Sorted node name list, node-name-to-level dict.
    """
    G = nx.DiGraph()
    G.add_nodes_from(list(range(len(g_node))))
    edge_tuples = [(src, dst) for src, dst in zip(edges[0], edges[1])]
    G.add_edges_from(edge_tuples)

    # Identify and break cycles in graph
    while True:
        try:
            cycle = nx.find_cycle(G)
            u, v = cycle[-1]
            G.remove_edge(u, v)
        except nx.NetworkXNoCycle:
            break

    # Perform topological sort and record topological level for each node
    in_degree = dict(G.in_degree())
    queue = [node for node, degree in in_degree.items() if degree == 0]
    levels = {node: 1 for node in queue}
    sorted_nodes = []

    while queue:
        node = queue.pop(0)
        sorted_nodes.append(node)
        for neighbor in G.successors(node):
            in_degree[neighbor] -= 1
            if in_degree[neighbor] == 0:
                queue.append(neighbor)
                levels[neighbor] = levels[node] + 1
    level_dir = {}
    for key, value in levels.items():
        level_dir[g_node[key]] = value
    new_nodes = [g_node[i] for i in sorted_nodes]
    return new_nodes, level_dir


def calculateGraphFeature(node: list, edges: list) -> tuple:
    """Compute topological structural features of circuit graph.

    Computes for each node: in-degree, out-degree, local clustering coefficient, degree centrality, PageRank.

    Args:
        node: Node name list.
        edges: Edge index list, shape (2, num_edges).

    Returns:
        (in_degree, out_degree, clustering_coeff, degree_centrality, pagerank)
    """
    G = nx.DiGraph()
    G.add_nodes_from(list(range(len(node))))
    edge_tuples = [(src, dst) for src, dst in zip(edges[0], edges[1])]
    G.add_edges_from(edge_tuples)

    in_degree = G.in_degree()
    out_degree = G.out_degree()

    if isinstance(G, nx.DiGraph):
        local_clustering_coefficient = nx.clustering(G.to_undirected())
    else:
        local_clustering_coefficient = nx.clustering(G)

    degree_centrality = nx.degree_centrality(G)
    pagerank = nx.pagerank(G)
    return in_degree, out_degree, local_clustering_coefficient, degree_centrality, pagerank


def calculateLevel(gate_level: dict, edge: dict, prim_input: list, g_node: list, edges: list) -> None:
    """Compute topological level for each gate in circuit via BFS.

    Propagates from primary inputs layer by layer, uses nx.has_path to detect cycles and avoid infinite loops.

    Args:
        gate_level: Gate-to-level dict (updated in-place).
        edge: Node-to-successor-list adjacency table.
        prim_input: Primary input node list.
        g_node: Node name list.
        edges: Edge index list, shape (2, num_edges).
    """
    G = nx.DiGraph()
    G.add_nodes_from(list(range(len(g_node))))
    edge_tuples = [(src, dst) for src, dst in zip(edges[0], edges[1])]
    G.add_edges_from(edge_tuples)

    current_level = prim_input
    while len(current_level) > 0:
        next_level = set()
        for current_node in current_level:
            if current_node not in edge:
                continue
            for next_node in edge[current_node]:
                if next_node in gate_level:
                    start_node = g_node.index(next_node)
                    end_node = g_node.index(current_node)
                    if nx.has_path(G, start_node, end_node):
                        continue
                    if gate_level[next_node] < gate_level[current_node] + 1:
                        gate_level[next_node] = gate_level[current_node] + 1
                else:
                    gate_level[next_node] = gate_level[current_node] + 1
                    next_level.add(next_node)
        current_level = list(next_level)
    return


def text2Embedding(gateStr):
    """Encode gate-level text descriptions into vector embeddings.

    Uses HuggingFace pretrained model (Mean Pooling + L2 normalization).

    Args:
        gateStr: Gate-level text description list.

    Returns:
        sentence_embeddings: Normalized text embedding tensor.
    """
    from transformers import AutoTokenizer, AutoModel
    import torch
    import torch.nn.functional as F

    def mean_pooling(model_output, attention_mask):
        token_embeddings = model_output[0]
        input_mask_expanded = attention_mask.unsqueeze(-1).expand(token_embeddings.size()).float()
        return torch.sum(token_embeddings * input_mask_expanded, 1) / torch.clamp(
            input_mask_expanded.sum(1), min=1e-9)

    model_save_path = "/home/xzj/GNN_xzj/CCS2025/llm/models"
    model = AutoModel.from_pretrained(model_save_path, local_files_only=True)
    tokenizer = AutoTokenizer.from_pretrained(model_save_path, local_files_only=True)

    encoded_input = tokenizer(gateStr, padding=True, truncation=True, return_tensors='pt')
    with torch.no_grad():
        model_output = model(**encoded_input)
    sentence_embeddings = mean_pooling(model_output, encoded_input['attention_mask'])
    sentence_embeddings = F.normalize(sentence_embeddings, p=2, dim=1)
    return sentence_embeddings


# ==============================================================================
# Part 6: Signal Probability Computation (Core Algorithm)
# ==============================================================================

def calculateProbabilityOfEachGate(pbG_1: dict, pbG_0: dict, gateType: str, inputPort: list, output: list,
                                   node_type: dict, outputgate: dict, record: dict, depth: int = 0) -> None:
    """Recursively compute signal probability for each gate output using SCOAP-like method.

    Core idea:
    - pbG_1[node] represents the probability of node outputting logic 1
    - pbG_0[node] represents the probability of node outputting logic 0
    - Recursively computes undetermined input node probabilities first, then output probability by gate type
    - Depth limit (depth=20) prevents infinite recursion (cycle scenarios)

    Supported gate types: inv, and, or, nand, nor, xor, xnor, buf, dff family, mux, aoi/oai compound gates, etc.

    Args:
        pbG_1: Node-to-probability-of-1 dict (updated in-place).
        pbG_0: Node-to-probability-of-0 dict (updated in-place).
        gateType: Current gate type string.
        inputPort: Input port list.
        output: Output port list.
        node_type: Node-name-to-(gate_type, input_ports, output_ports) mapping.
        outputgate: Signal-to-producing-gate mapping.
        record: Processed node record (prevents duplicate recursion).
        depth: Current recursion depth.
    """
    if len(inputPort) == 0 or len(output) == 0:
        return
    if depth == 20:
        pbG_1[output[0]] = 0.5
        pbG_0[output[0]] = 0.5
        return
    # Recursively compute probabilities for undetermined input nodes
    for in_p in inputPort:
        if in_p not in pbG_0.keys() or in_p not in pbG_1.keys():
            value_t = node_type[outputgate[in_p]]
            if in_p not in record:
                record[in_p] = 1
                calculateProbabilityOfEachGate(pbG_1, pbG_0, value_t[0], value_t[1], value_t[2], node_type,
                                               outputgate, record, depth + 1)
    for in_p in inputPort:
        if in_p not in pbG_0.keys() or in_p not in pbG_1.keys():
            pbG_1[in_p] = 0.5
            pbG_0[in_p] = 0.5
    probability0, probability1 = 1, 1  # Probability of all inputs being 0 and all inputs being 1
    gateType = gateType.lower()

    try:
        if gateType == "tlatx":
            D, G = inputPort
            Q = output[0]
            pbG_0[Q] = pbG_1[G] * pbG_0[D] + pbG_0[G] * pbG_0[Q]
            pbG_1[Q] = pbG_1[G] * pbG_1[D] + pbG_0[G] * pbG_1[Q]
            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_0[Q]
                pbG_0[QN] = pbG_1[Q]
            return

        if gateType == "cmpr":
            A, B, C, D, ICI = inputPort
            S, CO, ICO = output
            AB_1 = pbG_1[A] * pbG_0[B] + pbG_1[B] + pbG_0[A]
            IS_1 = pbG_1[C] * (1 - AB_1) + pbG_0[C] * AB_1
            ABCD_1 = pbG_1[D] * (1 - IS_1) + pbG_0[D] * IS_1
            pbG_0[S] = pbG_1[ICI] * (1 - ABCD_1) + pbG_0[ICI] * ABCD_1
            pbG_1[S] = 1 - pbG_0[S]
            pbG_0[CO] = (1 - IS_1 * pbG_1[D]) * (1 - IS_1 * pbG_1[ICI]) * (1 - pbG_1[D] * pbG_1[ICI])
            pbG_1[CO] = 1 - pbG_0[CO]

            pbG_0[ICO] = (1 - pbG_1[A] * pbG_1[B]) * (1 - pbG_1[A] * pbG_1[C]) * (1 - pbG_1[B] * pbG_1[C])
            pbG_1[ICO] = 1 - pbG_0[ICO]
            return
        if gateType == "edffx":
            D, E = inputPort
            Q = output[0]
            pbG_0[Q] = pbG_1[E] * pbG_0[D] + pbG_0[E] * pbG_0[Q]
            pbG_1[Q] = pbG_1[E] * pbG_1[D] + pbG_0[E] * pbG_1[Q]
            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_0[Q]
                pbG_0[QN] = pbG_1[Q]
            return
        if gateType == "dffsx":
            D, SN = inputPort
            Q = output[0]
            pbG_1[Q] = pbG_0[SN] + pbG_1[D] - pbG_0[SN] * pbG_1[D]
            pbG_0[Q] = 1 - pbG_1[Q]
            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_0[Q]
                pbG_0[QN] = pbG_1[Q]
            return
        if gateType == "dffnsrx":
            D, SN, RN = inputPort
            Q = output[0]
            pbG_0[Q] = pbG_0[RN] + pbG_0[D] * pbG_1[SN] - pbG_0[RN] * pbG_0[D] * pbG_1[RN]
            pbG_1[Q] = 1 - pbG_0[Q]
            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_0[Q]
                pbG_0[QN] = pbG_1[Q]
            return

        if gateType == "sdffnrx":
            D, SI, SE, RN = inputPort
            Q = output[0]
            Deff_1 = pbG_1[SI] * pbG_1[SE] + pbG_1[D] * pbG_0[SE]
            Deff_0 = 1 - Deff_1
            pbG_1[Q] = Deff_1 * pbG_1[RN]
            pbG_0[Q] = 1 - pbG_1[Q]
            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_0[Q]
                pbG_0[QN] = pbG_1[Q]
            return
        if gateType == "sdffnx":
            D, SI, SE = inputPort
            Q = output[0]
            Deff_1 = pbG_1[SI] * pbG_1[SE] + pbG_1[D] * pbG_0[SE]
            Deff_0 = 1 - Deff_1
            pbG_1[Q] = Deff_1
            pbG_0[Q] = 1 - pbG_1[Q]
            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_0[Q]
                pbG_0[QN] = pbG_1[Q]

            return
        if gateType == "sdfftrx":
            D, SI, SE, RN = inputPort
            Q = output[0]
            pbG_1[Q] = pbG_1[SI] * pbG_1[SE] + pbG_1[D] * pbG_0[SE]
            pbG_0[Q] = 1 - pbG_1[Q]
            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_0[Q]
                pbG_0[QN] = pbG_1[Q]
            return
        if gateType == "sdffnsrx":
            D, SI, SE, SN, RN = inputPort
            Q = output[0]
            Deff_1 = pbG_1[SI] * pbG_1[SE] + pbG_1[D] * pbG_0[SE]
            Deff_0 = 1 - Deff_1
            pbG_1[Q] = Deff_1 * pbG_1[SN] * pbG_1[RN]
            pbG_0[Q] = 1 - pbG_1[Q]
            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_0[Q]
                pbG_0[QN] = pbG_1[Q]
            return

        if gateType == "dffnrx":
            D, RN = inputPort
            Q = output[0]
            pbG_1[Q] = pbG_1[D] * pbG_1[RN]
            pbG_0[Q] = 1 - pbG_1[Q]
            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_0[Q]
                pbG_0[QN] = pbG_1[Q]
            return

        if gateType == "inv":
            Q = output[0]
            pbG_1[Q] = pbG_0[inputPort[0]]
            pbG_0[Q] = pbG_1[inputPort[0]]
            return

        if gateType == "and":
            for port in inputPort:
                probability1 *= pbG_1[port]
            pbG_1[output[0]] = probability1  # Output is 1 only when all inputs are 1
            pbG_0[output[0]] = 1 - probability1
            return

        if gateType == "or":
            for port in inputPort:
                probability0 *= pbG_0[port]
            pbG_1[output[0]] = 1 - probability0  # Output is 0 only when all inputs are 0
            pbG_0[output[0]] = probability0
            return

        if gateType == "nand" or gateType == "isolandx":  # isolandx is an Isolated NAND Gate
            for port in inputPort:
                probability0 *= pbG_1[port]
            pbG_1[output[0]] = 1 - probability0  # Output is 0 only when all inputs are 1
            pbG_0[output[0]] = probability0
            return

        if gateType == "nor":
            for port in inputPort:
                probability0 *= pbG_0[port]
            # Output is 1 only when all inputs are 0, otherwise 0
            pbG_1[output[0]] = probability0
            pbG_0[output[0]] = 1 - probability0
            return

        if gateType == "xor":
            for port in inputPort:
                probability0 *= pbG_0[port]
                probability1 *= pbG_1[port]
            # Output is 0 only when all inputs are identical, otherwise 1
            pbG_1[output[0]] = 1 - probability0 - probability1
            pbG_0[output[0]] = probability0 + probability1
            return

        if gateType == "xnor":
            for port in inputPort:
                probability0 *= pbG_0[port]
                probability1 *= pbG_1[port]
            # Output is 1 only when all inputs are identical, otherwise 0
            pbG_1[output[0]] = probability0 + probability1
            pbG_0[output[0]] = 1 - probability0 - probability1
            return

        if gateType == "buf" or gateType == "lsdnx":  # Buffer output equals input; lsdnx is essentially a D flip-flop, approximated as output=input
            pbG_1[output[0]] = pbG_1[inputPort[0]]
            pbG_0[output[0]] = pbG_0[inputPort[0]]
            return

        if gateType == "haddx":
            A0, B0 = inputPort
            Cout, S = output
            p1, p2 = pbG_1[A0], pbG_1[B0]
            q1, q2 = pbG_1[A0], pbG_0[B0]
            pbG_1[Cout] = p1 * p2
            pbG_0[Cout] = 1 - pbG_1[Cout]
            pbG_1[S] = p1 * q2 + q1 * p2
            pbG_0[S] = 1 - pbG_1[S]
            return

        if gateType == "faddx":
            A0, B0, Cin = inputPort
            Cout, S = output
            p1, p2, p3 = pbG_1[A0], pbG_1[B0], pbG_1[Cin]
            q1, q2, q3 = pbG_0[A0], pbG_0[B0], pbG_0[Cin]
            pbG_1[S] = p1 * q2 * q3 + p1 * p2 * p3 + q1 * p2 * q3 + q1 * p2 * p3
            pbG_0[S] = 1 - pbG_1[S]
            pbG_1[Cout] = p1 * p2 + p1 * p3 + p2 * p3
            pbG_0[Cout] = 1 - pbG_1[Cout]
            return

        if gateType == "lsdnenx":  # Clock rising-edge active
            D, ENB = inputPort
            Q = output[0]
            pbG_1[Q] = pbG_1[D] * pbG_1[ENB]
            pbG_0[Q] = 1 - pbG_1[Q]
            return

        if gateType == "mux":
            Q = output[0]
            if len(inputPort) == 3:
                DIN1, DIN2, SIN = inputPort
                pbG_0[Q] = pbG_1[DIN2] * pbG_0[DIN1] * pbG_0[SIN] + pbG_1[DIN1] * pbG_0[DIN2] * pbG_1[SIN]
                pbG_1[Q] = pbG_1[DIN1] * pbG_0[DIN2] * pbG_0[SIN] + pbG_1[DIN2] * pbG_0[DIN1] * pbG_1[SIN]
            elif len(inputPort) == 6:
                DIN1, DIN2, DIN3, DIN4, SIN0, SIN1 = inputPort
                pbG_0[Q] = (pbG_1[DIN1] * pbG_0[SIN0] * pbG_0[SIN1] + pbG_1[DIN2] * pbG_0[SIN0] * pbG_1[SIN1] +
                            pbG_1[DIN3] * pbG_1[SIN0] * pbG_0[SIN1] + pbG_1[DIN4] * pbG_1[SIN0] * pbG_1[SIN1])
                pbG_1[Q] = 1 - pbG_0[Q]
            return

        # Additional components from smic18 library
        if "oai31x" in gateType:
            A0, A1, A2, B0 = inputPort
            Y = output[0]
            or_0 = pbG_0[A0] * pbG_0[A1] * pbG_0[A2]
            or_1 = 1 - or_0
            pbG_0[Y] = pbG_1[B0] * or_1
            pbG_1[Y] = 1 - pbG_0[Y]
            return
        if "oai2bb1x" in gateType:
            A0N, A1N, B0 = inputPort
            Y = output[0]
            nand_0 = pbG_1[A0N] * pbG_0[A1N]
            nand_1 = 1 - nand_0
            pbG_0[Y] = pbG_1[B0] * nand_1
            pbG_1[Y] = 1 - pbG_0[Y]
            return
        if "aoi2bb2x" in gateType:
            A0N, A1N, B0, B1 = inputPort
            Y = output[0]
            nor_1 = pbG_0[A0N] * pbG_0[A1N]
            and_1 = pbG_1[B0] * pbG_1[B1]

            pbG_1[Y] = (1 - nor_1) * (1 - and_1)
            pbG_0[Y] = 1 - pbG_1[Y]
            return
        if "aoi2bb1x" in gateType:
            A0N, A1N, B0 = inputPort
            Y = output[0]
            nor_1 = pbG_0[A0N] * pbG_0[A1N]
            pbG_1[Y] = pbG_0[B0] * (1 - nor_1)
            pbG_0[Y] = 1 - pbG_1[Y]
            return
        if "aoi31x" in gateType:
            A0, A1, A2, B0 = inputPort
            Y = output[0]
            and_1 = pbG_1[A0] * pbG_1[A1] * pbG_1[A2]
            pbG_1[Y] = pbG_0[B0] * (1 - and_1)
            pbG_0[Y] = 1 - pbG_1[Y]
            return
        if "aoi32x" in gateType:
            A0, A1, A2, B0, B1 = inputPort
            Y = output[0]
            I0_and_1 = pbG_1[A0] * pbG_1[A1] * pbG_1[A2]
            I1_and_1 = pbG_1[B1] * pbG_1[B0]
            pbG_1[Y] = (1 - I1_and_1) * (1 - I0_and_1)
            pbG_0[Y] = 1 - pbG_1[Y]
            return
        if "oai2bb2x" in gateType:
            A0N, A1N, B0, B1 = inputPort
            Y = output[0]
            nand_0 = pbG_1[A0N] * pbG_1[A1N]
            or_0 = pbG_0[B1] * pbG_0[B0]
            pbG_0[Y] = (1 - nand_0) * (1 - or_0)
            pbG_1[Y] = 1 - pbG_0[Y]
            return

        if "addfx" in gateType:
            A, B, CI = inputPort
            S, CO = output
            pbG_0[S] = pbG_1[A] * pbG_1[B] * pbG_0[CI] + pbG_0[A] * pbG_0[B] * pbG_0[CI]
            pbG_1[S] = 1 - pbG_0[S]
            I1_1 = pbG_1[A] * pbG_1[B]
            I2_1 = pbG_1[A] * pbG_1[CI]
            I3_1 = pbG_1[B] * pbG_1[CI]

            pbG_0[CO] = (1 - I2_1) * (1 - I3_1) * (1 - I1_1)
            pbG_1[CO] = 1 - pbG_0[CO]
            return

        if gateType == "dfftrx":
            D, RN = inputPort
            Q = output[0]
            pbG_0[Q] = pbG_0[D] * pbG_1[RN] * (1 - pbG_0[RN]) + pbG_0[RN]
            pbG_1[Q] = 1 - pbG_0[Q]
            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_1[D] * pbG_1[RN] * (1 - pbG_0[RN]) + pbG_0[RN]
                pbG_0[QN] = 1 - pbG_1[QN]
            return

        if gateType == "aldffpp":
            print(inputPort)
            AD, C, D, L = inputPort
            Q = output[0]
            pbG_0[Q] = pbG_1[L] * pbG_0[AD] + (pbG_0[L] * pbG_0[D]) * (pbG_1[C] * pbG_0[C])
            pbG_1[Q] = pbG_1[L] * pbG_1[AD] + (pbG_0[L] * pbG_1[D]) * (pbG_1[C] * pbG_0[C])
            if len(output) > 1:
                QN = output[1]
                pbG_0[QN], pbG_1[QN] = pbG_1[Q], pbG_0[QN]
            return

        if gateType == "dlatchn":
            D, E = inputPort
            Q = output[0]
            pbG_0[Q] = pbG_0[E] * pbG_0[D] + pbG_1[E]
            pbG_1[Q] = pbG_0[E] * pbG_1[D] + pbG_1[E]
            return

        if gateType == "dffscs":
            CLRB, DIN, SETB = inputPort
            Q = output[0]
            pbG_0[Q] = pbG_1[CLRB] * (1 - pbG_0[DIN] * pbG_1[SETB])
            pbG_1[Q] = 1 - pbG_0[Q]
            if len(output) > 0:
                QN = output[1]
                pbG_0[QN] = pbG_1[Q]
                pbG_1[QN] = pbG_0[Q]
            return

        if gateType == "dffsrx":
            D, RN, SN = inputPort
            Q = output[0]
            pbG_0[Q] = pbG_0[RN] * (1 - pbG_0[D] * pbG_1[SN])
            pbG_1[Q] = 1 - pbG_0[Q]
            if len(output) > 1:
                QN = output[1]
                pbG_0[QN] = pbG_1[Q]
                pbG_1[QN] = pbG_0[Q]
            return

        if gateType == "dff":
            D = inputPort[0]
            Q = output[0]
            pbG_1[Q] = pbG_1[D]
            pbG_0[Q] = pbG_0[D]
            if len(output) > 1:
                QN = output[1]
                pbG_0[QN] = pbG_1[D]
                pbG_1[QN] = pbG_0[D]
            return

        if gateType == "dffass":
            DIN, RSTB = inputPort
            QN = output[0]
            pbG_0[QN] = pbG_0[RSTB] + pbG_1[RSTB] * pbG_1[DIN]
            pbG_1[QN] = pbG_1[RSTB] * pbG_0[DIN]
            if len(output) > 1:
                Q = output[1]
                pbG_1[Q] = pbG_0[QN]
                pbG_0[Q] = pbG_1[QN]
            return

        if gateType == "dffles":
            DIN, EB = inputPort
            Q = output[0]
            pbG_0[Q] = pbG_0[EB] * pbG_0[DIN] + pbG_1[EB] * 0.25
            pbG_1[Q] = 1 - pbG_0[Q]
            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_0[Q]
                pbG_0[QN] = pbG_1[Q]
            return

        if gateType == "dffcs":
            CLRB, DIN = inputPort
            Q = output[0]
            pbG_0[Q] = pbG_1[DIN] * pbG_1[CLRB]
            pbG_1[Q] = 1 - pbG_0[Q]
            if len(output) > 1:
                QN = output[1]
                pbG_0[QN], pbG_1[QN] = pbG_1[Q], pbG_0[Q]
            return

        if gateType == "sdff":
            DIN, SDIN, SSEL = inputPort
            Q = output[0]
            pbG_1[Q] = pbG_1[DIN] * pbG_0[SSEL] + pbG_1[SSEL] * pbG_1[SDIN]
            pbG_0[Q] = 1 - pbG_1[Q]

            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_0[Q]
                pbG_0[QN] = pbG_1[Q]
            return

        if gateType == "sdffascs":
            CLRB, DIN, SDIN, SETB, SSEL = inputPort
            Q = output[0]
            pbG_0[Q] = pbG_0[CLRB] + pbG_1[CLRB] * pbG_1[SETB] * (pbG_1[SSEL] * pbG_0[SDIN] + pbG_0[SSEL] * pbG_0[DIN])
            pbG_1[Q] = pbG_1[CLRB] * (
                    pbG_0[SETB] + pbG_1[SETB] * (pbG_1[SSEL] * pbG_1[SDIN] + pbG_0[SSEL] * pbG_1[DIN]))
            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_0[Q]
                pbG_0[QN] = pbG_1[Q]
            return

        if gateType == "sdffss":
            DIN, SETB, SSEL, SDIN = inputPort
            Q = output[0]
            pbG_0[Q] = pbG_0[SETB] + pbG_1[SETB] * (pbG_1[SSEL] * pbG_1[SDIN] + pbG_0[SSEL] * pbG_0[DIN])
            pbG_1[Q] = pbG_1[SETB] * (pbG_1[SSEL] * pbG_0[SDIN] + pbG_0[SSEL] * pbG_0[DIN])
            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_0[Q]
                pbG_0[QN] = pbG_1[Q]
            return

        if gateType == "sdffsrx":
            D, RN, SN, SE, SI = inputPort
            Q = output[0]
            pbG_0[Q] = pbG_0[RN] + pbG_1[RN] * pbG_1[SE] * (pbG_1[SN] * pbG_0[SI] + pbG_0[SN] * pbG_0[D])
            pbG_1[Q] = pbG_1[RN] * (pbG_0[SE] + pbG_1[SE] * (pbG_1[SN] * pbG_1[SI] + pbG_0[SN] * pbG_1[D]))
            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_0[Q]
                pbG_0[QN] = pbG_1[Q]
            return

        if gateType == "aoai":
            A, B1, B2, C1, C2 = inputPort
            ZN = output[0]
            p1, p2, p3 = pbG_1[A], pbG_1[B1] * pbG_1[B2], pbG_1[C1] * pbG_1[C2]
            pbG_0[ZN] = p1 + p2 + p3 - p1 * p2 - p1 * p3 - p2 * p3 + p1 * p2 * p3
            pbG_1[ZN] = 1 - pbG_0[ZN]
            return

        if gateType == "aoai1112":
            D1, D2, D3, D4, D5 = inputPort
            ZN = output[0]
            pbG_0[ZN] = pbG_1[D1] * pbG_1[D2] * (pbG_1[D3] + pbG_1[D4] * pbG_1[D5] - pbG_1[D3] * pbG_1[D4] * pbG_1[D5])
            pbG_1[ZN] = 1 - pbG_0[ZN]
            return

        if gateType == "aoai122":
            D1, D2, D3, D4, D5 = inputPort
            Q = output[0]
            pbG_0[Q] = pbG_1[D1] * (
                    pbG_1[D2] * pbG_1[D3] + pbG_1[D4] * pbG_1[D5] - pbG_1[D2] * pbG_1[D3] * pbG_1[D4] * pbG_1[D5])
            pbG_1[Q] = 1 - pbG_0[Q]
            return

        if gateType == "ao21" or gateType == "aoi21":
            B1, B2, A = inputPort
            ZN = output[0]
            p1, p2 = pbG_1[A], pbG_1[B1] * pbG_1[B2]
            pbG_1[ZN] = p1 + p2 - p1 * p2
            pbG_0[ZN] = 1 - pbG_1[ZN]
            if 'i' in gateType:
                pbG_0[ZN], pbG_1[ZN] = pbG_1[ZN], pbG_0[ZN]
            return

        if gateType == "aoi123":
            D1, D2, D3, D4, D5, D6 = inputPort
            Q = output[0]
            pbG_1[Q] = pbG_0[D1] * (pbG_0[D2] + pbG_0[D3] - pbG_0[D2] * pbG_0[D3]) * (
                    1 - pbG_1[D4] * pbG_1[D5] * pbG_1[D6])
            pbG_0[Q] = 1 - pbG_1[Q]
            return

        if gateType == "aoi13":
            D1, D2, D3, D4 = inputPort
            Q = output[0]
            pbG_1[Q] = pbG_0[D1] * (1 - pbG_1[D2] * pbG_1[D3] * pbG_1[D4])
            pbG_0[Q] = 1 - pbG_1[Q]
            return

        if gateType == "aoi2221":
            D1, D2, D3, D4, D5, D6, D7 = inputPort
            Q = output[0]
            pbG_1[Q] = (1 - pbG_1[D1] * pbG_1[D2]) * (1 - pbG_1[D3] * pbG_1[D4]) * (1 - pbG_1[D5] * pbG_1[D6]) * pbG_0[
                D7]
            pbG_0[Q] = 1 - pbG_1[Q]
            return

        if gateType == "aoi23":
            D1, D2, D3, D4, D5 = inputPort
            Q = output[0]
            pbG_1[Q] = (1 - pbG_1[D1] * pbG_1[D2]) * (1 - pbG_1[D3] * pbG_1[D4] * pbG_1[D5])
            pbG_0[Q] = 1 - pbG_1[Q]
            return

        if gateType == "aoi4111":
            D1, D2, D3, D4, D5, D6, D7 = inputPort
            Q = output[0]
            pbG_1[Q] = (1 - pbG_1[D1] * pbG_1[D2] * pbG_1[D3] * pbG_1[D4]) * pbG_0[D5] * pbG_0[D6] * pbG_0[D7]
            pbG_0[Q] = 1 - pbG_1[Q]
            return

        if gateType == "aoi42":
            D1, D2, D3, D4, D5, D6 = inputPort
            Q = output[0]
            pbG_1[Q] = (1 - pbG_1[D1] * pbG_1[D2] * pbG_1[D3] * pbG_1[D4]) * (1 - pbG_1[D5] * pbG_1[D6])
            pbG_0[Q] = 1 - pbG_1[Q]
            return

        if gateType == "oaaoi1123":
            D1, D2, D3, D4, D5, D6, D7 = inputPort
            Q = output[0]
            pbG_1[Q] = (1 - pbG_1[D1] * pbG_1[D2] * pbG_1[D3]) * (
                    1 - (pbG_1[D4] + pbG_1[D5] - pbG_1[D4] * pbG_1[D5]) * pbG_1[D6]) * pbG_0[D7]
            pbG_0[Q] = 1 - pbG_1[Q]
            return

        if gateType == "oa21" or gateType == "oai21":
            B1, B2, A = inputPort
            ZN = output[0]
            p1, p2 = pbG_0[A], pbG_0[B1] * pbG_0[B2]
            pbG_0[ZN] = p1 + p2 - p1 * p2
            pbG_1[ZN] = 1 - pbG_0[ZN]
            if 'i' in gateType:
                pbG_0[ZN], pbG_1[ZN] = pbG_1[ZN], pbG_0[ZN]
            return

        if gateType == "oa211" or gateType == "oai211":
            D1, D2, D3, D4 = inputPort
            Q = output[0]
            pbG_1[Q] = pbG_1[D3] * pbG_1[D4] * (pbG_1[D1] + pbG_1[D2] - pbG_1[D1] * pbG_1[D2])
            pbG_0[Q] = 1 - pbG_1[Q]
            if 'i' in gateType:
                pbG_0[Q], pbG_1[Q] = pbG_1[Q], pbG_0[Q]
            return

        if gateType == "oa2222" or gateType == "oai2222":
            D1, D2, D3, D4, D5, D6, D7, D8 = inputPort
            Q = output[0]
            pbG_1[Q] = (pbG_1[D1] + pbG_1[D2] - pbG_1[D1] * pbG_1[D2]) * (pbG_1[D3] + pbG_1[D4] - pbG_1[D3] * pbG_1[D4])
            pbG_1[Q] *= (pbG_1[D5] + pbG_1[D6] - pbG_1[D5] * pbG_1[D6]) * (
                    pbG_1[D7] + pbG_1[D8] - pbG_1[D7] * pbG_1[D8])
            pbG_0[Q] = 1 - pbG_1[Q]
            if 'i' in gateType:
                pbG_0[Q], pbG_1[Q] = pbG_1[Q], pbG_0[Q]
            return

        if gateType == "oa24" or gateType == "oai24":
            D1, D2, D3, D4, D5, D6 = inputPort
            Q = output[0]
            pbG_0[Q] = (1 - pbG_0[D1] * pbG_0[D2]) * (1 - pbG_0[D3] * pbG_0[D4] * pbG_0[D5] * pbG_0[D6])
            pbG_1[Q] = 1 - pbG_0[Q]
            if 'i' in gateType:
                pbG_0[Q], pbG_1[Q] = pbG_1[Q], pbG_0[Q]
            return

        if gateType == "oa322" or gateType == "oai322":
            D1, D2, D3, D4, D5, D6, D7 = inputPort
            Q = output[0]
            pbG_0[Q] = (1 - pbG_0[D1] * pbG_0[D2] * pbG_0[D3]) * (1 - pbG_0[D4] * pbG_0[D5]) * (
                    1 - pbG_0[D7] * pbG_0[D6])
            pbG_1[Q] = 1 - pbG_0[Q]
            if 'i' in gateType:
                pbG_0[Q], pbG_1[Q] = pbG_1[Q], pbG_0[Q]
            return

        if gateType == "oa32" or gateType == "oai32":
            D1, D2, D3, D4, D5 = inputPort
            Q = output[0]
            pbG_0[Q] = (1 - pbG_0[D1] * pbG_0[D2] * pbG_0[D3]) * (1 - pbG_0[D4] * pbG_0[D5])
            pbG_1[Q] = 1 - pbG_0[Q]
            if 'i' in gateType:
                pbG_0[Q], pbG_1[Q] = pbG_1[Q], pbG_0[Q]
            return

        if gateType == "oa13" or gateType == "oai13":
            D1, D2, D3, D4 = inputPort
            Q = output[0]
            pbG_0[Q] = pbG_1[D1] * (1 - pbG_0[D2] * pbG_0[D3] * pbG_0[D4])
            pbG_1[Q] = 1 - pbG_0[Q]
            if 'i' in gateType:
                pbG_0[Q], pbG_1[Q] = pbG_1[Q], pbG_0[Q]
            return

        if gateType == "oa321" or gateType == "oai321":
            D1, D2, D3, D4, D5, D6 = inputPort
            Q = output[0]
            pbG_0[Q] = (1 - pbG_0[D1] * pbG_0[D2] * pbG_0[D3]) * (1 - pbG_0[D4] * pbG_0[D5]) * pbG_1[D6]
            pbG_1[Q] = 1 - pbG_0[Q]
            if 'i' in gateType:
                pbG_0[Q], pbG_1[Q] = pbG_1[Q], pbG_0[Q]
            return

        if gateType == "oa1112" or gateType == "oai1112":
            D1, D2, D3, D4, D5 = inputPort
            Q = output[0]
            pbG_1[Q] = pbG_1[D1] * pbG_1[D2] * pbG_1[D3] * (pbG_1[D4] + pbG_1[D5] - pbG_1[D4] * pbG_1[D5])
            pbG_0[Q] = 1 - pbG_1[Q]
            if 'i' in gateType:
                pbG_0[Q], pbG_1[Q] = pbG_1[Q], pbG_0[Q]
            return

        if gateType == "ao22" or gateType == "aoi22":
            A1, A2, B1, B2 = inputPort
            ZN = output[0]
            p1, p2 = pbG_1[A1] * pbG_1[A2], pbG_1[B1] * pbG_1[B2]
            pbG_1[ZN] = p1 + p2 - p1 * p2
            pbG_0[ZN] = 1 - pbG_1[ZN]
            if "i" in gateType:
                pbG_0[ZN], pbG_1[ZN] = pbG_1[ZN], pbG_0[ZN]
            return

        if gateType == "oa22" or gateType == "oai22":
            A1, A2, B1, B2 = inputPort
            ZN = output[0]
            p1, p2 = pbG_0[A1] * pbG_0[A2], pbG_0[B1] * pbG_0[B2]
            pbG_0[ZN] = p1 + p2 - p1 * p2
            pbG_1[ZN] = 1 - pbG_0[ZN]
            if "i" in gateType:
                pbG_0[ZN], pbG_1[ZN] = pbG_1[ZN], pbG_0[ZN]
            return

        if gateType == "ao33" or gateType == "aoi33":
            A1, A2, A3, B1, B2, B3 = inputPort
            ZN = output[0]
            p1, p2 = pbG_1[A1] * pbG_1[A2] * pbG_1[A3], pbG_1[B1] * pbG_1[B2] * pbG_1[B3]
            pbG_1[ZN] = p1 + p2 - p1 * p2
            pbG_0[ZN] = 1 - pbG_1[ZN]
            if 'i' in gateType:
                pbG_1[ZN], pbG_0[ZN] = pbG_0[ZN], pbG_1[ZN]
            return

        if gateType == "oa33" or gateType == "oai33":
            A1, A2, A3, B1, B2, B3 = inputPort
            ZN = output[0]
            p1, p2 = pbG_0[A1] * pbG_0[A2] * pbG_0[A3], pbG_0[B1] * pbG_0[B2] * pbG_0[B3]
            pbG_0[ZN] = p1 + p2 - p1 * p2
            pbG_1[ZN] = 1 - pbG_0[ZN]
            if 'i' in gateType:
                pbG_1[ZN], pbG_0[ZN] = pbG_0[ZN], pbG_1[ZN]
            return

        if gateType == "ao211" or gateType == "aoi211":
            A, B, C1, C2 = inputPort
            ZN = output[0]
            p1, p2, p3 = pbG_1[A], pbG_1[B], pbG_1[C1] * pbG_1[C2]
            pbG_1[ZN] = p1 + p2 + p3 - p1 * p2 - p1 * p3 - p2 * p3 + p1 * p2 * p3
            pbG_0[ZN] = 1 - pbG_1[ZN]
            if "i" in gateType:
                pbG_0[ZN], pbG_1[ZN] = pbG_1[ZN], pbG_0[ZN]
            return

        if gateType == "oa211" or gateType == "oai211":
            A, B, C1, C2 = inputPort
            ZN = output[0]
            p1, p2, p3 = pbG_0[A], pbG_0[B], pbG_0[C1] * pbG_0[C2]
            pbG_0[ZN] = p1 + p2 + p3 - p1 * p2 - p1 * p3 - p2 * p3 + p1 * p2 * p3
            pbG_1[ZN] = 1 - pbG_0[ZN]
            if "i" in gateType:
                pbG_0[ZN], pbG_1[ZN] = pbG_1[ZN], pbG_0[ZN]
            return

        if gateType == "ao221" or gateType == "aoi221":
            A, B1, B2, C1, C2 = inputPort
            ZN = output[0]
            p1, p2, p3 = pbG_1[A], pbG_1[B1] * pbG_1[B2], pbG_1[C1] * pbG_1[C2]
            pbG_1[ZN] = p1 + p2 + p3 - p1 * p2 - p1 * p3 - p2 * p3 + p1 * p2 * p3
            pbG_0[ZN] = 1 - pbG_1[ZN]
            if 'i' in gateType:
                pbG_0[ZN], pbG_1[ZN] = pbG_1[ZN], pbG_0[ZN]
            return

        if gateType == "oa221" or gateType == "oai221":
            A, B1, B2, C1, C2 = inputPort
            ZN = output[0]
            p1, p2, p3 = pbG_0[A], pbG_0[B1] * pbG_0[B2], pbG_0[C1] * pbG_0[C2]
            pbG_0[ZN] = p1 + p2 + p3 - p1 * p2 - p1 * p3 - p2 * p3 + p1 * p2 * p3
            pbG_1[ZN] = 1 - pbG_0[ZN]
            if 'i' in gateType:
                pbG_0[ZN], pbG_1[ZN] = pbG_1[ZN], pbG_0[ZN]
            return

        if gateType == "ao222" or gateType == "aoi222":
            A1, A2, B1, B2, C1, C2 = inputPort
            ZN = output[0]
            p1, p2, p3 = pbG_1[A1] * pbG_1[A2], pbG_1[B1] * pbG_1[B2], pbG_1[C1] * pbG_1[
                C2]
            pbG_1[ZN] = p1 + p2 + p3 - p1 * p2 - p1 * p3 - p2 * p3 + p1 * p2 * p3
            pbG_0[ZN] = 1 - pbG_1[ZN]
            if 'i' in gateType:
                pbG_0[ZN], pbG_1[ZN] = pbG_1[ZN], pbG_0[ZN]
            return

        if gateType == "oa222" or gateType == "oai222":
            A1, A2, B1, B2, C1, C2 = inputPort
            ZN = output[0]
            p1, p2, p3 = pbG_0[A1] * pbG_0[A2], pbG_0[B1] * pbG_0[B2], pbG_0[C1] * pbG_0[
                C2]
            pbG_0[ZN] = p1 + p2 + p3 - p1 * p2 - p1 * p3 - p2 * p3 + p1 * p2 * p3
            pbG_1[ZN] = 1 - pbG_0[ZN]
            if 'i' in gateType:
                pbG_0[ZN], pbG_1[ZN] = pbG_1[ZN], pbG_0[ZN]
            return
        print(">>>", gateType)
    except BaseException as e:
        print(e)
        print(node_type[output[0]], gateType, inputPort, output)


def calculateSCOAP(CO_0, CO_1, CC, gateName: str, gateType: str, inputPort: list):
    """SCOAP testability analysis (placeholder function, to be implemented)."""
    if gateType == "input":
        return True


# ==============================================================================
# Part 7: Trojan Insertion Tools
# ==============================================================================

def writeVerilog(inputList, outputList, wireList,
                 file_path="/home/xzj/GNN_xzj/graphTransformer4HT/Data/combinationVerilogBench/", fileName="1",
                 gateInstanceInfo_all=None):
    """Write circuit instance information to a Verilog file.

    Args:
        inputList: Input signal list.
        outputList: Output signal list.
        wireList: Wire list.
        file_path: Output directory path.
        fileName: Output file name (without extension).
        gateInstanceInfo_all: Gate instance string list.
    """
    with open(file_path + fileName + ".v", "w") as f:
        f.write("module " + fileName + " (")
        for i in range(len(inputList)):
            if i % 8 == 0:
                f.write("\n\t")
            f.write(inputList[i] + ',')
        for i in range(len(outputList) - 1):
            if i % 8 == 0:
                f.write("\n\t")
            f.write(outputList[i] + ',')
        f.write(outputList[-1] + ");\ninput  ")
        for i in range(len(inputList) - 1):
            if i % 8 == 0:
                f.write("\n\t")
            f.write(inputList[i] + ',')
        f.write(inputList[-1] + ";\noutput  ")
        for i in range(len(outputList) - 1):
            if i % 8 == 0:
                f.write("\n\t")
            f.write(outputList[i] + ',')
        f.write(outputList[-1] + ";\nwire  ")
        for i in range(len(wireList) - 1):
            if i % 8 == 0:
                f.write("\n\t")
            f.write(wireList[i] + ',')
        f.write(wireList[-1] + ';\n')
        if gateInstanceInfo_all:
            for gate in gateInstanceInfo_all:
                f.write(gate)
        else:
            for gate in gateInstanceInfo_all:
                f.write(gate)
        f.write('endmodule')


def insert_trojan2(inputList, outputList, wireList, pb_1, pb_0, nodeInstance, output_gate, fileName, G, indexHashGate,
                   switchFactor):
    """Inject trojan circuit into target netlist.

    Samples rare nodes based on signal probability as trojan trigger inputs,
    reads trojan structure from template library, generates injected Verilog file.

    Args:
        inputList: Primary input signal list.
        outputList: Primary output signal list.
        wireList: Wire list.
        pb_1: Signal-to-probability-of-1 dict.
        pb_0: Signal-to-probability-of-0 dict.
        nodeInstance: Gate instance info list.
        output_gate: Signal-to-producing-gate mapping.
        fileName: Output file name prefix.
        G: NetworkX directed graph.
        indexHashGate: Index-to-gate-name list.
        switchFactor: Switching frequency list.
    """
    print(inputList)
    print(output_gate)
    print(indexHashGate)
    split = 588
    small_template = "/home/xzj/GNN_xzj/NET4RNT/Util/combine.json"
    large_template = "/home/xzj/GNN_xzj/NET4RNT/Util/final_rnt_template.json"
    trusthub_template = "/home/xzj/GNN_xzj/NET4RNT/Util/sample_trusthub_template.json"
    with open(trusthub_template, 'r') as json_file:
        trojan_dir = json.load(json_file)
    instanceStr_dir = {}
    for value in nodeInstance:
        module_type = value[0]
        instance_name = value[2]
        port = value[3]
        wire = value[4]
        for i in range(len(port)):
            port[i] = f'.{port[i]}({wire[i]})'
        port_str = ",".join(port)
        instance_str = f'{module_type} {instance_name}({port_str});\n'
        print(">>>>>>>", instance_str)
        instanceStr_dir[instance_name] = instance_str

    pb_1 = collections.OrderedDict(sorted(pb_1.items(), key=lambda item: item[1]))
    pb_0 = collections.OrderedDict(sorted(pb_0.items(), key=lambda item: item[1]))
    del pb_1["1"]
    del pb_1["0"]
    del pb_1["1x"]
    del pb_0["1"]
    del pb_0["0"]
    del pb_0["1x"]

    repeat = 2
    trojan_sample = list(range(0, len(trojan_dir)))

    count = 0
    threshold = [0.05, 0.1]

    def sampleWithArrange(min_value=0.05, max_value=0.1, sample_num=150):
        """Sample nodes within trigger probability range and remove redundant nodes with path relationships."""
        keys_in_range_1 = [key for key, value in pb_1.items() if
                           (min_value < value <= max_value) and key not in inputList and key not in outputList]
        keys_in_range_0 = [key for key, value in pb_0.items() if
                           (min_value < value <= max_value) and key not in inputList and key not in outputList]

        all_keys = (random.sample(keys_in_range_1, min(sample_num, len(keys_in_range_1))) +
                    random.sample(keys_in_range_0, min(sample_num, len(keys_in_range_0)))
                    )
        all_keys_dir = {}
        print("==========", all_keys)
        for p in range(len(all_keys)):
            all_keys_dir[output_gate[all_keys[p]]] = all_keys[p]
            all_keys[p] = indexHashGate.index(output_gate[all_keys[p]])
        all_keys.sort()

        sampled_nodes = set()
        for p in range(len(all_keys)):
            start_node = all_keys[p]
            for q in range(len(all_keys)):
                end_node = all_keys[q]
                if not nx.has_path(G, start_node, end_node):
                    sampled_nodes.add(end_node)
                else:
                    if start_node in sampled_nodes:
                        sampled_nodes.remove(start_node)
        sampled_nodes = list(sampled_nodes)
        final_sampled_nodes = sampled_nodes.copy()
        for p in range(len(sampled_nodes)):
            start_node = sampled_nodes[p]
            for q in range(p + 1, len(sampled_nodes)):
                end_node = sampled_nodes[q]
                if nx.has_path(G, start_node, end_node):
                    if start_node in final_sampled_nodes:
                        final_sampled_nodes.remove(start_node)
                elif nx.has_path(G, end_node, start_node):
                    if end_node in final_sampled_nodes:
                        final_sampled_nodes.remove(end_node)
        for p in range(len(final_sampled_nodes)):
            start_node = final_sampled_nodes[p]
            for q in range(p + 1, len(final_sampled_nodes)):
                end_node = final_sampled_nodes[q]
                if nx.has_path(G, start_node, end_node):
                    shortest_path = nx.shortest_path(G, start_node, end_node)
                    print(f"Shortest path from node {start_node} to node {end_node}: {shortest_path}")
                elif nx.has_path(G, end_node, start_node):
                    shortest_path = nx.shortest_path(G, end_node, start_node)
                    print(f"===========Shortest path from node {end_node} to node {start_node}: {shortest_path}")
        for p in range(len(final_sampled_nodes)):
            final_sampled_nodes[p] = all_keys_dir[indexHashGate[final_sampled_nodes[p]]]
        print(len(final_sampled_nodes), final_sampled_nodes)
        return final_sampled_nodes

    for p in range(len(trojan_sample)):
        trojan_index = trojan_sample[p]
        trojan_index = str(trojan_index)
        print('============================================================================')
        try:
            for k in range(repeat):
                import time
                start_time = time.time()
                gateInstanceInfo_dir = copy.deepcopy(instanceStr_dir)
                sample_node = sampleWithArrange(min_value=0.15, max_value=0.25, sample_num=200)
                sample_node_normal = sampleWithArrange(min_value=0.25, max_value=0.35, sample_num=5)
                trojan_trigger_list = []
                trojan_payload_list = []
                trojan_trigger, trojan_payload = trojan_dir[trojan_index]["trigger"], trojan_dir[trojan_index][
                    "payload"]

                sample_num = trojan_trigger.count("%s")
                trojan_input = random.sample(sample_node + sample_node_normal, sample_num)
                random.shuffle(trojan_input)
                trojan_trigger = trojan_trigger % tuple(trojan_input)
                print("Trojan circuit module:", trojan_trigger)
                payload_wire_num = trojan_payload.count("%s") // 2
                payload = [value for value in wireList if value not in trojan_input and "temp" not in value]
                payload_sample = random.sample(payload, payload_wire_num)
                for wire in payload_sample:
                    new_wire = "temp" + wire
                    gateInstanceInfo_dir[output_gate[wire]] = gateInstanceInfo_dir[output_gate[wire]].replace(
                        f'({wire})',
                        f'({new_wire})')
                payload_sample += payload_sample
                payload_sample.sort()
                trojan_payload = trojan_payload % tuple(payload_sample)
                print(trojan_payload)
                trojan_trigger_list.extend(trojan_trigger)
                trojan_payload_list.extend(trojan_payload)

                gateInstance_list = list(value for value in gateInstanceInfo_dir.values())
                gateInstance_list.extend(trojan_trigger_list)
                gateInstance_list.extend(trojan_payload_list)
                file_path = "/home/xzj/TrojanScope/data/trusthub/"
                end_time = time.time()
                run_time = end_time - start_time
                print(f'Trojan injection time: {run_time}')
                writeVerilog(inputList, outputList, wireList, file_path=file_path, fileName=fileName + str(count),
                             gateInstanceInfo_all=gateInstance_list)
                count += 1
        except Exception as e:
            print("An error occurred:", e)
    print("Generated trojan circuit count:", count)


def creat_trojan(nodeInstance):
    """Extract trigger and payload templates from trojan-injected netlist.

    Identifies keywords like 'troj'/'payload'/'trig' in instance/wire names,
    separating trojan circuit into trigger and payload parts.

    Args:
        nodeInstance: Gate instance info list.

    Returns:
        (trigger, payload): Trigger template string, payload template string.
    """
    trigger = ""
    payload = ""
    for value in nodeInstance:
        line = str(value)
        if "troj" in line.lower() or "payload" in line.lower() or "trig" in line.lower() or "trj" in line.lower() or "tj" in line.lower() or "trigger" in line.lower():
            module_type = value[0]
            instance_name = value[2]
            port = value[3]
            wire = value[4]
            for i in range(len(port)):
                if "clk" in port[i].lower() or "ck" in port[i].lower() or "clock" in port[i].lower():
                    port[i] = f'.{port[i]}({wire[i]})'
                    continue
                if ("troj" in wire[i].lower() or "trig" in wire[i].lower() or "trj" in wire[i].lower()
                        or "tj" in wire[i].lower()):
                    port[i] = f'.{port[i]}({wire[i]})'
                elif "temp" in wire[i].lower():
                    port[i] = f'.{port[i]}(temp%s)'
                else:
                    port[i] = f'.{port[i]}(%s)'
            port_str = ",".join(port)
            instance_str = f'{module_type} {instance_name}({port_str});\n'
            if "temp" in line.lower():
                payload += instance_str
            else:
                trigger += instance_str
    return trigger, payload


# ==============================================================================
# Part 8: Utility Functions
# ==============================================================================

def kOrderMatrix(edge, N, edge_embedding, indexEdge, node_embedding):
    """Build k-order reachability matrix, adding high-order positional encoding edges to graph.

    Computes k-order reachability via k-th power of sparse matrix, initializes new edge features as
    sum of endpoint node embeddings + zero vector.

    Args:
        edge: Edge index list [row_array, col_array].
        N: Number of nodes.
        edge_embedding: Edge feature list (appended in-place).
        indexEdge: Edge index name list (appended in-place).
        node_embedding: Node embedding list.

    Returns:
        edge_set: Updated edge set.
    """
    import torch
    from scipy.sparse import coo_matrix, csr_matrix, csc_matrix
    from torch_geometric.utils import from_scipy_sparse_matrix, add_self_loops
    print("Node count:", N)
    print("Original edge count:", len(edge[0]))
    edge_set = edge
    print(len(edge_set))
    print(edge_set)
    # Build k-order reachability matrix
    value = torch.ones(len(edge[0])).numpy()
    row_array, col_array = edge
    adj_csr_matrix = csr_matrix((value, (row_array, col_array)), shape=(N, N))

    k_adj_matrix = (adj_csr_matrix ** 3)
    print("k-order reachability:\n", k_adj_matrix.todense())

    k_edge, _ = from_scipy_sparse_matrix(k_adj_matrix)
    k_edge = k_edge.t().tolist()
    new_edge = []
    new_edg_embedding = []
    for e in k_edge:
        if e not in edge_set:
            new_edge.append(e)
            edge_embedding.append(node_embedding[e[0]] + node_embedding[e[1]] + [0, 0, 0])
            indexEdge.append(f'{e[0]}_{e[1]}')
            print(e, len(edge_embedding[-1]), indexEdge[-1], edge_embedding[-1])
    print("Newly added edges:\n", len(new_edge))
    edge_set = edge_set + new_edge

    print(len(edge_set), len(edge_embedding))
    return edge_set


def checkPath(node_num, edge, start_node, end_node):
    """Check whether a path exists between two nodes in a directed graph.

    Args:
        node_num: Total number of nodes.
        edge: Edge index list [row_array, col_array].
        start_node: Start node index.
        end_node: End node index.

    Returns:
        bool: Whether reachable.
    """
    G = nx.DiGraph()
    G.add_nodes_from(list(range(node_num)))
    edge_tuples = [(src, dst) for src, dst in zip(edge[0], edge[1])]
    G.add_edges_from(edge_tuples)
    is_reachable = nx.has_path(G, start_node, end_node)
    print(f"Node {start_node} to node {end_node} reachable: {is_reachable}")
    try:
        shortest_path = nx.shortest_path(G, start_node, end_node)
        print(f"Shortest path from node {start_node} to node {end_node}: {shortest_path}")
        return True
    except nx.NetworkXNoPath:
        print(f"No path between node {start_node} and node {end_node}.")

    return False


def read_json_file(file_path):
    """Read JSON file and return its content."""
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            data = json.load(file)
            return data
    except FileNotFoundError:
        print(f"Error: File not found {file_path}")
        return None
    except json.JSONDecodeError:
        print(f"Error: File {file_path} is not valid JSON format")
        return None
    except Exception as e:
        print(f"Unknown error occurred: {e}")
        return None


def filter_json_by_trigger(input_file: str) -> list:
    """Read a single JSON file, filter items whose trigger does not contain 'dff'."""
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        filtered_data = []
        for key, item in data.items():
            if 'trigger' in item and 'dff' not in item['trigger'].lower():
                item_with_source = {**item, 'source_key': key, 'source_file': input_file}
                filtered_data.append(item_with_source)

        return filtered_data

    except FileNotFoundError:
        print(f"Error: File not found {input_file}")
        return []
    except json.JSONDecodeError:
        print(f"Error: File {input_file} is not valid JSON format")
        return []
    except Exception as e:
        print(f"Unknown error occurred: {e}")
        return []


def merge_and_save_filtered_data(file1: str, file2: str, output_file: str):
    """Merge filtered results from two JSON files, re-number keys, and save to new file."""
    filtered1 = filter_json_by_trigger(file1)
    filtered2 = filter_json_by_trigger(file2)

    merged_list = filtered1 + filtered2
    merged_data = {str(i): item for i, item in enumerate(merged_list)}

    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(merged_data, f, indent=2)

        print(f"Merge complete, wrote {len(merged_data)} qualifying items to {output_file}")
        return merged_data

    except Exception as e:
        print(f"Error writing file: {e}")
        return None


# ==============================================================================
# Part 9: Main Entry Point
# ==============================================================================

if __name__ == "__main__":
    filepath = {0: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/AES",
                1: '/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/B15&19',
                2: '/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc',
                3: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS",
                4: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ITC99",
                5: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/OPENCORES",
                6: "/home/xzj/GNN_xzj/check/large",
                7: "/home/xzj/GNN_xzj/check/small",
                77: "/home/xzj/GNN_xzj/NET4RNT/data/newRareHT/2/normal",
                8: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC",
                9: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS",
                10: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",
                11: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/S",
                12: "/home/xzj/GNN_xzj/NET4RNT/data/EPFL_IWLS_Combine(5)",
                14: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/select_IWLS",
                18: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/select_EFPL_IWLS",

                19: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/sample_EFPL_IWLS",
                20: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/select_EFPL_IWLS",
                21: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/sample_single",
                22: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/sample",
                23: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
                24: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
                25: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
                26: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
                27: "/home/xzj/GNN_xzj/NET4RNT/data/rareHT_s38417/small",
                28: '/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850',
                29: "/home/xzj/GNN_xzj/NET4RNT/data/trusthubHT",
                30: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/sample_combine",
                31: "/home/xzj/GNN_xzj/NET4RNT/data/rareHT",
                32: "/home/xzj/GNN_xzj/NET4RNT/data/trusthubHT2",
                33: "/home/xzj/GNN_xzj/NET4RNT/RL/data/trusthub_single/select_EFPL_IWLS",

                }

    trojan_json = {}
    index = 0
    count = 0

    template_all = []
    for root, dirs, files in os.walk(filepath[77]):
        for file in files:
            ext = os.path.splitext(file)[1]
            if ext in ['.v', '.sv']:
                path = os.path.join(root, file)
                print("------->", path)
                count += 1
                try:
                    result = circuitParser2(path)
                    print(result)
                    # print(f"  [Done] Nodes={result[1].shape[0]}, Edges={result[0].shape[1]}")
                except Exception as e:
                    print(f"  [Failed] {e}")

    print(f"\nFound {count} Verilog files in total")
