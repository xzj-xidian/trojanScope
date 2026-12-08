"""
parseNetlist - gate-level Verilog netlist parsing module (OOP-refactored version)
======================================================

Overview:
    This module is the low-level core of the TrojanScope framework. It converts gate-level Verilog netlists into
    graph-structured data that can be processed by a GNN, and computes rich node/edge features.

Class structure:
    - GateInstance       : encapsulates the attributes of a single gate instance (replacing the original 5-tuple)
    - NetlistGraph       : encapsulates the parsed netlist graph data (replacing the original 10-tuple return value)
    - NetlistParser      : main netlist parser class (integrating the common logic of circuitParser2/3)
    - TrojanSampler      : Trojan template sampler (split off from the sample>0 branch of circuitParser2)
    - TrojanInjector     : Trojan injector (split off from the generate>0 branch of circuitParser2)

Module structure (by functional area):
    Part I - Data class definitions:
        - GateInstance           : gate instance data class
        - NetlistGraph           : netlist graph data class

    Part II - Verilog file reading and preprocessing:
        - readVerilogLines()     : read Verilog content line by line
        - process_assigns()      : process assign statements
        - lineFormation()        : format Verilog lines
        - parseline()            : extract input/output/wire signals
        - parseInstance()        : parse gate instances and port connections

    Part III - Netlist parser:
        - NetlistParser          : main parser class
        - TrojanSampler          : Trojan template sampling
        - TrojanInjector         : Trojan injection

    Part IV - Backward-compatible interfaces:
        - circuitParser2()       : main parser (delegates to NetlistParser)
        - circuitParser3()       : lightweight parser (delegates to NetlistParser)
        - netlist2Graph()        : convert a netlist to a graph

    Part V - Graph algorithms and feature computation:
        - topological_sorting_with_levels() : topological sorting and level computation
        - calculateLevel()       : BFS level computation
        - calculateGraphFeature(): graph structural feature computation

    Part VI - Signal probability computation:
        - project_pb()           : probability projection function
        - calculateProbabilityOfEachGate() : SCOAP-style recursive probability computation
        - calculateSCOAP()       : SCOAP testability analysis (placeholder)

    Part VII - Text embedding and Trojan utilities:
        - text2Embedding()       : gate-level text -> vector encoding
        - writeVerilog()         : write a Verilog file
        - insert_trojan2()       : automatic Trojan insertion
        - creat_trojan()         : extract Trojan templates from instances

    Part VIII - Helper utilities:
        - kOrderMatrix()         : K-order reachability matrix construction
        - checkPath()            : node reachability check
        - read_json_file()       : JSON file reading
        - filter_json_by_trigger(): JSON filtering
        - merge_and_save_filtered_data() : JSON merging

Node feature dimensions (12):
    - type one-hot (5): input / simple_combine / complex_combine / sequence_dff / sequence_sdff
    - in-degree + out-degree (2)
    - graph structural features (3): clustering coefficient + degree centrality + PageRank
    - probability features (3): pb1 + pb0 + switching frequency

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
# Module-level constant definitions
# ==============================================================================

# Gate type mapping table: map specific gate names to 5 unified categories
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

# List of unified gate-type categories (for one-hot encoding)
VERILOG_LIB = ["input", "simple_combine", "complex_combine", "sequence_sdff", "sequence_dff"]

# Output port name markers (used to distinguish gate input/output ports)
OUTPUT_PORT_NAMES = ["Q", "QN", "Y", "SO", "ZN", "Z", "IQ", "CO", "Cout"]

# Node numbering policy (corresponding to the "number by sorted level" ablation):
#   level  -- original behavior: nodes are numbered in order after sorting by (level, gate name). The index itself implies depth,
#             so "G<i>" in the gate-level text description is strongly correlated with the gate's topological position, and the text-embedding branch
#             can use the index directly as a proxy for depth without having to learn structure.
#   random -- nodes are numbered after a random permutation, decoupling index from depth so the model must use real structural features.
# Controlled by environment variable TS_NODE_ORDER; the default preserves the original behavior and does not affect already-built datasets.
NODE_ORDER_MODE = os.environ.get("TS_NODE_ORDER", "level").strip().lower()


# ==============================================================================
# Part I: Data class definitions
# ==============================================================================

@dataclass
class GateInstance:
    """Encapsulate the attributes of a single gate instance.

    Replaces the 5-tuple in the gateInstanceInfo list returned by the original parseInstance():
    [gateType, primType, instancename, portNames, connectionNames].

    Attributes:
        gate_type: original gate type (e.g. 'AND2X1', 'DFFX1').
        unified_type: unified gate type (e.g. 'and', 'dff', 'inv').
        instance_name: gate module instance name (e.g. 'U123').
        port_names: list of module port names (e.g. ['DIN1', 'DIN2', 'Q']).
        connection_names: list of module connection signals, one-to-one with port_names.
        input_nodes: list of input nodes (input signals extracted from connection_names).
        output_nodes: list of output nodes (output signals extracted from connection_names).
    """
    gate_type: str
    unified_type: str
    instance_name: str
    port_names: List[str]
    connection_names: List[str]
    input_nodes: List[str] = field(default_factory=list)
    output_nodes: List[str] = field(default_factory=list)

    def to_legacy_tuple(self) -> list:
        """Convert to the original 5-tuple format for backward compatibility."""
        return [self.gate_type, self.unified_type, self.instance_name,
                self.port_names, self.connection_names]


@dataclass
class NetlistGraph:
    """Encapsulate the parsed netlist graph data.

    Replaces the 10 return values of the original circuitParser2(), providing structured access.

    Attributes:
        edge_index: edge index list [[src_nodes], [dst_nodes]].
        node_feature: node feature matrix (list of lists).
        edge_feature: edge feature matrix (list of lists).
        node_label: list of node labels (0=normal, 1=Trojan).
        edge_label: list of edge labels.
        level: list of node topological levels.
        index_hash_gate: mapping list from index to gate instance name.
        index_hash_edge: mapping list from index to edge name.
        switch_frequency_list: list of switching frequencies for each node.
        gate_str_list: list of gate-level text descriptions for each node.
        node_instance_info: node instance info dict.
        gate_output: mapping from gate instance to output signal.
        output_gate: mapping from signal to the gate instance producing it.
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
        """Backward compatibility: return the same 10-tuple as the original circuitParser2."""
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
# Part II: Verilog file reading and preprocessing
# ==============================================================================

def read_verilog_files(directory: str) -> None:
    """Traverse a directory and print the paths of all Verilog (.v/.sv) files."""
    for root, dirs, files in os.walk(directory):
        for file in files:
            ext = os.path.splitext(file)[1]
            if ext in ['.v', '.sv']:
                path = os.path.join(root, file)
                print("------->", path)


def readVerilogLines(f, newline: str) -> Generator[str, None, None]:
    """Read Verilog content line by line from a file object, split by the given newline delimiter, and remove backslashes.

    Args:
        f: file object.
        newline: line-break delimiter.

    Yields:
        Verilog code fragments line by line.
    """
    buf = ""
    while True:
        while newline in buf:
            pos = buf.index(newline)
            yield buf[:pos]  # Generate a description of one gate
            buf = buf[pos + len(newline):]
        chunk = f.read(4096).replace("\\", "")
        if not chunk:
            yield buf
            break
        buf += chunk


def process_assigns(line_list: list, prim_output: list) -> list:
    """Process Verilog assign statements, converting continuous assignments into gate-instance format.

    Builds a multiple-port replacement mapping (d1: many-to-one, d2: one-to-one)
    to eliminate the interference of assign statements with subsequent gate-instance parsing.

    Args:
        line_list: list of Verilog lines.
        prim_output: list of primary output signals.

    Returns:
        Processed list of Verilog lines.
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
    # Compute the valid mapping for multiple-port replacement
    d1 = dict()  # Many-to-one mapping
    d2 = dict()  # One-to-one mapping
    for value in blacklist:
        if value[1] in d2:  # If d2 contains a mapping that can override value[1]
            d1[d2[value[1]]].append(value[0])  # Merge the current mapping into the existing mapping set
            d2[value[0]] = d2[value[1]]  # Update the one-to-one mapping
        elif value[0] in d1:  # If d1 contains a mapping set that can be overridden by value[1]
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
        # Find the positions of the first and second spaces
        first_space_index = line.find(' ')
        second_space_index = line.find(' ', first_space_index + 1)

        # Keep the first and second spaces and delete the others
        if first_space_index != -1 and second_space_index != -1:
            line = line[:second_space_index + 1] + line[second_space_index + 1:].replace(' ', '')

        if "module" in line or "input" in line in line or 'assign' in line or "wire" in line:
            continue
        for key in d2.keys():
            if f"({key})" in line:
                if "asquared[0]" in key:
                    print(key, "------before:", line)
                line = line.replace(f"({key})", f"({d2[key]})")  # Replace ports to eliminate the assign statement
                if "asquared[0]" in key:
                    print("------after:", line)

        verilog.append(line)
    return verilog


def lineFormation(verilog_lines):
    """Format a Verilog line: remove extra spaces, handle comments, clean up empty DFF ports."""
    for num, line in enumerate(verilog_lines):
        line = re.sub(' +', ' ', line)  # Remove extra spaces from the statement
        if 'DFF' in line and '.QN()' in line:
            line = re.sub(',\s*.QN\(\)', '', line)
        if "module" in line or "input" in line or "output" in line:
            continue
        if '//' in line:
            line = " "
        verilog_lines[num] = line.replace('\n', '').strip()
    return verilog_lines


def parseline(trojanBench):
    """Read a Verilog file and extract input/output/wire signal lists.

    Args:
        trojanBench: path to the Verilog file.

    Returns:
        A 4-tuple (verilog_lines, primInput, primOutput, wire).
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
    # Extract input, output, and wire signals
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

    Extract the type, instance name, ports, and connections of every gate instance from formatted Verilog lines.

    Args:
        verilog_lines: list of formatted Verilog lines.
        prim_input: list of primary input signals.
        prim_output: list of primary output signals.
        wire: list of wire signals.
        output_name: list of output port name markers.

    Returns:
        5-tuple (gateInstanceInfo, nodes, gate_output, output_gate, gateInstanceInfoDir).
        - gateInstanceInfo: [[original gate type, unified gate type, instance name, port list, connection list], ...]
        - nodes: list of all gate instance names
        - gate_output: {instance name: [list of output signals]}
        - output_gate: {signal name: instance name producing that signal}
        - gateInstanceInfoDir: {instance name: original Verilog line}
    """
    lib = {'input': 'input', 'and': 'and',
           'bufx': 'buf', 'ibuffx': 'buf', 'clkbufx': "buf", 'nbuffx': 'buf', 'nb': 'buf', 'buf': 'buf',
           'dffarx': 'dffass', 'tlatx': "tlatx", 'dffnx': 'dff', 'dffx': 'dff', 'lsdnenx': 'dff',
           'lsdnx': 'lsdnx', 'dffcs': 'dffcs', 'dffles': 'dffles', 'dffs': 'dff', 'dffp': 'dff',
           'haddx': 'haddx', 'faddx': 'faddx', 'addhx': 'haddx', 'addfx': 'faddx', 'dffsx': 'dffsx',
           # Half adders synthesized by DC carry an XL suffix (ADDHXL); being unregistered previously caused KeyError.
           'addhxl': 'haddx', 'faddxl': 'faddx',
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
        line = re.sub(' +', ' ', line)  # Remove extra spaces from the statement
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
# Part III: Main netlist parser class
# ==============================================================================

class NetlistParser:
    """Main netlist parser class.

    Integrates the common logic of the original circuitParser2() and circuitParser3(),
    providing a structured parsing flow.

    Parsing flow:
        1. _read_and_preprocess(): read Verilog + process assigns + parse gate instances
        2. _build_topology(): build nodeInstanceInfo + topological sorting
        3. _compute_probabilities(): call calculateProbabilityOfEachGate
        4. _build_features(): build node/edge feature matrices (used only by parse())
        5. _generate_text_descriptions(): generate gate-level text descriptions (used only by parse())

    Usage:
        parser = NetlistParser("/path/to/netlist.v", threshold=0.5)
        graph = parser.parse()           # full parse, returns NetlistGraph
        result = parser.parse_lite()     # lightweight parse, returns Qf-related tuple
    """

    def __init__(self, filepath: str, threshold: float = 0.5):
        """Initialize the parser.

        Args:
            filepath: path to the Verilog netlist file.
            threshold: rare-net determination threshold.
        """
        self.filepath = filepath
        self.threshold = threshold

        # Products of the preprocessing stage
        self._verilog_lines: List[str] = []
        self._primInput: List[str] = []
        self._primOutput: List[str] = []
        self._wire: List[str] = []
        self._gateInstanceInfo: List[list] = []
        self._nodes: List[str] = []
        self._gate_output: Dict[str, list] = {}
        self._output_gate: Dict[str, str] = {}
        self._gateInstanceInfoDir: Dict[str, str] = {}

        # Products of the topology-building stage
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
        """Read the Verilog file and preprocess it (common logic).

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

        Convert the circuit into a directed graph, distinguish input/output ports, build adjacency relations,
        then perform BFS level computation and topological sorting.

        Args:
            include_output_nodes: whether to add primary output signals to nodeInstanceInfo
                                  (needed by circuitParser3, not by circuitParser2).
        """
        self._level_dict = dict()
        self._nodeInstanceInfo = dict()
        effect_input = set()
        effect_output = set()

        # Iterate over all gate instances to build nodeInstanceInfo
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

                if ports[i] in OUTPUT_PORT_NAMES:  # Output ports
                    if connections[i] in self._primOutput:
                        if include_output_nodes:
                            self._nodeInstanceInfo[connections[i]] = ["output", [], []]
                        self._pb1_edge[connections[i]] = 0.5
                        self._pb0_edge[connections[i]] = 0.5
                        effect_output.add(connections[i])
                    output_node.append(connections[i])
                else:  # Input ports
                    if connections[i] in self._primInput or connections[i] not in self._output_gate:
                        self._level_dict[connections[i]] = 1
                        effect_input.add(connections[i])
                        self._nodeInstanceInfo[connections[i]] = ["input", [], []]
                        self._pb1_edge[connections[i]] = 0.5
                        self._pb0_edge[connections[i]] = 0.5
                    input_node.append(connections[i])

        # Add input signals to the mapping
        self._effect_input = list(effect_input)
        self._effect_output = list(effect_output)
        for input_wire in self._effect_input:
            self._gate_output[input_wire] = [input_wire]
            self._output_gate[input_wire] = input_wire

        # Build the edge adjacency list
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
        # calculateLevel covers only gates reachable from the primary inputs; isolated/floating gates (e.g.
        # g91700 in ITC'99 b20_1) never enter _level_dict, so a later lookup by name raises
        # ValueError ('g91700' is not in list). Skipping such edges would change the circuit topology,
        # so missing nodes are appended to the last level to keep the node set consistent with the edge set.
        missing = [n for n in random_node if n not in self._level_dict]
        if missing:
            tail = max(self._level_dict.values()) if self._level_dict else 1
            for n in missing:
                self._level_dict[n] = tail
        level_list = sorted(self._level_dict.items(), key=lambda x: (x[1], x[0]))
        random_node = [value[0] for value in level_list]
        # Edge endpoint remapping: list.index is O(n), degrading to
        # O(E·V) (empirically over half of b17's parsing time); switched to a dict for O(1).
        index_of = {name: i for i, name in enumerate(random_node)}
        for idx in range(len(random_edge[0])):
            random_edge[0][idx] = index_of[random_edge[0][idx]]
            random_edge[1][idx] = index_of[random_edge[1][idx]]
        sorted_nodes, self._level_dict = topological_sorting_with_levels(random_node, random_edge)

        if NODE_ORDER_MODE == "random":
            # Random numbering: only changes node ordering, not level values or the edge set.
            # The seed is derived from the file path, so the same netlist always gets the same permutation (reproducible).
            order = list(self._level_dict.keys())
            random.Random(self.filepath).shuffle(order)
            self._level_list = [(n, self._level_dict[n]) for n in order]
        else:
            self._level_list = sorted(self._level_dict.items(), key=lambda x: (x[1], x[0]))
        print(self._level_list)
        # With random numbering the last level is not necessarily at the end of the list; take the global maximum instead
        self._max_level = max(v for _, v in self._level_list)
        self._gateMapIndex = dict()
        self._indexHashGate = []
        for index, value in enumerate(self._level_list):
            gate = self._level_list[index][0]
            self._gateMapIndex[gate] = index
            self._indexHashGate.append(gate)

    def _compute_probabilities(self) -> None:
        """Call calculateProbabilityOfEachGate to compute the signal probability of every node."""
        print("Node instances", len(self._nodeInstanceInfo))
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

        Format each gate instance as a natural-language description, e.g.:
        'Driven by logic gates {G3, G4}, the and logic gate G2 can drive gates {G5, G6}.'
        """
        for key, value in self._nodeInstanceInfo.items():
            out_drive = []
            if key in self._edge_instance.keys():
                out_drive = self._edge_instance[key]
                for i in range(len(out_drive)):
                    out_drive[i] = "G" + str(self._gateMapIndex[out_drive[i]])

            if len(value[1]) == 0:
                # Primary input nodes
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

        # Initialize elements related to node features
        label = [0 for _ in range(len(indexHashGate))]
        node_type = [[0.0 for _ in range(len(VERILOG_LIB))] for _ in range(len(indexHashGate))]
        rare_input = [0.0 for _ in range(len(indexHashGate))]
        rare_output = [0.0 for _ in range(len(indexHashGate))]

        # Initialize elements related to edge features
        edge_list = []
        edgeMapIndex = dict()
        indexHashEdge = []

        # Iterate over all nodes, building node types + the edge list
        for ins_name, ins_info in self._nodeInstanceInfo.items():
            line = ins_name + str(ins_info)
            ins_index = int(gateMapIndex[ins_name])
            new_type = GATE_TYPE_MAP[ins_info[0]]
            node_type[ins_index][VERILOG_LIB.index(new_type)] = 1
            # Trojan label determination
            if ("troj" in line.lower() or "trig" in line.lower() or "trj" in line.lower()
                    or "tj" in line.lower() or "trigger" in line.lower() or "tmp" in line.lower()):
                if "temp" not in line.lower():
                    pass  # text_label has been removed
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
        print("Number of edges:", len(edge_list))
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

        # Compute the switching frequency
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
        """Execute the full parsing flow and return a NetlistGraph object.

        Flow: read -> instantiate -> topological sort -> probability computation -> text description -> feature construction

        Returns:
            NetlistGraph: a structured object encapsulating all graph data.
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
        """Lightweight parse that computes only the quiet factor Qf.

        Corresponds to the original circuitParser3(); does not build full graph features.

        Returns:
            (nodeInstanceInfo, gateInstanceInfoDir, Qf, pb0_edge, gate_output)
        """
        print(f"============================={self.filepath}=============================")
        self._read_and_preprocess()
        self._build_topology(include_output_nodes=True)
        self._compute_probabilities()

        # Compute the quiet factor Qf = exp(-SP_0 * SP_1)
        Qf = [0.0 for _ in range(len(self._indexHashGate))]
        for i in range(len(self._indexHashGate)):
            output = self._gate_output[self._indexHashGate[i]]
            liveness = self._pb0_edge[output[0]] * (1 - self._pb0_edge[output[0]])
            Qf[i] = math.exp(-liveness)

        return self._nodeInstanceInfo, self._gateInstanceInfoDir, Qf, self._pb0_edge, self._gate_output


class TrojanSampler:
    """Trojan template sampler.

    Split off from the sample>0 branch of circuitParser2; randomly samples gate instances
    from the parsed circuit graph to generate Trojan trigger templates.

    Usage:
        parser = NetlistParser(filepath)
        parser.parse()  # perform full parsing first
        sampler = TrojanSampler(parser)
        templates = sampler.sample(num_templates=300)
    """

    def __init__(self, parser: NetlistParser):
        """Initialize the sampler.

        Args:
            parser: a NetlistParser instance that has already called parse().
        """
        self._parser = parser

    def sample(self, num_templates: int = 300) -> list:
        """Perform Trojan template sampling.

        Randomly select gate instances from the latter half of the circuit and trace upward to build trigger templates.

        Args:
            num_templates: number of templates to sample.

        Returns:
            template_json: list of [[trigger_str, payload_str], ...] templates.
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
            # Build the outgoing-edge mapping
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

    Split off from the generate>0 branch of circuitParser2; calls insert_trojan2()
    to inject a Trojan circuit into the target netlist.

    Usage:
        parser = NetlistParser(filepath)
        graph = parser.parse()
        injector = TrojanInjector(parser, graph)
        injector.inject()
    """

    def __init__(self, parser: NetlistParser, graph: NetlistGraph):
        """Initialize the injector.

        Args:
            parser: a NetlistParser instance that has already called parse().
            graph: the NetlistGraph object returned by parse().
        """
        self._parser = parser
        self._graph = graph

    def inject(self) -> None:
        """Perform Trojan injection.

        Build a NetworkX directed graph and call insert_trojan2() to complete the injection.
        """
        parser = self._parser
        graph = self._graph
        file_name = parser.filepath.split("/")[-1][:-2]
        # Build the directed graph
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
# Part IV: Backward-compatible interfaces
# ==============================================================================

def project_pb(ab, k=10):
    """Project a*b into [0,1] (the current implementation returns the value unchanged)."""
    return ab


def circuitParser2(filepath: str, generate: int = 0, sample: int = 0, threshold: float = 0.5):
    """Parse a gate-level Verilog netlist and build node/edge features of the circuit graph (backward-compatible interface).

    Internally delegates to the NetlistParser class.

    Args:
        filepath: path to the Verilog netlist file.
        generate: whether to perform Trojan injection (0=no, 1=yes).
        sample: whether to perform template sampling (0=no, 1=yes).
        threshold: rare-net determination threshold.

    Returns:
        When sample>0, returns the template_json list;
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
    """Lightweight parser that computes only the quiet factor Qf (backward-compatible interface).

    Internally delegates to NetlistParser.parse_lite().

    Args:
        filepath: path to the Verilog netlist file.

    Returns:
        (nodeInstanceInfo, gateInstanceInfoDir, Qf, pb0_edge, gate_output)
    """
    parser = NetlistParser(filepath)
    return parser.parse_lite()


def netlist2Graph(filepath, generate=0, sample=0, threshold=0.9):
    """Parse a netlist into graph structure (anonymized format for LLM text descriptions).

    Unlike circuitParser2, this function:
    - stores node information in dict format ({"type", "input_wire", "output_wire"})
    - assigns anonymized names to gate instances and signals (G0, G1, PI0, PO0, s0, s1, ...)
    - does not compute signal probabilities or graph features

    Args:
        filepath: path to the Verilog netlist file.
        generate: retained parameter (unused).
        sample: retained parameter (unused).
        threshold: retained parameter (unused).

    Returns:
        nodeInstanceInfo: dict from node name to {"type", "input_wire", "output_wire"}.
    """
    print(f"============================={filepath}=============================")

    verilog_lines, primInput, primOutput, wire = parseline(filepath)
    verilog_lines = lineFormation(verilog_lines)
    verilog_lines = process_assigns(verilog_lines, primOutput)

    gateInstanceInfo, nodes, gate_output, output_gate, gateInstanceInfoDir = parseInstance(
        verilog_lines, primInput, primOutput, wire, OUTPUT_PORT_NAMES)

    # Randomize the numbering of gate instances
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

    # Build node information (dict format)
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

    # Assign anonymous indices to primary inputs/primary outputs
    primary_input = list(primary_input)
    for i in range(len(primary_input)):
        node_dir[primary_input[i]] = "PI" + str(i)

    primary_output = list(primary_output)
    for i in range(len(primary_output)):
        node_dir[primary_output[i]] = "PO" + str(i)

    # Assign anonymous indices to all signals
    all_signal = list(all_signal)
    random.shuffle(all_signal)
    signal_dir = {}
    for i in range(len(all_signal)):
        if all_signal[i] in primary_input or all_signal[i] in primary_output:
            signal_dir[all_signal[i]] = node_dir[all_signal[i]]
        else:
            signal_dir[all_signal[i]] = "s" + str(i)
    print(signal_dir)

    # Replace signal names with anonymous indices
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
# Part V: Graph algorithms and feature computation
# ==============================================================================

def break_cycles(G) -> int:
    """Delete all back edges in one DFS pass, turning the directed graph into a DAG in place.

    Equivalent to the original "repeatedly call nx.find_cycle and delete the last edge of the cycle": nx.find_cycle returns
    exactly the cycle containing the first back edge encountered by DFS; deleting it and restarting DFS from the same entry
    yields the next back edge, so both approaches end up deleting the same set of edges.
    Empirically, the number of deleted edges and every node's level are identical for b03/b05/b14.

    Motivation: the original implementation rescanned the whole graph for each feedback edge, costing O(#cycles x (V+E)). ITC'99
    sequential circuits have very many feedback edges (b14 has 1411, with a maximum strongly connected component of 6580/8712 nodes);
    empirically b14 took 35.1 s for a single parse and b19 (300k lines) took hours, making large-scale data generation impossible.
    Switching to a single DFS reduced b14 to 0.05 s.

    Args:
        G: networkx.DiGraph whose back edges are deleted in place.

    Returns:
        Number of back edges deleted.
    """
    # Take a snapshot of the adjacency list: edge deletion must not invalidate the iterator being traversed
    succ = {u: list(G.successors(u)) for u in G.nodes()}
    state = {}                     # 0/default = unvisited, 1 = on the stack, 2 = completed
    removed = 0
    for root in G.nodes():
        if state.get(root, 0):
            continue
        state[root] = 1
        stack = [[root, 0]]
        while stack:
            frame = stack[-1]
            u = frame[0]
            if frame[1] < len(succ[u]):
                v = succ[u][frame[1]]
                frame[1] += 1
                s = state.get(v, 0)
                if s == 0:
                    state[v] = 1
                    stack.append([v, 0])
                elif s == 1:       # An edge pointing to an ancestor on the stack is a back edge
                    G.remove_edge(u, v)
                    removed += 1
            else:
                state[u] = 2
                stack.pop()
    return removed


def topological_sorting_with_levels(g_node: list, edges: list) -> tuple:
    """Perform topological sorting on the circuit's directed graph and compute each node's topological level.

    Algorithm:
    1. Build a NetworkX directed graph
    2. Identify and break cycles: delete all back edges in one DFS pass (see break_cycles)
    3. BFS-style topological sort: start from nodes with in-degree 0 and propagate level values layer by layer

    Args:
        g_node: list of node names.
        edges: edge index list with shape (2, num_edges).

    Returns:
        (sorted_nodes, level_dir): sorted node names and a dict from node name to level.
    """
    G = nx.DiGraph()
    G.add_nodes_from(list(range(len(g_node))))
    edge_tuples = [(src, dst) for src, dst in zip(edges[0], edges[1])]
    G.add_edges_from(edge_tuples)

    # Identify and break cycles in the graph
    break_cycles(G)

    # Perform topological sorting and record the topological level of each node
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
    """Compute topological-structural features of the circuit graph.

    Compute for each node: in-degree, out-degree, local clustering coefficient, degree centrality, and PageRank.

    Args:
        node: list of node names.
        edges: edge index list with shape (2, num_edges).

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
    """Compute each gate's topological level in the circuit using BFS.

    Propagate layer by layer from the primary inputs, using nx.has_path to detect cycles and avoid infinite loops.

    Args:
        gate_level: dict from gate to level (updated in place).
        edge: adjacency list from node to successor nodes.
        prim_input: list of primary input nodes.
        g_node: list of node names.
        edges: edge index list with shape (2, num_edges).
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

    Uses a HuggingFace pretrained model (mean pooling + L2 normalization).

    Args:
        gateStr: list of gate-level text descriptions.

    Returns:
        sentence_embeddings: normalized text embedding tensor.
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
# Part VI: Signal probability computation (core algorithm, kept unchanged)
# ==============================================================================

def calculateProbabilityOfEachGate(pbG_1: dict, pbG_0: dict, gateType: str, inputPort: list, output: list,
                                   node_type: dict, outputgate: dict, record: dict, depth: int = 0) -> None:
    """Recursively compute the signal probability of each gate's output, using a SCOAP-like method.

    Core idea:
    - pbG_1[node] is the probability that node outputs logic 1
    - pbG_0[node] is the probability that node outputs logic 0
    - recursively compute all input nodes with undetermined probabilities first, then derive the output probability by gate type
    - a depth limit (depth=20) prevents infinite recursion (in the presence of cycles)

    Supported gate types: inv, and, or, nand, nor, xor, xnor, buf, dff family, mux, aoi/oai complex gates, etc.

    Args:
        pbG_1: dict from node to probability of outputting 1 (updated in place).
        pbG_0: dict from node to probability of outputting 0 (updated in place).
        gateType: type string of the current gate.
        inputPort: list of input ports.
        output: list of output ports.
        node_type: mapping from node name to (gate type, input port list, output port list).
        outputgate: mapping from signal to the gate producing it.
        record: set of already-processed nodes (prevents repeated recursion).
        depth: current recursion depth.
    """
    if len(inputPort) == 0 or len(output) == 0:
        return
    if depth >= 30:
        pbG_1[output[0]] = 0.5
        pbG_0[output[0]] = 0.5
        return
    # Recursively compute all input nodes whose probabilities are not yet determined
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
    probability0, probability1 = 1, 1  # The probabilities that all inputs are 0 and that all inputs are 1, respectively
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
            pbG_1[output[0]] = probability1  # Output is 1 only when all inputs are 1; otherwise it is 0
            pbG_0[output[0]] = 1 - probability1
            return

        if gateType == "or":
            for port in inputPort:
                probability0 *= pbG_0[port]
            pbG_1[output[0]] = 1 - probability0  # Output is 0 only when all inputs are 0; otherwise it is 1
            pbG_0[output[0]] = probability0
            return

        if gateType == "nand" or gateType == "isolandx":  # isolandx is equivalent to an isolated NAND gate
            for port in inputPort:
                probability0 *= pbG_1[port]
            pbG_1[output[0]] = 1 - probability0  # Output is 0 only when all inputs are 1; otherwise it is 1
            pbG_0[output[0]] = probability0
            return

        if gateType == "nor":
            for port in inputPort:
                probability0 *= pbG_0[port]
            # Output is 1 only when all inputs are 0; otherwise it is 0
            pbG_1[output[0]] = probability0
            pbG_0[output[0]] = 1 - probability0
            return

        if gateType == "xor":
            for port in inputPort:
                probability0 *= pbG_0[port]
                probability1 *= pbG_1[port]
            # Output is 0 only when all inputs are identical; otherwise it is 1
            pbG_1[output[0]] = 1 - probability0 - probability1
            pbG_0[output[0]] = probability0 + probability1
            return

        if gateType == "xnor":
            for port in inputPort:
                probability0 *= pbG_0[port]
                probability1 *= pbG_1[port]
            # Output is 1 only when all inputs are identical; otherwise it is 0
            pbG_1[output[0]] = probability0 + probability1
            pbG_0[output[0]] = 1 - probability0 - probability1
            return

        if gateType == "buf" or gateType == "lsdnx":  # Set the buffer output to follow its input; lsdnx is essentially a D flip-flop, so its output approximately follows its input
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

        if gateType == "lsdnenx":  # Active on the rising edge of the clock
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

        # Newly added components from smic18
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
# Part VII: Trojan insertion utilities
# ==============================================================================

def writeVerilog(inputList, outputList, wireList,
                 file_path="/home/xzj/GNN_xzj/graphTransformer4HT/Data/combinationVerilogBench/", fileName="1",
                 gateInstanceInfo_all=None):
    """Write circuit instance information to a Verilog file.

    Args:
        inputList: list of input signals.
        outputList: list of output signals.
        wireList: list of nets.
        file_path: output directory path.
        fileName: output file name (without extension).
        gateInstanceInfo_all: list of gate instance strings.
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


# ==============================================================================
# Reusable subprocedures and multi-module extensions of insert_trojan2 (line-by-line consistent with the original injection logic)
# ==============================================================================

def _build_instance_table(nodeInstance):
    """Render gate instance information into a dict of Verilog statements (instance name -> statement), as in the original insert_trojan2."""
    table = {}
    for value in nodeInstance:
        module_type = value[0]
        instance_name = value[2]
        port = value[3]
        wire = value[4]
        for i in range(len(port)):
            port[i] = f'.{port[i]}({wire[i]})'
        port_str = ",".join(port)
        instance_str = f'{module_type} {instance_name}({port_str});\n'
        table[instance_name] = instance_str
    return table


def _ensure_trailing_slash(path):
    """Ensure the output directory ends with '/' so writeVerilog can concatenate file names."""
    return path if path.endswith("/") else path + "/"


def sample_with_arrange(pb_1, pb_0, G, output_gate, indexHashGate, inputList, outputList,
                        min_value=0.15, max_value=0.25, sample_num=200, forbidden_nodes=None):
    """Sample nodes matching the trigger-probability range and remove redundant nodes with path relations.

    Line-by-line consistent with sampleWithArrange embedded in insert_trojan2: collect candidates from both pb_1/pb_0 sides
    (rare-1 and rare-0) within (min_value, max_value], randomly take sample_num from each side, map to graph nodes, then use
    reachability checks to remove redundant nodes having upstream/downstream relations, returning a path-independent list of net names.

    Sampling on both pb sides is exactly what keeps the original implementation balanced between "rare 0" and "rare 1" nodes:
    trigger inputs do not degenerate to all-0 or all-1.

    Args:
        forbidden_nodes: extra set of forbidden nodes (graph node indices). If given, any candidate reachable from or to these
            nodes in either direction is also removed -- used in multi-module injection to keep trigger nets of different modules path-independent.
    """
    # Candidates must be internal nets driven by a gate (present in output_gate). Apart from inputList/outputList,
    # output_gate is used as a fallback to avoid missing nets due to inconsistent port naming (e.g. ccyc_addr_in[13]), which would cause
    # a later KeyError at output_gate[key]. Using internal rare nets as triggers is appropriate anyway.
    keys_in_range_1 = [key for key, value in pb_1.items() if
                       (min_value < value <= max_value) and key not in inputList
                       and key not in outputList and key in output_gate]
    keys_in_range_0 = [key for key, value in pb_0.items() if
                       (min_value < value <= max_value) and key not in inputList
                       and key not in outputList and key in output_gate]

    all_keys = (random.sample(keys_in_range_1, min(sample_num, len(keys_in_range_1))) +
                random.sample(keys_in_range_0, min(sample_num, len(keys_in_range_0))))
    all_keys_dir = {}
    for p in range(len(all_keys)):
        all_keys_dir[output_gate[all_keys[p]]] = all_keys[p]
        all_keys[p] = indexHashGate.index(output_gate[all_keys[p]])
    all_keys.sort()

    if forbidden_nodes:
        kept = []
        for node in all_keys:
            bad = False
            for fn in forbidden_nodes:
                if nx.has_path(G, node, fn) or nx.has_path(G, fn, node):
                    bad = True
                    break
            if not bad:
                kept.append(node)
        all_keys = kept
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
        final_sampled_nodes[p] = all_keys_dir[indexHashGate[final_sampled_nodes[p]]]
    return final_sampled_nodes


def _format_one_trojan(instance_table, trojan_trigger, trojan_payload, sample_node,
                       sample_node_normal, wireList, output_gate):
    """Inject one Trojan module into instance_table (the gate-instance statement table, modified in place), returning (trigger_str, payload_str).

    Line-by-line consistent with the single-module injection logic embedded in insert_trojan2:
      - number of trigger inputs = number of %s placeholders in the trigger template;
      - trigger inputs = need items randomly taken from (sample_node + sample_node_normal) and shuffled;
      - number of payload nets = number of %s placeholders in the payload template // 2, taken randomly from wireList
        (excluding trigger inputs and temp nets), renaming the driving gate's output to temp<wire>;
      - payload is sorted by (payload_wires * 2) and filled into the template.
    """
    sample_num = trojan_trigger.count("%s")
    trojan_input = random.sample(sample_node + sample_node_normal, sample_num)
    random.shuffle(trojan_input)
    trigger = trojan_trigger % tuple(trojan_input)

    payload_wire_num = trojan_payload.count("%s") // 2
    # A payload net must be driven by some gate (present in output_gate), otherwise a primary input could be selected, causing
    # a later KeyError at output_gate[w] (a latent flaw of the original insert_trojan2, fixed here).
    payload = [value for value in wireList
               if value not in trojan_input and "temp" not in value and value in output_gate]
    payload_sample = random.sample(payload, payload_wire_num)
    for wire in payload_sample:
        new_wire = "temp" + wire
        gate = output_gate[wire]
        instance_table[gate] = instance_table[gate].replace(f'({wire})', f'({new_wire})')
    payload_sample += payload_sample
    payload_sample.sort()
    payload = trojan_payload % tuple(payload_sample)
    return trigger, payload



# ===========================================================================
# [ST-BAND] Sample from the insertion band defined by St = exp(-2 P (1-P))
# Consistent with the R_imp convention of Algorithm 2 in the supplementary material; injected by _patch_st_band.py.
# ===========================================================================

def stealth_from_p(p1, p0=None, mode="paper"):
    """Stealthiness St of a single net.

    mode="paper": St = exp(-2 P (1-P)), where P is the static probability of the signal being 1.
        Verbatim consistent with exp(-2 P_v \\bar{P}_v) in Definition 1 of the main paper and
        exp(-2*SP*(1-SP)) in the supplementary material; symmetric under P <-> 1-P.
    mode="model": St = exp(-2 * pb0 * pb1), exactly matching the St on runtime node features
        (x[:,-3]=pb0, x[:,-2]=pb1); used only for diagnostic comparison.
    When pb0 = 1 - pb1 the two are strictly equal (this patch filters out inconsistent nets by default).
    """
    p = min(1.0, max(0.0, float(p1)))
    if mode == "model":
        q = 1.0 - p if p0 is None else min(1.0, max(0.0, float(p0)))
        return math.exp(-2.0 * p * q)
    return math.exp(-2.0 * p * (1.0 - p))


def st_band_candidates(pb_1, pb_0, output_gate, inputList, outputList,
                       st_lo, st_hi, st_formula="paper",
                       require_complementary=True, exclude_keys=None):
    """Collect internal nets in the St interval [st_lo, st_hi) and split them into two pools by rare value.

    "0-rare": the signal is almost always 1 (P>0.5), so taking 0 is the rare event;
    "1-rare": the signal is almost always 0 (P<0.5), so taking 1 is the rare event.
    The two pools are used equally, reproducing the dual-pb-side balance of the original implementation.

    Constant nets (P<=0 or P>=1, St=1, mostly tie-off driven) are counted separately and excluded;
    the half-open interval keeps adjacent bands non-overlapping; require_complementary=True excludes
    nets whose pb0 and 1-pb1 are inconsistent (a parser approximation artifact of sequential feedback gates).

    Returns:
        (rare0, rare1, n_excluded, detail)
        detail: net name -> dict(St, P1, rare), where rare=0 means 0-rare.
    """
    rare0, rare1 = [], []
    n_const, n_inconsistent = 0, 0
    detail = {}
    valid = set(output_gate.keys())
    valid.difference_update(inputList)
    valid.difference_update(outputList)
    valid.difference_update(("1", "0", "1x"))
    if exclude_keys:
        valid.difference_update(exclude_keys)
    for key in valid:
        p1 = pb_1.get(key)
        if p1 is None:
            continue
        p1 = float(p1)
        p0 = pb_0.get(key)
        p0 = None if p0 is None else float(p0)
        # Constant nets / tie-offs: St=1, taking that value is not a rare event
        if p1 <= 0.0 or p1 >= 1.0 or (p0 is not None and (p0 <= 0.0 or p0 >= 1.0)):
            n_const += 1
            continue
        if require_complementary and (p0 is None or abs(p0 - (1.0 - p1)) > 1e-9):
            n_inconsistent += 1
            continue
        st = stealth_from_p(p1, p0, st_formula)
        if st >= 1.0 - 1e-12:          # Constant nets in the floating-point sense
            n_const += 1
            continue
        if (st >= st_lo - 1e-12) and (st < st_hi):
            rare = 0 if p1 > 0.5 else 1
            (rare0 if rare == 0 else rare1).append(key)
            detail[key] = dict(St=st, P1=p1, rare=rare)
    return rare0, rare1, dict(const=n_const, inconsistent=n_inconsistent), detail


def sample_with_arrange_st(pb_1, pb_0, G, output_gate, indexHashGate, inputList, outputList,
                           st_lo=0.85, st_hi=1.0, sample_num=200,
                           forbidden_nodes=None, st_detail=None, rng=None,
                           st_formula="paper", require_complementary=True,
                           exclude_keys=None):
    """Sample insertion points by St band, then draw equally from the 0/1 rare pools, and finally apply path-independence filtering.

    The only difference from sample_with_arrange is how candidates are obtained: the original function collects by the pb
    numeric interval (min,max], while this one collects by the St interval [st_lo,st_hi). Subsequent mapping to graph nodes,
    forbidden_nodes filtering, and two rounds of nx.has_path deduplication are line-by-line identical to sample_with_arrange.
    """
    rnd = rng if rng is not None else random
    rare0, rare1, _nex, detail = st_band_candidates(
        pb_1, pb_0, output_gate, inputList, outputList,
        st_lo, st_hi, st_formula=st_formula,
        require_complementary=require_complementary, exclude_keys=exclude_keys)
    if st_detail is not None:
        st_detail.update(detail)
    all_keys = (rnd.sample(rare0, min(sample_num, len(rare0))) +
                rnd.sample(rare1, min(sample_num, len(rare1))))

    all_keys_dir = {}
    for p in range(len(all_keys)):
        all_keys_dir[output_gate[all_keys[p]]] = all_keys[p]
        all_keys[p] = indexHashGate.index(output_gate[all_keys[p]])
    all_keys.sort()

    if forbidden_nodes:
        kept = []
        for node in all_keys:
            bad = False
            for fn in forbidden_nodes:
                if nx.has_path(G, node, fn) or nx.has_path(G, fn, node):
                    bad = True
                    break
            if not bad:
                kept.append(node)
        all_keys = kept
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
        final_sampled_nodes[p] = all_keys_dir[indexHashGate[final_sampled_nodes[p]]]
    return final_sampled_nodes

# [ST-BAND END]

def _place_modules(template_ids, trojan_dir, instanceStr_dir, pb_1, pb_0, G, output_gate,
                   indexHashGate, inputList, outputList, wireList, band_trigger, band_normal, rng,
                   st_band=None, st_formula="paper", st_require_complementary=True):
    """Try to place a given set of Trojan templates into one netlist; return (statement list, metadata) if all succeed, else None.

    Single-module injection logic follows insert_trojan2; across modules, trigger/payload nets are guaranteed not to overlap
    and to be path-independent (already placed modules' trigger nodes are excluded from later candidates via forbidden_nodes).
    """
    local_table = dict(instanceStr_dir)
    used_trigger = set()
    used_payload = set()
    forbidden_nodes = set()
    trig_stmts, pay_stmts = [], []
    trigger_nodes_all, payload_wires_all, tids = [], [], []
    for tid in template_ids:
        trig_tpl = trojan_dir[tid]["trigger"]
        pay_tpl = trojan_dir[tid]["payload"]
        need = trig_tpl.count("%s")
        if st_band is not None:
            # St mode: both the main and auxiliary pools come from the same R_imp=[st_lo,st_hi), with no out-of-band candidates,
            # guaranteeing that every trigger input's St lies strictly inside the interval declared in the paper.
            st_detail = {}
            sample_node = sample_with_arrange_st(
                pb_1, pb_0, G, output_gate, indexHashGate, inputList, outputList,
                st_band[0], st_band[1], 200,
                forbidden_nodes=forbidden_nodes or None, st_detail=st_detail,
                st_formula=st_formula, require_complementary=st_require_complementary)
            sample_node_n = sample_with_arrange_st(
                pb_1, pb_0, G, output_gate, indexHashGate, inputList, outputList,
                st_band[0], st_band[1], 5,
                forbidden_nodes=forbidden_nodes or None, st_detail=st_detail,
                st_formula=st_formula, require_complementary=st_require_complementary,
                exclude_keys=set(sample_node))
        else:
            st_detail = None
            sample_node = sample_with_arrange(pb_1, pb_0, G, output_gate, indexHashGate,
                                             inputList, outputList, band_trigger[0], band_trigger[1],
                                             200, forbidden_nodes=forbidden_nodes or None)
            sample_node_n = sample_with_arrange(pb_1, pb_0, G, output_gate, indexHashGate,
                                               inputList, outputList, band_normal[0], band_normal[1],
                                               5, forbidden_nodes=forbidden_nodes or None)
        avail = [w for w in (sample_node + sample_node_n) if w not in used_trigger]
        if len(avail) < need:
            return None
        trojan_input = rng.sample(avail, need)
        rng.shuffle(trojan_input)
        for w in trojan_input:
            forbidden_nodes.add(indexHashGate.index(output_gate[w]))
        used_trigger.update(trojan_input)
        trigger = trig_tpl % tuple(trojan_input)

        pay_num = pay_tpl.count("%s") // 2
        # A payload net must be driven by "a gate in the instance table": a primary input or an assign pseudo-gate cannot be a payload source,
        # and its output_gate[w] may not exist in local_table either, so a direct rename would raise KeyError.
        payload_pool = [w for w in wireList if w not in used_trigger and w not in used_payload
                        and "temp" not in w and w in output_gate
                        and output_gate[w] in instanceStr_dir]
        if len(payload_pool) < pay_num:
            return None
        pay_wires = rng.sample(payload_pool, pay_num)
        for w in pay_wires:
            gate = output_gate[w]
            local_table[gate] = local_table[gate].replace(f'({w})', f'(temp{w})')
        used_payload.update(pay_wires)
        payload = pay_tpl % tuple(sorted(pay_wires * 2))

        trig_stmts.append(trigger)
        pay_stmts.append(payload)
        trigger_nodes_all.append(list(trojan_input))
        payload_wires_all.append(list(pay_wires))
        tids.append(tid)
    gateInstance_list = list(local_table.values()) + trig_stmts + pay_stmts
    meta = dict(template_id=tids, trigger_nodes=trigger_nodes_all, payload_wires=payload_wires_all)
    if st_band is not None:
        meta["trigger_st"] = [[st_detail.get(w, {}).get("St") for w in grp]
                              for grp in trigger_nodes_all]
        meta["st_band"] = list(st_band)
        meta["st_formula"] = st_formula
    return gateInstance_list, meta


def insert_trojan2_multi(inputList, outputList, wireList, pb_1, pb_0, nodeInstance, output_gate,
                         fileName, G, indexHashGate, switchFactor, template_path=None, out_dir=None,
                         band_trigger=(0.9, 1.0), band_normal=(0.8, 0.9),
                         modules=(1, 2), images=60, seed=2026, st_band=None,
                         st_formula="paper", st_require_complementary=True):
    """Inject 1~2 mutually independent Trojan modules into one netlist, following insert_trojan2's injection logic.

    Single-module injection (sampling interval, dual-pb-side balance, path-independence filtering, trigger/payload selection,
    Verilog writing) is completely identical to insert_trojan2; only "how many modules per file" is extended:
      - each file randomly gets 1 or 2 modules (modules interval rotation, balanced proportions);
      - cross-module trigger/payload nets do not overlap and are path-independent, preventing multiple Trojans from degenerating into one region;
      - if candidates are insufficient after narrowing the sampling interval, automatically fall back to a placeable module count;
        if even one module cannot be placed, skip the file, never writing a bad netlist.

    Returns:
        records: one record per successfully generated file (file / n_modules / template_id /
                 trigger_nodes / payload_wires).
    """
    if template_path is None:
        template_path = "/home/xzj/GNN_xzj/NET4RNT/Util/sample_trusthub_template.json"
    if out_dir is None:
        out_dir = "/home/xzj/TrojanScope/data/trusthub/"
    out_dir = _ensure_trailing_slash(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    with open(template_path, 'r') as json_file:
        trojan_dir = json.load(json_file)

    instanceStr_dir = _build_instance_table(nodeInstance)
    pb_1 = collections.OrderedDict(sorted(pb_1.items(), key=lambda item: item[1]))
    pb_0 = collections.OrderedDict(sorted(pb_0.items(), key=lambda item: item[1]))
    for d in (pb_1, pb_0):
        for k in ("1", "0", "1x"):
            d.pop(k, None)

    rng = random.Random(seed)
    saved_state = random.getstate()
    random.seed(seed)          # sample_with_arrange uses the global random module internally; fixing the seed ensures reproducibility

    templates = list(trojan_dir.keys())
    lo_m, hi_m = modules
    span = max(hi_m - lo_m + 1, 1)
    count = 0
    records = []
    try:
        for n_img in range(images):
            m_target = lo_m + (n_img % span)
            picks = rng.sample(templates, min(m_target, len(templates)))
            placed = False
            # Try downward from the target module count; if candidates are insufficient, automatically fall back to fewer modules
            for m in range(m_target, 0, -1):
                res = _place_modules(picks[:m], trojan_dir, instanceStr_dir, pb_1, pb_0, G,
                                     output_gate, indexHashGate, inputList, outputList, wireList,
                                     band_trigger, band_normal, rng, st_band=st_band,
                                     st_formula=st_formula,
                                     st_require_complementary=st_require_complementary)
                if res is None:
                    continue
                gateInstance_list, meta = res
                writeVerilog(inputList, outputList, wireList, file_path=out_dir,
                             fileName=fileName + str(count), gateInstanceInfo_all=gateInstance_list)
                meta.update(file=fileName + str(count) + ".v", n_modules=m,
                            st_band=list(st_band) if st_band is not None else None,
                            st_formula=st_formula if st_band is not None else None)
                records.append(meta)
                count += 1
                placed = True
                break
    finally:
        random.setstate(saved_state)
    print("Number of generated Trojan circuits:", count)
    return records


def insert_trojan2(inputList, outputList, wireList, pb_1, pb_0, nodeInstance, output_gate, fileName, G, indexHashGate,
                   switchFactor, template_path=None, out_dir=None,
                   band_trigger=(0.15, 0.25), band_normal=(0.25, 0.35), repeat=2,
                   st_band=None, st_formula="paper", st_require_complementary=True):
    """Inject a Trojan circuit into the target netlist.

    Sample rare nodes by signal probability as Trojan trigger inputs, read the Trojan structure from a template library,
    and generate the Verilog file after injection.

    Args:
        inputList: list of primary input signals.
        outputList: list of primary output signals.
        wireList: list of nets.
        pb_1: dict from signal to probability of outputting 1.
        pb_0: dict from signal to probability of outputting 0.
        nodeInstance: list of gate instance information.
        output_gate: mapping from signal to the gate producing it.
        fileName: output file name prefix.
        G: NetworkX directed graph.
        indexHashGate: list mapping indices to gate names.
        switchFactor: list of switching frequencies.
        template_path: path to the Trojan template library JSON; defaults to the original trusthub template.
        out_dir: output directory (a trailing slash is added automatically and the directory is created); defaults to the original trusthub directory.
        band_trigger: main sampling interval for trigger inputs (min, max], left-open and right-closed, applied to both pb_1/pb_0 sides.
        band_normal: auxiliary sampling interval for trigger inputs (few, wider, adjacent), preserving the original implementation's mixed strategy.
        repeat: number of copies generated per template (2 in the original implementation).
    """
    if template_path is None:
        template_path = "/home/xzj/GNN_xzj/NET4RNT/Util/sample_trusthub_template.json"
    if out_dir is None:
        out_dir = "/home/xzj/TrojanScope/data/trusthub/"
    out_dir = _ensure_trailing_slash(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    with open(template_path, 'r') as json_file:
        trojan_dir = json.load(json_file)
    instanceStr_dir = _build_instance_table(nodeInstance)

    pb_1 = collections.OrderedDict(sorted(pb_1.items(), key=lambda item: item[1]))
    pb_0 = collections.OrderedDict(sorted(pb_0.items(), key=lambda item: item[1]))
    for d in (pb_1, pb_0):
        for k in ("1", "0", "1x"):
            d.pop(k, None)

    trojan_sample = list(range(0, len(trojan_dir)))

    count = 0

    for p in range(len(trojan_sample)):
        trojan_index = str(trojan_sample[p])
        try:
            for k in range(repeat):
                gateInstanceInfo_dir = copy.deepcopy(instanceStr_dir)
                if st_band is not None:
                    sample_node = sample_with_arrange_st(
                        pb_1, pb_0, G, output_gate, indexHashGate, inputList, outputList,
                        st_band[0], st_band[1], 200, st_formula=st_formula,
                        require_complementary=st_require_complementary)
                    sample_node_normal = sample_with_arrange_st(
                        pb_1, pb_0, G, output_gate, indexHashGate, inputList, outputList,
                        st_band[0], st_band[1], 5, st_formula=st_formula,
                        require_complementary=st_require_complementary,
                        exclude_keys=set(sample_node))
                else:
                    sample_node = sample_with_arrange(pb_1, pb_0, G, output_gate, indexHashGate,
                                                     inputList, outputList,
                                                     band_trigger[0], band_trigger[1], 200)
                    sample_node_normal = sample_with_arrange(pb_1, pb_0, G, output_gate, indexHashGate,
                                                            inputList, outputList,
                                                            band_normal[0], band_normal[1], 5)
                trig_tpl = trojan_dir[trojan_index]["trigger"]
                pay_tpl = trojan_dir[trojan_index]["payload"]
                trigger, payload = _format_one_trojan(gateInstanceInfo_dir, trig_tpl, pay_tpl,
                                                     sample_node, sample_node_normal, wireList, output_gate)
                gateInstance_list = list(gateInstanceInfo_dir.values()) + [trigger] + [payload]
                writeVerilog(inputList, outputList, wireList, file_path=out_dir,
                             fileName=fileName + str(count), gateInstanceInfo_all=gateInstance_list)
                count += 1
        except Exception as e:
            print("An error occurred", e)
    print("Number of generated Trojan circuits:", count)
    return count


def creat_trojan(nodeInstance):
    """Extract trigger and payload templates from a netlist with an injected Trojan.

    Separate the Trojan circuit into trigger and payload parts by recognizing keywords such as 'troj'/'payload'/'trig'
    in instance names/net names.

    Args:
        nodeInstance: list of gate instance information.

    Returns:
        (trigger, payload): trigger template string and payload template string.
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
# Part VIII: Helper utilities
# ==============================================================================

def kOrderMatrix(edge, N, edge_embedding, indexEdge, node_embedding):
    """Build a k-order reachability matrix and add high-order positional-encoding edges to the graph.

    Compute k-order reachability via the k-th power of a sparse matrix; initialize features of newly added edges as
    the sum of the two endpoint node embeddings plus a zero vector.

    Args:
        edge: edge index list [row_array, col_array].
        N: number of nodes.
        edge_embedding: list of edge features (appended in place).
        indexEdge: list of edge index names (appended in place).
        node_embedding: list of node embeddings.

    Returns:
        edge_set: updated set of edges.
    """
    import torch
    from scipy.sparse import coo_matrix, csr_matrix, csc_matrix
    from torch_geometric.utils import from_scipy_sparse_matrix, add_self_loops
    print("Number of nodes:", N)
    print("Number of edges in the original graph:", len(edge[0]))
    edge_set = edge
    print(len(edge_set))
    print(edge_set)
    # Build the k-order reachability matrix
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
        node_num: total number of nodes.
        edge: edge index list [row_array, col_array].
        start_node: index of the start node.
        end_node: index of the end node.

    Returns:
        bool: whether the nodes are reachable.
    """
    G = nx.DiGraph()
    G.add_nodes_from(list(range(node_num)))
    edge_tuples = [(src, dst) for src, dst in zip(edge[0], edge[1])]
    G.add_edges_from(edge_tuples)
    is_reachable = nx.has_path(G, start_node, end_node)
    print(f"Node {start_node} to node {end_node} is reachable: {is_reachable}")
    try:
        shortest_path = nx.shortest_path(G, start_node, end_node)
        print(f"Node {start_node} to node {end_node}'s shortest path: {shortest_path}")
        return True
    except nx.NetworkXNoPath:
        print(f"Node {start_node} to node {end_node} has no path.")

    return False


def read_json_file(file_path):
    """Read a JSON file and return its contents."""
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            data = json.load(file)
            return data
    except FileNotFoundError:
        print(f"Error: file not found {file_path}")
        return None
    except json.JSONDecodeError:
        print(f"Error: file {file_path} is not valid JSON")
        return None
    except Exception as e:
        print(f"Unknown error: {e}")
        return None


def filter_json_by_trigger(input_file: str) -> list:
    """Read a single JSON file and filter trigger entries that do not contain 'dff'."""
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
        print(f"Error: file not found {input_file}")
        return []
    except json.JSONDecodeError:
        print(f"Error: file {input_file} is not valid JSON")
        return []
    except Exception as e:
        print(f"Unknown error: {e}")
        return []


def merge_and_save_filtered_data(file1: str, file2: str, output_file: str):
    """Merge the filtered results of two JSON files, renumber the keys, and save to a new file."""
    filtered1 = filter_json_by_trigger(file1)
    filtered2 = filter_json_by_trigger(file2)

    merged_list = filtered1 + filtered2
    merged_data = {str(i): item for i, item in enumerate(merged_list)}

    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(merged_data, f, indent=2)

        print(f"Merge complete; {len(merged_data)} qualifying entries written to {output_file}")
        return merged_data

    except Exception as e:
        print(f"Error writing file: {e}")
        return None


# ==============================================================================
# Part IX: Main program entry point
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
    # all_verilogLib = ['input', 'and', 'isolorx', 'or', 'bufx', 'ibuffx', 'clkbufx', 'nbuffx', 'nb', 'buf', 'invx',
    #                   'not', 'inv_x', 'hi', 'ib', 'i', 'inv', 'dffarx', 'tlatx', 'dffnx', 'dffx', 'lsdnenx', 'lsdnx',
    #                   'dffcs', 'dffles', 'dffs', 'dffp', 'dffnsrx', 'dffnrx', 'sdffnsrx', 'sdfftrx', 'sdffnx',
    #                   'sdffnrx', 'sdffx', 'sdffs', 'dff', 'dffscs', 'dffsrx', 'sdffsrx', 'sdffascs', 'sdffarx', 'larx',
    #                   'aldffpp', 'dlatchn', 'sdff', 'dffass', 'sdffss', 'haddx', 'faddx', 'addhx', 'isolandx', 'nor',
    #                   'nori', 'xnor', 'xor', 'nnd', 'nand', 'xnr', 'aoai', 'ao33', 'aoi33', 'ao222', 'aoi222', 'ao221',
    #                   'aoi221', 'ao211', 'aoi211', 'ao21', 'aoi21', 'ao22', 'oa33', 'oai33', 'oa222', 'oai222', 'oa221',
    #                   'oai221', 'oa211', 'oai211', 'oa21', 'oai21', 'oa22', 'aoai1112', 'aoi123', 'aoi2221', 'aoi4111',
    #                   'oaaoi1123', 'aoai122', 'oai1112', 'oai2222', 'oai322', 'oai321', 'oai32', 'oai13', 'aoi13',
    #                   'aoi23', 'oai24', 'aoi42', 'aoi22', 'oai22', 'cmpr', 'dffhqx', 'dfftrx', 'dfftrxl', 'dffsx',
    #                   'oai31x', 'oai2bb1x', 'aoi2bb2x', 'aoi2bb1x', 'aoi31x', 'aoi32x', 'oai2bb2x', 'addfx', 'mux',
    #                   'mx', 'dsmxc', 'mxi']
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
                    # print(f"  [Done] #nodes={result[1].shape[0]}, #edges={result[0].shape[1]}")
                except Exception as e:
                    print(f"  [FAILED] {e}")

    print(f"\nFound {count} Verilog files")
