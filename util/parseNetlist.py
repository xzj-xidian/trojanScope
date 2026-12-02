import collections
import json

import math
import os
import random
import re
import copy

import torch
import networkx as nx


# Define a function whose input argument is a folder path
def read_verilog_files(directory):
    # Iterate over all subfolders and files under the folder
    for root, dirs, files in os.walk(directory):
        # Iterate over each file
        for file in files:
            # Get the file extension
            ext = os.path.splitext(file)[1]
            # Check whether it is a Verilog program
            if ext in ['.v', '.sv']:
                # Concatenate the full file path
                path = os.path.join(root, file)
                print("------->", path)
                # # Open the file
                # with open(path, 'r') as f:
                #     # Read the file content
                #     content = f.read()
                #     # Print the file path and content
                #     print(f'File: {path}')
                #     print(f'Content: {content}')
                #     print('----------------------')


def readVerilogLines(f, newline):
    buf = ""
    while True:
        while newline in buf:
            # print(buf)
            pos = buf.index(newline)
            # print(pos)
            yield buf[:pos]  # Generate a description of one gate
            buf = buf[pos + len(newline):]
        # print("buf",buf)
        chunk = f.read(4096).replace("\\", "")
        if not chunk:
            # print(buf)
            yield buf
            break
        buf += chunk


def process_assigns(line_list, prim_output: list):
    verilog = []
    blacklist = []
    for line in line_list:
        # print(line)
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
    # print(d1)
    # print("#############################")
    # print(d2)
    # print(blacklist)
    for line in line_list:
        # Find the positions of the first and second spaces
        first_space_index = line.find(' ')
        second_space_index = line.find(' ', first_space_index + 1)

        # Keep the first and second spaces and delete the others
        if first_space_index != -1 and second_space_index != -1:
            line = line[:second_space_index + 1] + line[second_space_index + 1:].replace(' ', '')

        # if "state_out_reg" in line:
        #     print("<<<<<<<<<<<<",line)
        if "module" in line or "input" in line in line or 'assign' in line or "wire" in line:
            continue
        for key in d2.keys():
            # if "output" in line and f"{key}" in line:
            #     # print(line)
            #     line = line.replace(f"{key}", f"{d2[key]}")
            #     prim_output[prim_output.index(key)] = d2[key]  # Replace the original element with the new one
            # print(line)
            if f"({key})" in line:
                if "asquared[0]" in key:
                    print(key, "------before:", line)
                line = line.replace(f"({key})", f"({d2[key]})")  # Replace ports to eliminate the assign statement
                if "asquared[0]" in key:
                    print("------after:", line)

        verilog.append(line)
    return verilog


def lineFormation(verilog_lines):
    for num, line in enumerate(verilog_lines):
        line = re.sub(' +', ' ', line)  # Remove extra spaces from the statement
        # print("<<<<<<<<<<<<<",line)
        if 'DFF' in line and '.QN()' in line:
            # print(line)
            # Replace matching items in a string: pattern is the regex pattern string, repl is the replacement string (or a function), and string is the original string to be processed (search and replace)
            line = re.sub(',\s*.QN\(\)', '', line)
            # line = line.replace('SDFFX1 ', 'SDFFX12 ')
            # print("***********", line)
        if "module" in line or "input" in line or "output" in line:
            continue
        if '//' in line:
            # line = re.sub('\n*//[^\n]*\n', '', line)
            line = " "
        verilog_lines[num] = line.replace('\n', '').strip()
    return verilog_lines


def parseline(trojanBench):
    # print(trojanBench)
    # Read Verilog
    verilog_lines = []
    with open(trojanBench) as f:
        pattern = r'/\*.*?\*/'
        for line in readVerilogLines(f, ';'):
            if "//" in line:
                # print(line)
                line = re.sub('\n*//[^\n]*\n', '', line).replace("\n", "").strip()
                # print(">",line)
            # if "assign" in line:
            #     continue
            if "module" in line:
                continue
            line = re.sub(pattern, "", line).replace("\n", "").strip()
            verilog_lines.append(line)
    # print(verilog_lines)
    # Extract input, output, and wire signals
    primInput, primOutput, wire = [], [], []
    for line in verilog_lines:
        if "\\" in line:
            # print(line)
            line = line.replace("\\", "")
            # print("----",line)
        if 'input' in line or 'output' in line:
            is_numbering = False
            numbering = ""
            # print(line)
            line = line.strip()
            # print(line)
            temp = line.split(' ', 1)[1]
            # print(temp)
            if re.match('\[\d*:\d*]', temp):
                is_numbering = True
                numbering, temp = temp.split(' ', 1)
            # temp = temp.split(' ', 1)[1]
            # temp = temp.split(' ', 1)[1]
            temp = temp.replace(" ", "").split(',')
            # print(numbering,temp)
            for prim in temp:
                if is_numbering:
                    # numbering, name = prim.split(' ')
                    # print(numbering, name)
                    stop, start = re.findall('\d+', numbering)
                    # print(start,stop)
                    for i in range(int(start), int(stop) + 1):
                        if 'input' in line:
                            primInput.append(prim + '[' + str(i) + ']')
                            # print("input:",prim + '[' + str(i) + ']')
                        else:
                            primOutput.append(prim + '[' + str(i) + ']')
                            # print("output:", prim + '[' + str(i) + ']')
                else:
                    if 'input' in line:
                        primInput.append(prim.strip())
                    else:
                        primOutput.append(prim.strip())
        elif "wire" in line:
            # print(line)
            line = line.replace("wire", "").replace("\n", "").strip()
            line = re.sub(' +', ' ', line)  # Remove extra spaces from the statement
            line = list(line.split(","))
            # print(line)
            for value in line:
                if re.match('\[\d*:\d*]', value):
                    # print(value)
                    numbering, name = value.split(' ')
                    # print(numbering,"-", name)
                    stop, start = re.findall('\d+', numbering)
                    for i in range(int(start), int(stop) + 1):
                        wire.append(name + '[' + str(i) + ']')
                else:
                    wire.append(value.replace(" ", ""))
    # print(verilog_lines)
    return verilog_lines, primInput, primOutput, wire


def parseInstance(verilog_lines, prim_input, prim_output, wire, output_name):
    lib = {'input': 'input', 'and': 'and',
           'bufx': 'buf', 'ibuffx': 'buf', 'clkbufx': "buf", 'nbuffx': 'buf', 'nb': 'buf', 'buf': 'buf',
           'dffarx': 'dffass', 'tlatx': "tlatx", 'dffnx': 'dff', 'dffx': 'dff', 'lsdnenx': 'dff',
           'lsdnx': 'lsdnx', 'dffcs': 'dffcs', 'dffles': 'dffles', 'dffs': 'dff', 'dffp': 'dff',
           'haddx': 'haddx', 'faddx': 'faddx', 'addhx': 'haddx', 'addfx': 'faddx', 'dffsx': 'dffsx',
           # Half/full adders synthesized by DC carry an XL suffix (ADDHXL/ADDFXL); if unregistered this raises KeyError (timebomb family).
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

    gateInstanceInfo = []  # Record each circuit
    gateInstanceInfoDir = {}
    nodes = []
    gate_output = dict()
    output_gate = dict()
    idx = 0
    for num, line in enumerate(verilog_lines):
        # print(line)
        if "ADD" in line:
            # print(">>>", line)
            line = line.replace(".S(", ".ZN(").replace(".S (", ".ZN(").replace(".C1(", ".CO(").replace(".C1 (", ".CO(")
            line = line.replace(".Cl(", ".CO(")
            # print(">>>",line)
        line = re.sub(' +', ' ', line)  # Remove extra spaces from the statement
        line = line.replace("(", " (")
        if "wire" in line:
            continue
        if "\\" in line:
            line = line.replace("\\", "")
        x = re.match(r"\$?(([a-zA-Z0-9_]+))\s*\\?(\w+)[^\s]*\s*(\([\/a-zA-Z0-9\s_\'),.\(\\\\\[\]]+)", line)
        if x:
            # print("--------------------match-------------------------")
            # print(x)
            # print("<<<<<<<<<<<<<<<<<<",line)
            gateType, instancename = x.group(0).split(' ', 1)[0], x.group(0).split(' ')[1]
            primType = gateType.lower().replace("$", "").replace("_", "")
            # print(primType)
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
            # if instancename == "trojanPayload0":
            #     print(">>>>>>>>>>>>>>>>>>>",ports)
            for lin in ports:
                z = lin.replace(' ', '')
                zz = re.match('\.([a-zA-Z0-9_]+)\(([\\\/a-zA-Z-0-9_.\'\/\[\]]+)', z)
                if zz:
                    # print(z)
                    portName = zz.group(1)
                    portconnection = zz.group(2)
                    portNames.append(portName)
                    connectionNames.append(portconnection)
                    if portName in output_name:
                        output_gate[portconnection] = instancename
                        gate_output[instancename].append(portconnection)

                # else:
                # print(z)
                # elif portconnection not in wire:
                #     prim_input.append(portconnection)
            gateInstanceInfo.append([gateType, primType, instancename, portNames, connectionNames])
            gateInstanceInfoDir[instancename] = line
            nodes.append(instancename)
            idx += 1
    return gateInstanceInfo, nodes, gate_output, output_gate, gateInstanceInfoDir


def project_pb(ab, k=10):
    """
    Project a*b into the range [0,1] so that a projection close to 0 approaches 1 and one close to 0.25 approaches 0.

    Args:
    a, b: satisfy 0<a<1, 0<b<1, and a+b=1
    k: parameter controlling the degree of nonlinearity, default k=20

    Returns:
    p: the projected value, in [0,1]
    """
    # Ensure a*b is within the valid range
    # if ab <= 0:
    #     return 1.0
    # elif ab >= 0.25:
    #     return 0.0

    # Compute the exponential projection
    # numerator = math.exp(-k * ab) - math.exp(-k / 4)
    # denominator = 1 - math.exp(-k / 4)
    # p = numerator / denominator
    # sf = math.exp(-1*k*ab)

    return ab


def circuitParser2(filepath, generate=0, sample=0, threshold=0.5):
    print(f"============================={filepath}=============================")
    # new_lib = {
    #     'input': 'input', 'output': 'output',
    #     'and': 'combine', 'isolorx': 'combine', 'or': 'combine', 'bufx': 'combine',
    #     'ibuffx': 'combine', 'clkbufx': "combine", 'nbuffx': 'combine', 'nb': 'combine', 'buf': 'combine',
    #     'invx': 'combine',
    #     "not": "combine", 'inv_x': 'combine', 'hi': 'combine', 'ib': 'combine', 'i': 'combine', 'inv': 'combine',
    #
    #     'dffarx': 'sequence_dff', 'tlatx': "sequence_dff", 'dffnx': 'sequence_dff', 'dffx': 'sequence_dff',
    #     'lsdnenx': 'sequence_dff',
    #     'lsdnx': 'sequence_dff', 'dffcs': 'sequence_dff', 'dffles': 'sequence_dff', 'dffs': 'sequence_dff',
    #     'dffp': 'sequence_dff',
    #     "dffnsrx": "sequence_dff", "dffnrx": "sequence_dff",
    #
    #     "sdffnsrx": "sequence_sdff", 'sdfftrx': 'sequence_sdff', "sdffnx": "sequence_sdff", "sdffnrx": "sequence_sdff",
    #     'sdffx': 'sequence_sdff', 'sdffs': 'sequence_sdff', 'dff': 'sequence_dff', 'dffscs': 'sequence_dff',
    #     'dffsrx': 'sequence_dff',
    #     'sdffsrx': 'sequence_sdff', 'sdffascs': 'sequence_sdff', 'sdffarx': 'sequence_sdff', 'larx': 'sequence_dff',
    #     "aldffpp": 'sequence_dff',
    #     "dlatchn": 'sequence_dff', "sdff": "sequence_sdff", "dffass": "sequence_dff", "sdffss": "sequence_sdff",
    #
    #     'haddx': 'combine', 'faddx': 'combine', 'addhx': 'combine', 'isolandx': 'combine',
    #     'nor': 'combine', 'nori': 'combine', 'xnor': 'combine', 'xor': 'combine', 'nnd': 'combine', 'nand': 'combine',
    #     'xnr': 'combine', 'aoai': 'combine', "ao33": 'combine', "aoi33": 'combine', "ao222": 'combine',
    #     "aoi222": 'combine',
    #     "ao221": 'combine', "aoi221": 'combine', "ao211": 'combine', "aoi211": 'combine', "ao21": 'combine',
    #     "aoi21": 'combine',
    #     "ao22": 'combine', "oa33": 'combine', "oai33": 'combine', "oa222": 'combine', "oai222": 'combine',
    #     "oa221": 'combine',
    #     "oai221": 'combine', "oa211": 'combine', "oai211": 'combine', "oa21": 'combine', "oai21": 'combine',
    #     "oa22": 'combine',
    #     "aoai1112": 'combine', "aoi123": 'combine', "aoi2221": 'combine', "aoi4111": 'combine', "oaaoi1123": 'combine',
    #     "aoai122": 'combine', "oai1112": 'combine', "oai2222": 'combine', "oai322": 'combine', "oai321": 'combine',
    #     "oai32": 'combine',
    #     "oai13": 'combine', "aoi13": 'combine', "aoi23": 'combine', "oai24": 'combine', "aoi42": 'combine',
    #     "aoi22": 'combine', "oai22": 'combine', "cmpr": "combine",
    #
    #     'dffhqx': 'sequence_dff', 'dfftrx': 'sequence_dff', 'dfftrxl': 'sequence_dff', 'dffsx': 'sequence_dff',
    #
    #     "oai31x": 'combine', "oai2bb1x": 'combine', "aoi2bb2x": 'combine', "aoi2bb1x": 'combine',
    #     "aoi31x": 'combine', "aoi32x": 'combine', 'oai2bb2x': 'combine',
    #     'addfx': 'combine',
    #
    #     'mux': 'combine', 'mx': 'combine', 'dsmxc': 'combine', 'mxi': 'combine',
    # }
    new_lib = {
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
    verilogLib = ["input", "simple_combine", "complex_combine", "sequence_sdff", "sequence_dff"]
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

    output_name = ["Q", "QN", "Y", "SO", "ZN", "Z", "IQ", "CO", "Cout"]
    pb1_edge = {"0": 0.0, "1": 1.0, "1x": 0.5}
    pb0_edge = {"0": 1.0, "1": 0.0, "1x": 0.5}

    verilog_lines, primInput, primOutput, wire = parseline(filepath)

    # print("wire", wire)
    # Process assign statements
    verilog_lines = lineFormation(verilog_lines)
    verilog_lines = process_assigns(verilog_lines, primOutput)

    gateInstanceInfo, nodes, gate_output, output_gate, gateInstanceInfoDir = parseInstance(verilog_lines, primInput,
                                                                                           primOutput, wire,
                                                                                           output_name)
    # print("Instance-name to instance-statement mapping:\n", gateInstanceInfoDir)
    # print(gateInstanceInfo)
    # insert_trojan(primInput, primOutput, gateInstanceInfo)
    # gateInstanceInfo: list [original gate type, unified gate type, gate module instance name, module port list, module input list]; module ports correspond one-to-one with module inputs
    # node: list of all gate module instance names
    # gate_output: dict; key = each gate module instance name, value = the set of output signals of that gate module instance; this dict represents all output signals of each gate module instance
    # output_gate: dict, the reverse of the above; key = signal name, value = the gate module instance producing that signal; this dict indicates which gate module instance emits each signal, including dual-output gates
    # print(output_gate)
    level_dict = dict()  # Compute and store the level of each gate circuit
    nodeInstanceInfo = dict()  # After converting the circuit into a directed graph, record the key information of each gate node: [gate node type, input node set, output node set]

    effect_input = set()  # Record the input signals actually used in the circuit
    effect_output = set()

    # After converting the circuit graph into a directed graph, two kinds of connections are considered: first, connections between primary input nodes and gate nodes; second, connections between gate nodes; # connections between gate nodes and output nodes are no longer considered
    for info in gateInstanceInfo:
        # print(info)
        gate_type, instance_name, ports, connections = info[1], info[2], info[3], info[4]
        input_node, output_node = [], []
        nodeInstanceInfo[instance_name] = [gate_type, input_node, output_node]  # [gate node type, input node set, output node set]
        for i in range(len(ports)):  # Iterate over all ports, distinguishing input ports from output ports

            if "clk" == ports[i].lower() or "ck" == ports[i].lower() or "ckn" == ports[i].lower():
                continue
            # Handle some special inputs
            if "1'b0" in connections[i] or "1'h0" in connections[i]:
                input_node.append("0")
                continue
            elif "1'b1" in connections[i] or "1'h1" in connections[i]:
                input_node.append("1")
                continue
            elif "1'hx" in connections[i] or "1'bx" in connections[i]:
                input_node.append("1x")
                continue

            if ports[i] in output_name:  # Output signals corresponding to output ports
                if connections[i] in primOutput:
                    # nodeInstanceInfo[connections[i]] = ["output", [], []]
                    pb1_edge[connections[i]] = 0.5
                    pb0_edge[connections[i]] = 0.5
                    effect_output.add(connections[i])
                    # level_dict[connections[i]] = 0
                output_node.append(connections[i])
            else:
                if connections[i] in primInput or connections[i] not in output_gate:  # If the current input is not the output of any instance, treat it as a primary input
                    level_dict[connections[i]] = 1
                    effect_input.add(connections[i])
                    nodeInstanceInfo[connections[i]] = ["input", [], []]
                    pb1_edge[connections[i]] = 0.5
                    pb0_edge[connections[i]] = 0.5
                input_node.append(connections[i])
        # line = str(info)
        # if "troj" in line.lower() or "payload" in line.lower() or "trig" in line.lower() or "trj" in line.lower() or "tj" in line.lower() or "trigger" in line.lower() or "tmp_" in line.lower():

        # print(nodeInstanceInfo[instance_name])
    # Add input signals to the mapping
    effect_input = list(effect_input)
    effect_output = list(effect_output)
    for input_wire in effect_input:
        gate_output[input_wire] = [input_wire]
        output_gate[input_wire] = input_wire
    # for output_wire in effect_output:
    #     gate_output[output_wire] = [output_wire]
    #     output_gate[output_wire] = output_wire
    # output_gate["1"] = "1"
    # output_gate["0"] = "0"
    # output_gate["1x"] = "1x"
    # level_dict["1"] = level_dict["0"] = level_dict["1x"] = 0

    # print("======effect_input======", len(effect_input), effect_input)
    # print("======effect_output======", effect_output)
    # print("======prim_output======", primOutput)
    # print(len(nodeInstanceInfo), nodeInstanceInfo)
    # print("gate_output:", gate_output)
    # print("output_gate:", output_gate)

    edge_instance = {}
    edge_in = {}
    random_node = []
    random_edge = [[], []]
    for ins_name, ins_info in nodeInstanceInfo.items():
        # print(">>>>>>>>>>>>>>>>>>",ins_name,ins_info)
        random_node.append(ins_name)
        # for inp in ins_info[2]:
        #     if inp in primOutput:
        #         edge_instance[output_gate[inp]] = []
        for inp in ins_info[1]:  # ins_info[1] is the input of the current gate instance
            if inp == "1" or inp == "0" or inp == "1x":
                continue
            if inp not in output_gate:
                continue
            if output_gate[inp] in edge_instance:
                edge_instance[output_gate[inp]].append(ins_name)
                # random.shuffle(edge_instance[output_gate[inp]])  # Shuffle the reading order
            else:
                edge_instance[output_gate[inp]] = [ins_name]

            random_edge[0].append(output_gate[inp])
            random_edge[1].append(ins_name)

            if ins_name in edge_in:
                edge_in[ins_name].append(output_gate[inp])
            else:
                edge_in[ins_name] = [output_gate[inp]]
        # print(edge_instance)

    calculateLevel(gate_level=level_dict, edge=edge_instance, prim_input=effect_input, g_node=random_node,
                   edges=random_edge)
    # level_dict["0"] = 0
    # level_dict["1"] = 0
    # level_dict["1x"] = 0
    # print("level_dict", len(level_dict), level_dict)
    level_list = sorted(level_dict.items(), key=lambda x: (x[1], x[0]))
    # print(level_list)
    # calculateLevel assigns levels only via BFS downstream from the primary inputs: for combinational cycles it simply continues when has_path hits
    # Gates whose inputs are all constants/floating get no level and leak out of level_list, causing a later
    # random_node.index() to raise ValueError. These gates are appended to the end of the sequence as a fallback,
    # ensuring that random_node covers every instance in nodeInstanceInfo.
    _missing_level_nodes = [n for n in nodeInstanceInfo if n not in level_dict]
    if _missing_level_nodes:
        _tail_level = (level_list[-1][1] + 1) if level_list else 0
        for _n in _missing_level_nodes:
            level_dict[_n] = _tail_level
            level_list.append((_n, _tail_level))
    # Topological sorting is used here to recompute node levels, but removing cycles is very time-consuming
    random_node = [value[0] for value in level_list]
    # print(random_node)
    # Edge endpoint remapping: list.index is O(n), degrading to O(E·V) on the 167k-node AES
    # O(E·V) (hundreds of millions of string comparisons) and the main parsing bottleneck. A dict lookup is O(1) and semantically equivalent
    # (random_node comes from dict keys, so there are no duplicate names).
    _index_of = {_nm: _i for _i, _nm in enumerate(random_node)}
    for idx in range(len(random_edge[0])):
        random_edge[0][idx] = _index_of[random_edge[0][idx]]
        random_edge[1][idx] = _index_of[random_edge[1][idx]]
    # Topological sorting is used here to recompute node levels, but removing cycles is very time-consuming
    # # Perform topological sorting and record topological levels
    sorted_nodes, level_dict = topological_sorting_with_levels(random_node, random_edge)
    # print("Topological sorting result:", sorted_nodes)
    # print("Topological level of each node:", level_dict)

    level_list = sorted(level_dict.items(), key=lambda x: (x[1], x[0]))
    # print()
    # print(str(level_list))
    # Random-indexing switch (for the index-leakage ablation of review comments R1-2 / R2-2 / R3-C):
    # Only shuffle the order of (node, level) pairs so that "index i" no longer equals "topological depth";
    # the level values themselves are preserved (for the level feature), and the edge set and topology are completely unchanged.
    # The seed is derived from the file path, so the same netlist always gets the same permutation (reproducible).
    # The default preserves the original behavior and does not affect already-built datasets.
    if os.environ.get("TS_NODE_ORDER", "level").strip().lower() == "random":
        _seed = os.environ.get("TS_SHUFFLE_SEED", "")
        _rng = random.Random(_seed if _seed else str(filepath))
        _rng.shuffle(level_list)
    max_level = max(v for _, v in level_list) if level_list else 0
    # print("level_list", max_level, level_list)
    # Renumber each gate node according to its level order
    gateMapIndex = dict()  # Store the mapping between each gate instance and its index
    indexHashGate = []  # List storing the gate instance corresponding to each index
    for index, value in enumerate(level_list):
        # print(index,value)
        gate = level_list[index][0]
        gateMapIndex[gate] = index
        indexHashGate.append(gate)

    # ===== Text-template content policy (identifier-leakage ablation for R1-2 / R2-2 / R3-c; 2026-11-13) =====
    # Only change identifier strings appearing in sentences; do not change graph structure, node/edge features, or labels:
    #   topo   -- original behavior: "G<i>" uses the topological renumbering index (= all already-built datasets)
    #   perm   -- independently permute indices per netlist (bijective within a netlist, coreference consistent; seed derived from file
    #             path, reproducible). Preserves sentence length/vocabulary/coreference, only breaking "index <-> position".
    #   noid   -- all identifiers degenerate to the placeholder "G", keeping only gate type and fan-in/fan-out counts in the sentence.
    #   idonly -- identifiers keep their topological order, and gate type and degree quantifiers are removed from the sentence (upper bound on positional conditioning).
    # Note: node numbering/line order are unaffected (TS_NODE_ORDER is still level); only the sentence text changes.
    _text_mode = os.environ.get("TS_TEXT_MODE", "topo").strip().lower()
    if _text_mode not in ("topo", "perm", "noid", "idonly"):
        raise ValueError("TS_TEXT_MODE=%r is not in (topo, perm, noid, idonly)"
                         % _text_mode)
    if _text_mode == "perm":
        _perm_ids = list(range(len(indexHashGate)))
        random.Random(str(filepath) + "|perm").shuffle(_perm_ids)
        _text_lab = {g: "G" + str(_perm_ids[gateMapIndex[g]])
                     for g in indexHashGate}
    elif _text_mode == "noid":
        _text_lab = {g: "G" for g in indexHashGate}
    else:                                   # topo / idonly: topological-order identifiers
        _text_lab = {g: "G" + str(gateMapIndex[g]) for g in indexHashGate}

    # print("gateMapIndex:", gateMapIndex)
    # print("indexHashGate:", indexHashGate)
    # Compute the probability of each edge
    print("Node instances", len(nodeInstanceInfo))
    for key, value in nodeInstanceInfo.items():
        # print("========", key, value)
        out_drive = []
        if key in edge_instance.keys():
            out_drive = edge_instance[key]
            # print(out_drive)
            for i in range(len(out_drive)):
                out_drive[i] = _text_lab[out_drive[i]]

        if len(value[1]) == 0:
            # gateInstanceInfoDir[key] = (f'Gate_Type:{"primInput"},'
            #                             f'Instance_ID:{"Node" + str(gateMapIndex[key])},'
            #                             f'Input_Drive:{"{"}{"}"},'
            #                             f'Output_Drive:{"{"}{",".join(out_drive)}{"}"}.')

            if _text_mode == "idonly":
                gateInstanceInfoDir[key] = (f'Primary input {_text_lab[key]} drives '
                                            f'{"{"}{",".join(out_drive)}{"}"}.')
            else:
                gateInstanceInfoDir[key] = (f'The primaryInput signal {_text_lab[key]} can drive gates '
                                            f'{"{"}{",".join(out_drive)}{"}"}.')
            # Driven by gates {G3, G4}, the AND2 gate G2 can drive gates {G5, G6}.
            # print(gateInstanceInfoDir[key])
            continue
        input_node = []
        output_node = []
        for i in range(len(value[1])):
            if value[1][i] == "0":
                input_node.append("1b0")
            elif value[1][i] == "1":
                input_node.append("1b1")
            else:
                input_node.append(_text_lab[output_gate[value[1][i]]])
                # print(output_gate[value[1][i]],gateMapIndex[output_gate[value[1][i]]],indexHashGate[gateMapIndex[output_gate[value[1][i]]]])
        for i in range(len(value[2])):
            output_node.append(_text_lab[output_gate[value[2][i]]])

        # Format each instantiation statement as -> "type:{};input:{};output:{}"
        # gateInstanceInfoDir[key] = (f'type:{value[0]};'
        #                             f'name:{output_node[0]};'
        #                             f'in_drive:{"{"}{", ".join(input_node)}{"}"};'
        #                             f'out_drive:{"{"}{",".join(out_drive)}{"}"}')
        if _text_mode == "idonly":
            gateInstanceInfoDir[key] = (
                f'{output_node[0]} driven by {"{"}{", ".join(input_node)}{"}"}, '
                f'drives {"{"}{",".join(out_drive)}{"}"}.')
        else:
            gateInstanceInfoDir[
                key] = f'Driven by logic gates {"{"}{", ".join(input_node)}{"}"}, the {value[0]} logic gate {output_node[0]} can drive gates {"{"}{",".join(out_drive)}{"}"}.'
        # Driven by gates {G3, G4}, the AND2 gate G2 can drive gates {G5, G6}.
        # print(edge_instance[output_gate[value[2][0]]])
        # print(gateInstanceInfoDir[key])
    CO_0, CO_1, CC = dict(), dict(), dict()
    for key, value in nodeInstanceInfo.items():
        CO_0[key] = 0
        CO_1[key] = 0
        CC[key] = 0
    _ts_prob_fill(nodeInstanceInfo, pb1_edge, pb0_edge, output_gate, filepath)

    # Define elements related to node features
    label = [0 for _ in range(len(indexHashGate))]
    text_label = [0 for _ in range(len(indexHashGate))]  # Record the label of the instantiation statement corresponding to each logic-gate node
    node_type = [[0.0 for _ in range(len(verilogLib))] for _ in range(len(indexHashGate))]
    rare_input = [0.0 for _ in range(len(indexHashGate))]
    rare_output = [0.0 for _ in range(len(indexHashGate))]
    # rare_net = [[0,0,0,0]]
    # print(level_list)
    pre_Max = [0.0 for _ in range(len(indexHashGate))]
    pre_Min = [level_list[i][1] for i in range(len(indexHashGate))]
    Fel_Max = [0.0 for _ in range(len(indexHashGate))]
    Fel_Min = [max_level for _ in range(len(indexHashGate))]

    pre_MaxSF = [0.0 for _ in range(len(indexHashGate))]
    pre_MinSF = [1.0 for _ in range(len(indexHashGate))]
    Fel_MaxSF = [0.0 for _ in range(len(indexHashGate))]
    Fel_MinSF = [1.0 for _ in range(len(indexHashGate))]

    # Define elements related to edge features
    edge_list = []  # Record all connections in the circuit graph
    edgeMapIndex = dict()  # Record each edge and its corresponding index
    indexHashEdge = []  # Record the edge instance corresponding to each edge index; here an edge instance is represented by the output signal name of a gate instance, which is relevant to the later computation of edge triggering probability

    for ins_name, ins_info in nodeInstanceInfo.items():
        # print(ins_name, ins_info)
        line = ins_name + str(ins_info)
        ins_index = int(gateMapIndex[ins_name])
        # print("=============", ins_name, ins_info, ins_index, indexHashGate[ins_index])
        new_type = ins_info[0]  # Convert the specific gate type into the new gate type
        new_type = new_lib[new_type]
        node_type[ins_index][verilogLib.index(new_type)] = 1
        if "troj" in line.lower() or "trig" in line.lower() or "trj" in line.lower() or "tj" in line.lower() or "trigger" in line.lower() or "tmp" in line.lower():
            # print("*******************************************")
            # print("Trojan-related instance:", line,pb0_edge[gate_output[ins_name][0]],pb1_edge[
            #     gate_output[ins_name][0]])
            # trojan_output = gate_output[ins_name][0]
            # print(
            #     f'Trojan node: {indexHashGate[ins_index]}, P(output=0): {pb0_edge[trojan_output]}, P(output=1): {pb1_edge[trojan_output]}')
            if "temp" not in line.lower():
                text_label[ins_index] = 1
            label[ins_index] = 1
        for inp in ins_info[1]:  # ins_info[1] is the input of the current gate instance or "tmp_" in line.lower()
            if inp == "1" or inp == "0" or inp == "1x":
                continue
            if inp not in output_gate:
                print(f'{inp} not in output_gate')
                continue
            # print(ins_name, output_gate[inp],inp)
            inp_index = int(gateMapIndex[output_gate[inp]])
            edge_list.append((inp_index, ins_index, inp))
            # if "troj" in line.lower() or "payload" in line.lower() or "trig" in line.lower() or "trj" in line.lower() or "tj" in line.lower() or "trigger" in line.lower():
            #     label[inp_index] = 1
            #     print("Trojan input:", inp, pb1_edge[inp])

            pre_Max[ins_index] = max(pre_Max[ins_index], level_list[inp_index][1])
            pre_Min[ins_index] = min(pre_Min[ins_index], level_list[inp_index][1])
            Fel_Max[inp_index] = max(Fel_Max[inp_index], level_list[ins_index][1])
            Fel_Min[inp_index] = min(Fel_Min[inp_index], level_list[ins_index][1])

            # Scaling of the switching factor is performed during network training
            liveness_inp = pb0_edge[inp] * pb1_edge[inp]
            liveness_exp_inp = project_pb(liveness_inp)  # 1 / math.exp(liveness_inp)
            liveness_ins = pb0_edge[gate_output[ins_name][0]] * pb1_edge[
                gate_output[ins_name][0]]
            liveness_exp_ins = project_pb(liveness_ins)  # 1 / math.exp(liveness_ins)

            pre_MaxSF[ins_index] = max(pre_MaxSF[ins_index], liveness_exp_inp)
            pre_MinSF[ins_index] = min(pre_MinSF[ins_index], liveness_exp_inp)
            Fel_MaxSF[inp_index] = max(Fel_MaxSF[inp_index], liveness_exp_ins)
            Fel_MinSF[inp_index] = min(Fel_MinSF[inp_index], liveness_exp_ins)

            # if liveness_exp_inp >= threshold:
            #     rare_input[ins_index] += 1

        # if liveness_exp1 >= threshold and  liveness_exp1 >=  threshold:  # the current input net is rare and driven by another rare net
        #     rare_input[ins_index] += 0.2
        # elif liveness_exp1 < threshold and  liveness_exp1 >=  threshold: # the current input net is rare and driven by a normal net
        #     rare_input[ins_index] += 0.1
        # elif liveness_exp1 < threshold and  liveness_exp1 <=  threshold: # the current input net is normal and driven by a normal net
        #     rare_input[ins_index] -= 0.1
        # elif liveness_exp1 < threshold and  liveness_exp1 <=  threshold: # the current input net is normal and driven by another rare net

        # print("rare_input:", indexHashGate[ins_index], indexHashGate[inp_index])
        # if label[ins_index] != 1 and inp not in effect_output:
        # print("##########################################################")
        # label[inp_index] = 2  # Mark rare nodes other than those in Trojan circuits as class 2
        # print(
        #     f'Non-Trojan rare node: {inp}, gate instance: {output_gate[inp]}, P(output=0): {pb0_edge[inp]}, P(output=1): {pb1_edge[inp]}')
        # temp_info = nodeInstanceInfo[output_gate[inp]]
        # print(temp_info)
        # for node in temp_info[1]:
        #     print(f'{node}, P(output=0): {pb0_edge[node]}, P(output=1): {pb1_edge[node]}')
        # print(pb0_edge)
        # elif pb0_edge[]
        # for inp in ins_info[2]:
        #     if inp in effect_output:
        #         in_degree[gateMapIndex[inp]] += 1
    # print("rare_input:", rare_input)
    edge_list.sort(key=lambda x: (x[0], x[1]))
    # print(edge_list)
    edge_index = [[], []]
    pbMapEdge = dict()
    print("Number of edges:", len(edge_list))
    edge_label = [0 for _ in range(len(edge_list))]
    edge_type = [[0.0, 0.0, 0.0, 0.0] for _ in
                 range(len(edge_list))]  # 00:rare->rare,01:normal->rare,10:normal->normal,11:rare->normal

    # print(gate_output)
    for index, edge in enumerate(edge_list):
        edge_index[0].append(edge[0])
        edge_index[1].append(edge[1])
        start, end = indexHashGate[edge[0]], indexHashGate[edge[1]]
        liveness_end = pb0_edge[gate_output[end][0]] * pb1_edge[gate_output[end][0]]
        liveness_exp_end = project_pb(liveness_end)  # 1 / math.exp(liveness_end)
        liveness_start = pb0_edge[gate_output[start][0]] * pb1_edge[gate_output[start][0]]
        liveness_exp_start = project_pb(liveness_start)  # 1 / math.exp(liveness_start)

        edge_name = f'{edge[0]}_{edge[1]}'
        indexHashEdge.append(edge_name)
        if label[edge[0]] == 1 and label[edge[1]] == 1:
            edge_label[len(indexHashEdge) - 1] = 1

        # Provide a metric that does not require setting a threshold

        rare_output[edge[0]] += liveness_exp_start + liveness_exp_end - 1
        rare_input[edge[1]] += liveness_exp_start + liveness_exp_end - 1

        if liveness_exp_start >= threshold and liveness_exp_end >= threshold:
            edge_type[len(indexHashEdge) - 1] = [1.0, 0.0, 0.0, 0.0]
            # If the current node is rare and one of its connected nodes is also rare, add 1 point
            # rare_output[edge[0]] += 1
            # rare_input[edge[1]] += 1
        elif liveness_exp_start < threshold <= liveness_exp_end:
            edge_type[len(indexHashEdge) - 1] = [0.0, 1.0, 0.0, 0.0]
            # rare_output[edge[0]] += 0.5
            # rare_input[edge[1]] -= 0.5
        elif liveness_exp_start < threshold and liveness_exp_end < threshold:
            edge_type[len(indexHashEdge) - 1] = [0.0, 0.0, 1.0, 0.0]
            # rare_output[edge[0]] -= 1
            # rare_input[edge[1]] -= 1
        elif liveness_exp_start >= threshold > liveness_exp_end:
            edge_type[len(indexHashEdge) - 1] = [0.0, 0.0, 0.0, 1.0]
            # rare_output[edge[0]] -= 0.5
            # rare_input[edge[1]] += 0.5
        edgeMapIndex[edge_name] = index
        pbMapEdge[edge_name] = edge[2]
        # print(f'P(edge {edge_name} = 0): {pb0_edge[pbMapEdge[edge_name]]}')
    print(len(indexHashEdge))

    # Build node features and edge features
    node_feature = []
    edge_feature = []
    in_degree, out_degree, local_clustering_coefficient, degree_centrality, pagerank = calculateGraphFeature(
        indexHashGate, edge_index)
    gateStrList = []  # Record the instantiation-statement string corresponding to each logic-gate node
    # print("in_degree",in_degree)
    # print("out_degree", out_degree)
    for i in range(len(indexHashGate)):
        if indexHashGate[i] in gateInstanceInfoDir:
            gateStrList.append(gateInstanceInfoDir[indexHashGate[i]])
        else:
            gateStrList.append(indexHashGate[i])
        # if label[i] == 1:
        #     print(gateStrList[-1])
        # text_feature = text2Embedding([gateStrList[i]])

        output = gate_output[indexHashGate[i]]
        liveness = pb0_edge[output[0]] * pb1_edge[output[0]]
        # liveness_exp = 1 / math.exp(liveness)
        liveness_exp = project_pb(liveness)
        rare_out = float(rare_output[i] / out_degree[i]) if out_degree[i] > 0 else 0.0
        rare_in = float(rare_input[i] / in_degree[i]) if in_degree[i] > 0 else 0.0
        # print(out_degree[i], rare_out)
        feature = []
        feature += node_type[i]
        feature += [float(in_degree[i]), float(out_degree[i])]  # Structural features
        # feature += [float(pre_Max[i] / max_level), float(pre_Min[i] / max_level),
        #             float(Fel_Max[i] / max_level), float(Fel_Min[i] / max_level)]
        feature += [local_clustering_coefficient[i], degree_centrality[i], pagerank[i]]
        # feature += [rare_in, rare_out]
        feature += [pb0_edge[output[0]], pb1_edge[output[0]], liveness_exp]
        # feature += [pre_MaxSF[i], pre_MinSF[i], liveness_exp, Fel_MaxSF[i], Fel_MinSF[i]]

        node_feature.append(feature)
        if label[i] == 1:
            print(len(node_feature[i]), indexHashGate[i], "Node features:", node_feature[i])
    # print(gateStrList)

    for i in range(len(indexHashEdge)):
        # print("*********************************************")
        start, end = map(int, indexHashEdge[i].split('_'))
        # print(nodeInstanceInfo[indexHashGate[i]])
        # print("Source type:", node_type[start])
        # print("Probability of triggering 0", pb0_edge[pbMapEdge[indexHashEdge[i]]])
        # print("Probability of triggering 1", pb1_edge[pbMapEdge[indexHashEdge[i]]])
        # print("Activity:", pb0_edge[pbMapEdge[indexHashEdge[i]]] * pb1_edge[pbMapEdge[indexHashEdge[i]]])
        # print("Source level:", level_list[start])
        # print("Target level:", level_list[end])
        # print("Target type:", node_type[end])
        liveness = pb0_edge[pbMapEdge[indexHashEdge[i]]] * pb1_edge[pbMapEdge[indexHashEdge[i]]]
        liveness_exp = project_pb(liveness)  # 1 / math.exp(liveness)  # project_pb(liveness)

        # # print(feature)
        # feature = node_type[start] + [float(level_list[start][1] / max_level), float(level_list[start][1] / max_level)]
        # # feature += [liveness, math.exp(liveness)]
        # feature += [pb0_edge[pbMapEdge[indexHashEdge[i]]], pb1_edge[pbMapEdge[indexHashEdge[i]]], liveness]
        #
        # feature += [liveness, pb1_edge[pbMapEdge[indexHashEdge[i]]], pb0_edge[pbMapEdge[indexHashEdge[i]]]]
        # # feature += [math.exp(liveness), liveness]
        #
        # feature += [float(level_list[end][1] / max_level), float(level_list[end][1] / max_level)] + node_type[end]
        # feature = ([level_list[start][1]/max_level, level_list[end][1]/max_level, liveness, liveness_exp] + node_feature[start] + node_feature[
        #     end])
        # feature = edge_type[i]
        # feature += node_type[start]
        # feature += node_type[end]
        feature = [level_list[start][1] / max_level, level_list[end][1] / max_level,
                   pb0_edge[pbMapEdge[indexHashEdge[i]]], pb1_edge[pbMapEdge[indexHashEdge[i]]], liveness_exp]
        # feature += [a - b for a, b in zip(node_feature[end], node_feature[start])]
        edge_feature.append(feature)
        # print(feature)
        # print(i, indexHashEdge[i], pbMapEdge[indexHashEdge[i]])

        # print("Edge features:", start, end, edge_feature[-1])
        if edge_label[i] == 1:
            print(len(feature), "Edge features:", start, end, edge_feature[-1])
    # print("output_gate:", len(output_gate))
    switch_Frequency_list = []
    for gate in indexHashGate:
        out = gate_output[gate][0]
        freq = project_pb(pb0_edge[out] * pb1_edge[out])  # 1 / math.exp(pb0_edge[out] * pb1_edge[out])
        switch_Frequency_list.append(freq)
        # print(gate,pb0_edge[out],pb1_edge[out],freq)
    # print("Activity:", len(switch_Frequency_list))

    level = [value[1] for value in level_list]
    # print(switch_Frequency_dir)
    # print(switch_Frequency_list)
    if generate > 0:
        file_name = filepath.split("/")[-1][:-2]
        # Create a simple directed graph
        G = nx.DiGraph()
        # Add nodes
        G.add_nodes_from(list(range(len(indexHashGate))))
        # Convert to a list of (source, target) tuples required by NetworkX
        edge_tuples = [(src, dst) for src, dst in zip(edge_index[0], edge_index[1])]
        # for e in edge_tuples:
        #     print(e, node[e[0]], '->', node[e[1]])
        # Add edges
        G.add_edges_from(edge_tuples)

        import time
        insert_trojan2(primInput, primOutput, wire, pb1_edge, pb0_edge, gateInstanceInfo, output_gate,
                       fileName=file_name + "_TjIn", G=G, indexHashGate=indexHashGate,
                       switchFactor=switch_Frequency_list)

    # print(effect_output)
    # print(gate_output)
    if sample > 0:
        # print(gateMapIndex)
        # print("Mapping between node indices and gate instances:", indexHashGate)
        # print("Instance-name to instance-statement mapping:\n", gateInstanceInfoDir)

        template_json = []
        record = []
        for t in range(300):
            RNT = []
            template = []
            # Randomly select a logic gate as the gate producing the final output activation signal

            g = random.randint(len(node_feature) // 2, len(node_feature) - 1)
            number = 0
            while g in record or indexHashGate[g] in effect_output or 0.95 > pb0_edge[
                gate_output[indexHashGate[g]][0]] > 0.05 or "CLKBUF" in gateInstanceInfoDir[
                indexHashGate[g]] or "INV" in gateInstanceInfoDir[indexHashGate[g]] or "ADD" in gateInstanceInfoDir[
                indexHashGate[g]] or "DFF" in gateInstanceInfoDir[indexHashGate[g]]:
                g = random.randint(len(node_feature) // 2, len(node_feature) - 1)
                number += 1
                if number >= 300:
                    break
            if number >= 300:
                continue
            print(g)
            record.append(g)
            print(indexHashGate[g], gateInstanceInfoDir[indexHashGate[g]])
            print(pb0_edge[gate_output[indexHashGate[g]][0]])
            level = random.randint(2, 5)
            print(level)
            # template.append(gateInstanceInfoDir[indexHashGate[g]])
            # Create a mapping for fast lookup of a node's outgoing edges
            out_edges = {i: [] for i in range(len(node_feature))}
            edgeIndex = torch.tensor(edge_index, dtype=torch.int32)
            for i, j in edgeIndex.t().tolist():
                out_edges[j].append(i)
            # print(out_edges)
            current_input = [g]
            # print(current_input)
            prim_template = []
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
                                # print(">>>>>>>>", template_str)
                                template_str = template_str.replace(instanceInput, "%s")
                                continue
                            elif len(out_edges[i]) > 0 and l < level - 1 and random.randint(1, 10) > stop_seed:
                                template_str = template_str.replace(instanceInput, "trojOut_" + instanceInput)
                                next_input.add(i)
                            else:
                                template_str = template_str.replace(instanceInput, "%s")
                            # print(template_str)

                        template.append(template_str)

                current_input = next_input
            # print(template)
            print("==================================")
            templateStr = ""
            for value in template:
                # print(value)
                templateStr += value + ";\n"
            payload_gateTemplate = {
                0: "xor2x1 trojanPayload0 (.DIN1(%s),.DIN2(temp%s),.Q(%s));\n",
                1: "or2x1 trojanPayload1 (.DIN1(%s),.DIN2(temp%s),.Q(%s));\n",
            }
            payload = payload_gateTemplate[0].replace("%s", activate_signal, 1)
            if len(template) >= 6:
                print(templateStr)
                template_json.append([templateStr, payload])
        return template_json

    return edge_index, node_feature, edge_feature, label, level, indexHashGate, indexHashEdge, edge_label, switch_Frequency_list, gateStrList


def circuitParser3(filepath):
    print(f"============================={filepath}=============================")
    output_name = ["Q", "QN", "Y", "SO", "ZN", "Z", "IQ", "CO", "Cout"]
    pb1_edge = {"0": 0.0, "1": 1.0, "1x": 0.5}
    pb0_edge = {"0": 1.0, "1": 0.0, "1x": 0.5}

    verilog_lines, primInput, primOutput, wire = parseline(filepath)

    # print("wire", wire)
    # Process assign statements
    verilog_lines = lineFormation(verilog_lines)
    verilog_lines = process_assigns(verilog_lines, primOutput)

    gateInstanceInfo, nodes, gate_output, output_gate, gateInstanceInfoDir = parseInstance(verilog_lines, primInput,
                                                                                           primOutput, wire,
                                                                                           output_name)
    # print("Instance-name to instance-statement mapping:\n", gateInstanceInfoDir)
    # print(gateInstanceInfo)
    # insert_trojan(primInput, primOutput, gateInstanceInfo)
    # gateInstanceInfo: list [original gate type, unified gate type, gate module instance name, module port list, module input list]; module ports correspond one-to-one with module inputs
    # node: list of all gate module instance names
    # gate_output: dict; key = each gate module instance name, value = the set of output signals of that gate module instance; this dict represents all output signals of each gate module instance
    # output_gate: dict, the reverse of the above; key = signal name, value = the gate module instance producing that signal; this dict indicates which gate module instance emits each signal, including dual-output gates
    # print(output_gate)
    level_dict = dict()  # Compute and store the level of each gate circuit
    nodeInstanceInfo = dict()  # After converting the circuit into a directed graph, record the key information of each gate node: [gate node type, input node set, output node set]

    effect_input = set()  # Record the input signals actually used in the circuit
    effect_output = set()

    # After converting the circuit graph into a directed graph, two kinds of connections are considered: first, connections between primary input nodes and gate nodes; second, connections between gate nodes; # connections between gate nodes and output nodes are no longer considered
    for info in gateInstanceInfo:
        # print(info)
        gate_type, instance_name, ports, connections = info[1], info[2], info[3], info[4]
        input_node, output_node = [], []
        nodeInstanceInfo[instance_name] = [gate_type, input_node, output_node]  # [gate node type, input node set, output node set]
        for i in range(len(ports)):  # Iterate over all ports, distinguishing input ports from output ports

            if "clk" == ports[i].lower() or "ck" == ports[i].lower() or "ckn" == ports[i].lower():
                continue
            # Handle some special inputs
            if "1'b0" in connections[i] or "1'h0" in connections[i]:
                input_node.append("0")
                continue
            elif "1'b1" in connections[i] or "1'h1" in connections[i]:
                input_node.append("1")
                continue
            elif "1'hx" in connections[i] or "1'bx" in connections[i]:
                input_node.append("1x")
                continue

            if ports[i] in output_name:  # Output signals corresponding to output ports
                if connections[i] in primOutput:
                    nodeInstanceInfo[connections[i]] = ["output", [], []]
                    pb1_edge[connections[i]] = 0.5
                    pb0_edge[connections[i]] = 0.5
                    effect_output.add(connections[i])
                    # level_dict[connections[i]] = 0
                output_node.append(connections[i])
            else:
                if connections[i] in primInput or connections[i] not in output_gate:  # If the current input is not the output of any instance, treat it as a primary input
                    level_dict[connections[i]] = 1
                    effect_input.add(connections[i])
                    nodeInstanceInfo[connections[i]] = ["input", [], []]
                    pb1_edge[connections[i]] = 0.5
                    pb0_edge[connections[i]] = 0.5
                input_node.append(connections[i])
    # Add input signals to the mapping
    effect_input = list(effect_input)
    effect_output = list(effect_output)
    for input_wire in effect_input:
        gate_output[input_wire] = [input_wire]
        output_gate[input_wire] = input_wire

    edge_instance = {}
    edge_in = {}
    random_node = []
    random_edge = [[], []]
    for ins_name, ins_info in nodeInstanceInfo.items():
        # print(">>>>>>>>>>>>>>>>>>",ins_name,ins_info)
        random_node.append(ins_name)
        # for inp in ins_info[2]:
        #     if inp in primOutput:
        #         edge_instance[output_gate[inp]] = []
        for inp in ins_info[1]:  # ins_info[1] is the input of the current gate instance
            if inp == "1" or inp == "0" or inp == "1x":
                continue
            if inp not in output_gate:
                continue
            if output_gate[inp] in edge_instance:
                edge_instance[output_gate[inp]].append(ins_name)
                # random.shuffle(edge_instance[output_gate[inp]])  # Shuffle the reading order
            else:
                edge_instance[output_gate[inp]] = [ins_name]

            random_edge[0].append(output_gate[inp])
            random_edge[1].append(ins_name)

            if ins_name in edge_in:
                edge_in[ins_name].append(output_gate[inp])
            else:
                edge_in[ins_name] = [output_gate[inp]]
        # print(edge_instance)

    calculateLevel(gate_level=level_dict, edge=edge_instance, prim_input=effect_input, g_node=random_node,
                   edges=random_edge)
    # level_dict["0"] = 0
    # level_dict["1"] = 0
    # level_dict["1x"] = 0
    # print("level_dict", len(level_dict), level_dict)
    level_list = sorted(level_dict.items(), key=lambda x: (x[1], x[0]))
    # print(level_list)
    # calculateLevel assigns levels only via BFS downstream from the primary inputs: for combinational cycles it simply continues when has_path hits
    # Gates whose inputs are all constants/floating get no level and leak out of level_list, causing a later
    # random_node.index() to raise ValueError. These gates are appended to the end of the sequence as a fallback,
    # ensuring that random_node covers every instance in nodeInstanceInfo.
    _missing_level_nodes = [n for n in nodeInstanceInfo if n not in level_dict]
    if _missing_level_nodes:
        _tail_level = (level_list[-1][1] + 1) if level_list else 0
        for _n in _missing_level_nodes:
            level_dict[_n] = _tail_level
            level_list.append((_n, _tail_level))
    # Topological sorting is used here to recompute node levels, but removing cycles is very time-consuming
    random_node = [value[0] for value in level_list]
    # print(random_node)
    for idx in range(len(random_edge[0])):
        random_edge[0][idx] = random_node.index(random_edge[0][idx])
        random_edge[1][idx] = random_node.index(random_edge[1][idx])
    # Topological sorting is used here to recompute node levels, but removing cycles is very time-consuming
    # # Perform topological sorting and record topological levels
    sorted_nodes, level_dict = topological_sorting_with_levels(random_node, random_edge)
    # print("Topological sorting result:", sorted_nodes)
    # print("Topological level of each node:", level_dict)

    level_list = sorted(level_dict.items(), key=lambda x: (x[1], x[0]))
    # print()
    # print(str(level_list))
    max_level = level_list[-1][1]
    # print("level_list", max_level, level_list)
    # Renumber each gate node according to its level order
    gateMapIndex = dict()  # Store the mapping between each gate instance and its index
    indexHashGate = []  # List storing the gate instance corresponding to each index
    for index, value in enumerate(level_list):
        # print(index,value)
        gate = level_list[index][0]
        gateMapIndex[gate] = index
        indexHashGate.append(gate)

    print("Node instances", len(nodeInstanceInfo))
    gateInstanceStrDir = {}
    # for key, value in nodeInstanceInfo.items():
    #     # print("========", key, value)
    #     out_drive = []
    #     if key in edge_instance.keys():
    #         out_drive = edge_instance[key]
    #         # print(out_drive)
    #         for i in range(len(out_drive)):
    #             out_drive[i] = "G" + str(gateMapIndex[out_drive[i]])
    #
    #     if len(value[1]) == 0:
    #         gateInstanceStrDir[key] = (f'The primaryInput signal {"G" + str(gateMapIndex[key])} can drive gates '
    #                                     f'{"{"}{",".join(out_drive)}{"}"}.')
    #         # Driven by gates {G3, G4}, the AND2 gate G2 can drive gates {G5, G6}.
    #         # print(gateInstanceInfoDir[key])
    #         continue
    #     input_node = []
    #     output_node = []
    #     for i in range(len(value[1])):
    #         if value[1][i] == "0":
    #             input_node.append("1b0")
    #         elif value[1][i] == "1":
    #             input_node.append("1b1")
    #         else:
    #             input_node.append("G" + str(gateMapIndex[output_gate[value[1][i]]]))
    #             # print(output_gate[value[1][i]],gateMapIndex[output_gate[value[1][i]]],indexHashGate[gateMapIndex[output_gate[value[1][i]]]])
    #             # gateInstanceInfoDir[key] = gateInstanceInfoDir[key].replace(value[1][i],input_node[-1])
    #     for i in range(len(value[2])):
    #         output_node.append("G" + str(gateMapIndex[output_gate[value[2][i]]]))
    #
    #     gateInstanceStrDir[
    #         key] = f'Driven by logic gates {"{"}{", ".join(input_node)}{"}"}, the {value[0]} logic gate {output_node[0]} can drive gates {"{"}{",".join(out_drive)}{"}"}.'
    # gateInstanceInfoDir[key] = gateInstanceInfoDir[key].replace(key, output_node[0])
    for key, value in nodeInstanceInfo.items():
        # print(key, value)
        calculateProbabilityOfEachGate(pbG_1=pb1_edge,
                                       pbG_0=pb0_edge,
                                       gateType=value[0],
                                       inputPort=value[1],
                                       output=value[2],
                                       node_type=nodeInstanceInfo,
                                       outputgate=output_gate,
                                       record={})
    Qf = [0.0 for _ in range(len(indexHashGate))]
    for i in range(len(indexHashGate)):
        # if indexHashGate[i] in gateInstanceInfoDir:
        #     gateStrList.append(gateInstanceInfoDir[indexHashGate[i]])
        # else:
        #     gateStrList.append(indexHashGate[i])
        # if label[i] == 1:
        #     print(gateStrList[-1])
        # text_feature = text2Embedding([gateStrList[i]])
        output = gate_output[indexHashGate[i]]
        liveness = pb0_edge[output[0]] * (1 - pb0_edge[output[0]])
        # liveness_exp = 1 / math.exp(liveness)
        # liveness_exp = project_pb(liveness)
        Qf[i] = math.exp(-liveness)

    return nodeInstanceInfo, gateInstanceInfoDir, Qf, pb0_edge, gate_output


def netlist2Graph(filepath, generate=0, sample=0, threshold=0.9):
    print(f"============================={filepath}=============================")
    new_lib = {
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
    verilogLib = ["input", "simple_combine", "complex_combine", "sequence_sdff", "sequence_dff"]
    all_verilogLib = ['input', 'and', 'isolorx', 'or', 'bufx', 'ibuffx', 'clkbufx', 'nbuffx', 'nb', 'buf', 'invx',
                      'not', 'inv_x', 'hi', 'ib', 'i', 'inv', 'dffarx', 'tlatx', 'dffnx', 'dffx', 'lsdnenx', 'lsdnx',
                      'dffcs', 'dffles', 'dffs', 'dffp', 'dffnsrx', 'dffnrx', 'sdffnsrx', 'sdfftrx', 'sdffnx',
                      'sdffnrx', 'sdffx', 'sdffs', 'dff', 'dffscs', 'dffsrx', 'sdffsrx', 'sdffascs', 'sdffarx', 'larx',
                      'aldffpp', 'dlatchn', 'sdff', 'dffass', 'sdffss', 'haddx', 'faddx', 'addhx', 'isolandx', 'nor',
                      'nori', 'xnor', 'xor', 'nnd', 'nand', 'xnr', 'aoai', 'ao33', 'aoi33', 'ao222', 'aoi222', 'ao221',
                      'aoi221', 'ao211', 'aoi211', 'ao21', 'aoi21', 'ao22', 'oa33', 'oai33', 'oa222', 'oai222', 'oa221',
                      'oai221', 'oa211', 'oai211', 'oa21', 'oai21', 'oa22', 'aoai1112', 'aoi123', 'aoi2221', 'aoi4111',
                      'oaaoi1123', 'aoai122', 'oai1112', 'oai2222', 'oai322', 'oai321', 'oai32', 'oai13', 'aoi13',
                      'aoi23', 'oai24', 'aoi42', 'aoi22', 'oai22', 'cmpr', 'dffhqx', 'dfftrx', 'dfftrxl', 'dffsx',
                      'oai31x', 'oai2bb1x', 'aoi2bb2x', 'aoi2bb1x', 'aoi31x', 'aoi32x', 'oai2bb2x', 'addfx', 'mux',
                      'mx', 'dsmxc', 'mxi']

    output_name = ["Q", "QN", "Y", "SO", "ZN", "Z", "IQ", "CO", "Cout"]
    pb1_edge = {"0": 0.0, "1": 1.0, "1x": 0.5}
    pb0_edge = {"0": 1.0, "1": 0.0, "1x": 0.5}

    verilog_lines, primInput, primOutput, wire = parseline(filepath)

    # print("wire", wire)
    # Process assign statements
    verilog_lines = lineFormation(verilog_lines)
    verilog_lines = process_assigns(verilog_lines, primOutput)

    gateInstanceInfo, nodes, gate_output, output_gate, gateInstanceInfoDir = parseInstance(verilog_lines, primInput,
                                                                                           primOutput, wire,
                                                                                           output_name)
    # print(gateInstanceInfoDir)
    # for key,value in gateInstanceInfoDir.items():
    random.shuffle(nodes)
    print(nodes)
    node_dir = {}
    for i in range(len(nodes)):
        node_dir[nodes[i]] = "G" + str(i)
    print(gate_output)
    nodeInstanceInfo = dict()  # After converting the circuit into a directed graph, record the key information of each gate node: [gate node type, input node set, output node set]

    primary_input = set()  # Record the input signals actually used in the circuit
    primary_output = set()

    all_signal = set()
    all_gate = set()

    # After converting the circuit graph into a directed graph, two kinds of connections are considered: first, connections between primary input nodes and gate nodes; second, connections between gate nodes; # connections between gate nodes and output nodes are no longer considered
    for info in gateInstanceInfo:
        # print(info)
        gate_type, instance_name, ports, connections = info[1], info[2], info[3], info[4]
        input_node, output_node = [], []
        nodeInstanceInfo[instance_name] = {"type": gate_type, "input_wire": input_node,
                                           "output_wire": output_node}  # [gate_type, input_node, output_node]  # [gate node type, input node set, output node set]

        for i in range(len(ports)):  # Iterate over all ports, distinguishing input ports from output ports

            if "clk" == ports[i].lower() or "ck" == ports[i].lower() or "ckn" == ports[i].lower():
                continue
            # Handle some special inputs
            if "1'b0" in connections[i] or "1'h0" in connections[i]:
                input_node.append("0")
                continue
            elif "1'b1" in connections[i] or "1'h1" in connections[i]:
                input_node.append("1")
                continue
            elif "1'hx" in connections[i] or "1'bx" in connections[i]:
                input_node.append("1x")
                continue

            if ports[i] in output_name:  # Output signals corresponding to output ports
                if connections[i] in primOutput:
                    nodeInstanceInfo[connections[i]] = {"type": "primary_output", "input_wire": [], "output_wire": []}
                    primary_output.add(connections[i])
                #     pb1_edge[connections[i]] = 0.5
                #     pb0_edge[connections[i]] = 0.5
                #     effect_output.add(connections[i])
                #     # level_dict[connections[i]] = 0
                output_node.append(connections[i])
            else:
                if connections[i] in primInput or connections[i] not in output_gate:  # If the current input is not the output of any instance, treat it as a primary input
                    primary_input.add(connections[i])
                    nodeInstanceInfo[connections[i]] = {"type": "primary_input", "input_wire": [], "output_wire": []}
                    # pb1_edge[connections[i]] = 0.5
                    # pb0_edge[connections[i]] = 0.5
                input_node.append(connections[i])
            all_signal.add(connections[i])

    primary_input = list(primary_input)
    for i in range(len(primary_input)):
        node_dir[primary_input[i]] = "PI" + str(i)

    primary_output = list(primary_output)
    for i in range(len(primary_output)):
        node_dir[primary_output[i]] = "PO" + str(i)

    all_signal = list(all_signal)
    random.shuffle(all_signal)
    signal_dir = {}

    for i in range(len(all_signal)):
        if all_signal[i] in primary_input or all_signal[i] in primary_output:
            signal_dir[all_signal[i]] = node_dir[all_signal[i]]
        else:
            signal_dir[all_signal[i]] = "s" + str(i)
    print(signal_dir)
    formatInstance = {}
    for key, value in nodeInstanceInfo.items():
        # print(key, value)
        inputWire = value['input_wire']
        for i in range(len(inputWire)):
            inputWire[i] = signal_dir[inputWire[i]]
        outputWire = value['output_wire']
        for i in range(len(outputWire)):
            outputWire[i] = signal_dir[outputWire[i]]
        type = value['type']
        # if "primary" in type:
        #     formatInstance[key] = value
        #     print("<<<", key, value)
        # else:
        formatInstance[node_dir[key]] = {'type': type, 'input_wire': inputWire, 'output_wire': outputWire}
        print(">>>", node_dir[key], formatInstance[node_dir[key]])

    print(str(formatInstance))
    print(node_dir)

    return nodeInstanceInfo


def text2Embedding(gateStr):
    from transformers import AutoTokenizer, AutoModel
    import torch
    import torch.nn.functional as F
    # Mean Pooling - Take attention mask into account for correct averaging
    def mean_pooling(model_output, attention_mask):
        token_embeddings = model_output[
            0]  # First element of model_output contains all token embeddings
        input_mask_expanded = attention_mask.unsqueeze(-1).expand(token_embeddings.size()).float()
        return torch.sum(token_embeddings * input_mask_expanded, 1) / torch.clamp(
            input_mask_expanded.sum(1), min=1e-9)

    # Load model from HuggingFace Hub
    # tokenizer = AutoTokenizer.from_pretrained('sentence-transformers/all-MiniLM-L6-v2')
    # model = AutoModel.from_pretrained('sentence-transformers/all-MiniLM-L6-v2')
    model_save_path = os.environ.get(
        "TS_LLM_MODEL_DIR",
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "data", "models", "minilm"))
    model = AutoModel.from_pretrained(model_save_path, local_files_only=True)
    tokenizer = AutoTokenizer.from_pretrained(model_save_path, local_files_only=True)

    # Tokenize sentences
    encoded_input = tokenizer(gateStr, padding=True, truncation=True, return_tensors='pt')

    # Compute token embeddings
    with torch.no_grad():
        model_output = model(**encoded_input)

    # Perform pooling
    sentence_embeddings = mean_pooling(model_output, encoded_input['attention_mask'])

    # Normalize embeddings
    sentence_embeddings = F.normalize(sentence_embeddings, p=2, dim=1)

    # Set PyTorch print options so output is not truncated
    # torch.set_printoptions(threshold=float('inf'))
    # print("Sentence embeddings:")
    # print(sentence_embeddings)
    return sentence_embeddings


def topological_sorting_with_levels(g_node, edges):
    # Create a simple directed graph
    G = nx.DiGraph()
    # Add nodes
    G.add_nodes_from(list(range(len(g_node))))
    # Convert to a list of (source, target) tuples required by NetworkX
    edge_tuples = [(src, dst) for src, dst in zip(edges[0], edges[1])]
    # for e in edge_tuples:
    #     print(e, g_node[e[0]], '->', g_node[e[1]])
    # Add edges
    G.add_edges_from(edge_tuples)
    """
            Identify and break cycles in the graph
        """
    # Repeatedly find a cycle and remove one of its edges until the graph has no cycles
    while True:
        try:
            # Find one cycle in the graph
            cycle = nx.find_cycle(G)
            # print("Cycle found!", cycle)
            # Remove one edge from the cycle
            u, v = cycle[-1]
            G.remove_edge(u, v)
        except nx.NetworkXNoCycle:  # Break out of the loop when the graph has no cycles
            break
    """
        Perform topological sorting and record the topological level of each node
        """

    # Compute the in-degree of each node
    in_degree = dict(G.in_degree())
    # Initialize the queue by adding all nodes with in-degree 0
    # deque: list.pop(0) is O(n), degrading to O(V^2) on the 167k-node AES.
    queue = collections.deque(node for node, degree in in_degree.items() if degree == 0)
    # Initialize the topological-level dictionary
    levels = {node: 1 for node in queue}
    # Initialize the sorted-result list
    sorted_nodes = []

    while queue:
        # Pop a node from the queue
        node = queue.popleft()
        # Append the node to the sorted-result list
        sorted_nodes.append(node)
        # Iterate over all successors of the node
        for neighbor in G.successors(node):
            # Decrement the successor's in-degree by 1, equivalent to deleting the edge (node->neighbor) from G
            in_degree[neighbor] -= 1
            if in_degree[neighbor] == 0:
                # When a successor's in-degree becomes 0, add it to the queue
                queue.append(neighbor)
                # Compute the topological level of the successor
                levels[neighbor] = levels[node] + 1
    level_dir = {}
    for key, value in levels.items():
        level_dir[g_node[key]] = value
    new_nodes = [g_node[i] for i in sorted_nodes]
    return new_nodes, level_dir


def calculateGraphFeature(node, edges):
    # print(node)
    # print(edges)
    # Create a simple directed graph
    G = nx.DiGraph()
    # Add nodes
    G.add_nodes_from(list(range(len(node))))
    # Convert to a list of (source, target) tuples required by NetworkX
    edge_tuples = [(src, dst) for src, dst in zip(edges[0], edges[1])]
    # for e in edge_tuples:
    #     print(e, node[e[0]], '->', node[e[1]])
    # Add edges
    G.add_edges_from(edge_tuples)

    # 1. Compute node degrees
    # In-degree: the number of edges pointing to the node
    in_degree = G.in_degree()
    # Out-degree: the number of edges leaving the node
    out_degree = G.out_degree()
    # Total degree: in-degree plus out-degree
    degree = G.degree()

    # print("Node in-degree:", dict(in_degree))
    # print("Node out-degree:", dict(out_degree))
    # print("Node total degree:", dict(degree))

    # 2. Compute betweenness centrality
    # Betweenness centrality measures how often a node acts as an intermediate node on shortest paths in the graph
    # betweenness_centrality = nx.betweenness_centrality(G)
    # print("Node betweenness centrality:", betweenness_centrality)

    # 3. Compute the clustering coefficient
    # For directed graphs, the local clustering coefficient is usually computed
    # In an undirected graph, the clustering coefficient indicates how tightly a node's neighbors are interconnected
    # For a directed graph, what is computed is the connectivity of triads
    if isinstance(G, nx.DiGraph):
        local_clustering_coefficient = nx.clustering(G.to_undirected())
    else:
        local_clustering_coefficient = nx.clustering(G)
    # print("Node local clustering coefficient:", local_clustering_coefficient)

    # 4. Compute other common features
    # Closeness centrality: the reciprocal of the average shortest-path length from a node to all other nodes in the graph
    # closeness_centrality = nx.closeness_centrality(G)
    # print("Node closeness centrality:", closeness_centrality)

    # Compute degree centrality
    degree_centrality = nx.degree_centrality(G)
    # print("Node degree centrality:", degree_centrality)
    # Compute PageRank
    pagerank = nx.pagerank(G)
    # print("Node PageRank:", pagerank)
    # Eigenvector centrality: measures a node's importance in terms of the importance of its neighbors
    # eigenvector_centrality = nx.eigenvector_centrality(G)
    # print("Node eigenvector centrality:", eigenvector_centrality)
    return in_degree, out_degree, local_clustering_coefficient, degree_centrality, pagerank


def calculateLevel(gate_level: dict, edge: dict, prim_input: list, g_node, edges):
    # Create a simple directed graph
    G = nx.DiGraph()
    # Add nodes
    G.add_nodes_from(list(range(len(g_node))))
    # Convert to a list of (source, target) tuples required by NetworkX
    edge_tuples = [(src, dst) for src, dst in zip(edges[0], edges[1])]
    # for e in edge_tuples:
    #     print(e, g_node[e[0]], '->', g_node[e[1]])
    # Add edges
    G.add_edges_from(edge_tuples)

    # This is still too time-consuming on large circuits; it needs optimization, at least removing one loop
    # print(edge)
    # print(gate_level)
    current_level = prim_input
    while len(current_level) > 0:
        next_level = set()
        for current_node in current_level:
            if current_node not in edge:
                continue
            for next_node in edge[current_node]:
                # if next_node in prim_output:
                #     gate_level[next_node] = 0
                #     continue
                if next_node in gate_level:
                    start_node = g_node.index(next_node)
                    end_node = g_node.index(current_node)
                    if nx.has_path(G, start_node, end_node):
                        # Get the shortest path
                        # shortest_path = nx.shortest_path(G, start_node, end_node)
                        # for i in range(len(shortest_path)):
                        #     shortest_path[i] = g_node[shortest_path[i]]
                        # print(f"Shortest path from node {next_node} to node {current_node}: {shortest_path}")
                        continue
                    # if gate_level[next_node] < gate_level[current_node]:
                    #     continue
                    # if gate_level[current_node] == gate_level[next_node]:
                    # if gate_level[next_node] < gate_level[current_node]+1:
                    #     gate_level[next_node] = gate_level[current_node]+1
                    #     next_level.append(next_node)

                    if gate_level[next_node] < gate_level[current_node] + 1:
                        gate_level[next_node] = gate_level[current_node] + 1
                        # print("Updating node", next_node,gate_level[next_node])
                        # next_level.add(next_node)
                else:
                    gate_level[next_node] = gate_level[current_node] + 1
                    next_level.add(next_node)
        current_level = list(next_level)
    return


# "dffnrx":"dffnrx","sdffnsrx":"sdffnsrx",'sdfftrx': 'sdfftrx',"sdffnx":"sdffnx","sdffnrx":"sdffnrx","dffnsrx":"dffnsrx"
def calculateProbabilityOfEachGate(pbG_1, pbG_0, gateType: str, inputPort: list, output: list, node_type: dict,
                                   outputgate: dict, record: dict, depth=0):
    if len(inputPort) == 0 or len(output) == 0:
        # print(gateType)
        return
    if _TS_PROB_DEPTH and depth >= _TS_PROB_DEPTH:
        pbG_1[output[0]] = 0.5
        pbG_0[output[0]] = 0.5
        return
    # How to update the level of each gate in a principled way
    for in_p in inputPort:
        if in_p not in pbG_0.keys() or in_p not in pbG_1.keys():  # If any input node still has an uncomputed probability, use recursion and compute the pending probabilities first
            value_t = node_type[outputgate[in_p]]
            # print(in_p,outputgate[in_p],"=======================",value_t)
            if in_p not in record:
                record[in_p] = 1
                calculateProbabilityOfEachGate(pbG_1, pbG_0, value_t[0], value_t[1], value_t[2], node_type,
                                               outputgate, record, depth + 1)
    for in_p in inputPort:
        if in_p not in pbG_0.keys() or in_p not in pbG_1.keys():
            pbG_1[in_p] = 0.5
            pbG_0[in_p] = 0.5
    # print(gateType,inputPort,output)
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
            # Q = "(!(!RN)*((D)+(!SN)))"
            # QN = "(!(!SN)*(!(D)+(!RN)))"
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
            # print(output)
            # print(inputPort)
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
            # print(node_type[outputgate[Q]])
            # print(inputPort)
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
            # OUTS = (AIN ^ BIN) ^ CIN;OUTC = ((AIN & BIN) | (BIN & CIN) | (CIN & AIN))
            # print(inputPort, output)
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
            # Set the initial value to 0
            D, ENB = inputPort
            Q = output[0]
            pbG_1[Q] = pbG_1[D] * pbG_1[ENB]
            pbG_0[Q] = 1 - pbG_1[Q]
            return

        if gateType == "mux":
            Q = output[0]
            # print(node_type[outputgate[Q]])
            # print(inputPort)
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

        # 'dffhqx': 'sequence_dff', 'dfftrx': 'sequence_dff', 'dfftrxl': 'sequence_dff',

        # "oai31x": 'combine', "oai2bb1x": 'combine', "aoi2bb2x": 'combine', "aoi2bb1x": 'combine',
        # "aoi31x": 'combine', "aoi32x": 'combine', 'oai2bb2x': 'combine',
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
            # Q = "(!(!RN)*((D)+(!SN)))"
            # QN = "(!(!SN)*(!(D)+(!RN)))"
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
            # print(inputPort,output)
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
            # print(inputPort, output)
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
            # print(inputPort, output)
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
            # print(inputPort,output)
            # Q = "(((SE * SI) + (D * !SE)))"
            # QN = "(!(((SE * SI) + (D * !SE))))"
            DIN, SDIN, SSEL = inputPort
            Q = output[0]
            pbG_1[Q] = pbG_1[DIN] * pbG_0[SSEL] + pbG_1[SSEL] * pbG_1[SDIN]
            pbG_0[Q] = 1 - pbG_1[Q]

            if len(output) > 1:
                QN = output[1]
                pbG_1[QN] = pbG_0[Q]
                pbG_0[QN] = pbG_1[Q]
            # print("P(output=0) for the simple D flip-flop sdff:", pbG_0[Q])
            # print("P(output=1) for the simple D flip-flop sdff:", pbG_1[Q])
            return

        if gateType == "sdffascs":
            # print(inputPort, output)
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
            # print(inputPort, output)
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
            # print(inputPort, output)
            # Q = "(!(!RN)*((( (SE * SI) + (D * !SE) ))+(!SN)))"
            # QN = "(!(!SN)*(!(((SE * SI) + (D * !SE)))+(!RN)))"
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
            # print(inputPort,output)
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
            # print(inputPort,output)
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
            # print(inputPort,output)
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
            # print(inputPort,output)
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
            # ao221
            pbG_1[ZN] = p1 + p2 + p3 - p1 * p2 - p1 * p3 - p2 * p3 + p1 * p2 * p3
            pbG_0[ZN] = 1 - pbG_1[ZN]
            if 'i' in gateType:
                # "aoi221"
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
            # print(inputPort,output)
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
    if gateType == "input":
        return True


def writeVerilog(inputList, outputList, wireList,
                 file_path="/home/xzj/GNN_xzj/graphTransformer4HT/Data/combinationVerilogBench/", fileName="1",
                 gateInstanceInfo_all=None):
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
    print(inputList)
    print(output_gate)
    print(indexHashGate)
    split = 588
    # Read a nested dict from the JSON file /home/xzj/GNN_xzj/NET4RNT/Util/large_rnt_template.json,
    small_template = "/home/xzj/GNN_xzj/NET4RNT/Util/combine.json" # corresponding to /home/xzj/GNN_xzj/NET4RNT/data/newRareHT/2
    large_template = "/home/xzj/GNN_xzj/NET4RNT/Util/final_rnt_template.json" #corresponding to /home/xzj/GNN_xzj/NET4RNT/data/newRareHT/1 and /home/xzj/GNN_xzj/NET4RNT/data/newRareHT/combine
    trusthub_template = "/home/xzj/GNN_xzj/NET4RNT/Util/sample_trusthub_template.json" #corresponding to /home/xzj/GNN_xzj/NET4RNT/data/trusthubHT2
    with open(trusthub_template, 'r') as json_file:
        trojan_dir = json.load(json_file)
    instanceStr_dir = {}
    for value in nodeInstance:
        # print(value)
        module_type = value[0]
        instance_name = value[2]
        port = value[3]
        wire = value[4]
        for i in range(len(port)):
            port[i] = f'.{port[i]}({wire[i]})'

        # print(port)
        port_str = ",".join(port)
        instance_str = f'{module_type} {instance_name}({port_str});\n'
        print(">>>>>>>",instance_str)
        instanceStr_dir[instance_name] = instance_str

    pb_1 = collections.OrderedDict(sorted(pb_1.items(), key=lambda item: item[1]))
    pb_0 = collections.OrderedDict(sorted(pb_0.items(), key=lambda item: item[1]))
    del pb_1["1"]
    del pb_1["0"]
    del pb_1["1x"]
    del pb_0["1"]
    del pb_0["0"]
    del pb_0["1x"]
    # trojan_index = random.sample(list(range(0, len(trojan_dir) - 1)), 80)
    # num = 30 + int(len(nodeInstance) // 100)

    # if num < 0:
    #     num = 50

    # num = 46
    repeat = 2
    trojan_sample = list(
        range(0, len(trojan_dir)))  # random.sample(list(range(0, len(trojan_dir) - 1)), num)
    # trojan_sample = random.sample(list(range(split, len(trojan_dir))), num)  # sequence
    # trojan_sample = random.sample(list(range(0, split // 2)), num)  # combine

    count = 0
    threshold = [0.05,0.1]
    def sampleWithArrange(min_value=0.05, max_value=0.1, sample_num=150):  # Define the range of triggering probabilities and sample nodes that meet the requirement
        keys_in_range_1 = [key for key, value in pb_1.items() if
                           (min_value < value <= max_value) and key not in inputList and key not in outputList]
        keys_in_range_0 = [key for key, value in pb_0.items() if
                           (min_value < value <= max_value) and key not in inputList and key not in outputList]

        # all_keys = keys_in_range_1 + keys_in_range_0 + keys_in_normal_1 + keys_in_normal_0
        all_keys = (random.sample(keys_in_range_1, min(sample_num, len(keys_in_range_1))) +
                    random.sample(keys_in_range_0, min(sample_num, len(keys_in_range_0)))
                    )
        all_keys_dir = {}
        print("==========", all_keys)
        for p in range(len(all_keys)):
            # print(pb_1[all_keys[p]])
            # print(output_gate[all_keys[p]])
            all_keys_dir[output_gate[all_keys[p]]] = all_keys[p]
            all_keys[p] = indexHashGate.index(output_gate[all_keys[p]])
        all_keys.sort()

        # sampled_nodes = set()
        # print(len(all_keys), all_keys)
        # record = {}
        # all_keys = random.sample(all_keys, 60)
        # print("###########", all_keys)

        sampled_nodes = set()
        # # while len(sampled_nodes) < sample_size:
        for p in range(len(all_keys)):
            start_node = all_keys[p]
            for q in range(len(all_keys)):
                # if p == q:
                #     continue
                end_node = all_keys[q]
                if not nx.has_path(G, start_node, end_node):
                    # shortest_path = nx.shortest_path(G, start_node, end_node)
                    # print(f"Shortest path from node {start_node} to node {end_node}: {shortest_path}")
                    sampled_nodes.add(end_node)
                else:
                    if start_node in sampled_nodes:
                        sampled_nodes.remove(start_node)
                    # break
        # print(len(sampled_nodes), sampled_nodes)
        sampled_nodes = list(sampled_nodes)
        final_sampled_nodes = sampled_nodes.copy()
        for p in range(len(sampled_nodes)):
            start_node = sampled_nodes[p]
            for q in range(p + 1, len(sampled_nodes)):
                end_node = sampled_nodes[q]
                if nx.has_path(G, start_node, end_node):
                    shortest_path = nx.shortest_path(G, start_node, end_node)
                    # print(f"Shortest path from node {start_node} to node {end_node}: {shortest_path}")
                    if start_node in final_sampled_nodes:
                        final_sampled_nodes.remove(start_node)
                elif nx.has_path(G, end_node, start_node):
                    shortest_path = nx.shortest_path(G, end_node, start_node)
                    if end_node in final_sampled_nodes:
                        final_sampled_nodes.remove(end_node)
                    # print(f"===========Shortest path from node {end_node} to node {start_node}: {shortest_path}")
        for p in range(len(final_sampled_nodes)):
            start_node = final_sampled_nodes[p]
            for q in range(p + 1, len(final_sampled_nodes)):
                end_node = final_sampled_nodes[q]
                if nx.has_path(G, start_node, end_node):
                    shortest_path = nx.shortest_path(G, start_node, end_node)
                    print(f"Node {start_node} to node {end_node}'s shortest path: {shortest_path}")
                elif nx.has_path(G, end_node, start_node):
                    shortest_path = nx.shortest_path(G, end_node, start_node)
                    print(f"===========Node {end_node} to node {start_node}'s shortest path: {shortest_path}")
        for p in range(len(final_sampled_nodes)):
            final_sampled_nodes[p] = all_keys_dir[indexHashGate[final_sampled_nodes[p]]]
            # print(pb_1[final_sampled_nodes[p]])
        print(len(final_sampled_nodes), final_sampled_nodes)
        return final_sampled_nodes

        # sampled_keys = random.sample(keys_in_range, sample_size) if len(
        #     keys_in_range) >= sample_size else keys_in_range

        # return sampled_keys

    # random.shuffle(trojan_sample)
    # for j in trojan_index:
    for p in range(len(trojan_sample)):
        # trojan_index = random.sample(list(range(1, 587)), 1)[0]
        # trojan_index = random.sample(list(range(0, len(trojan_dir) - 1)), 1)[0]
        # if count >= 300:
        #     break

        trojan_index = trojan_sample[p]
        trojan_index = str(trojan_index)
        # trojan_trigger, trojan_payload = trojan_dir[trojan_index]["trigger"], trojan_dir[trojan_index]["payload"]
        print('============================================================================')
        # print(trojan_trigger, trojan_payload)
        try:
            for k in range(repeat):
                import time
                start_time = time.time()
                gateInstanceInfo_dir = copy.deepcopy(instanceStr_dir)
                sample_node = sampleWithArrange(min_value=0.15, max_value=0.25, sample_num=200)
                # print(len(sample_node))
                sample_node_normal = sampleWithArrange(min_value=0.25, max_value=0.35, sample_num=5)
                # print(len(sample_node_normal))
                trojan_trigger_list = []
                trojan_payload_list = []
                # for i in trojan_index:
                #     trojan_index = str(i)
                trojan_trigger, trojan_payload = trojan_dir[trojan_index]["trigger"], trojan_dir[trojan_index][
                    "payload"]

                sample_num = trojan_trigger.count("%s")
                # print("Number of sampled Trojan inputs", sample_num)
                # rare_1 = sampleWithArrange(sample_size=sample_num, min_value=0.0, max_value=0.1)
                # print(len(rare_1), rare_1)
                # rare_0 = sampleWithArrange(sample_size=sample_num, min_value=0.0, max_value=0.1, is_1=False)
                # print(len(rare_0), rare_0)
                # normal = sampleWithArrange(sample_size=sample_num - len(rare_0) - len(rare_1), min_value=0.3,
                #                                max_value=0.7)
                # print(len(normal), normal)

                # print(len(rare_0)+len(rare_1)+len(normal))
                # trojan_input = rare_1 + rare_0
                trojan_input = random.sample(sample_node + sample_node_normal, sample_num)
                # trojan_input = random.sample(trojan_input, sample_num)
                # trojan_input = rare_1 + rare_0 + normal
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
                    # print(gateInstanceInfo_dir[output_gate[wire]])
                payload_sample += payload_sample
                payload_sample.sort()
                # print(payload_sample)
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
                print(f'Time spent injecting Trojan: {run_time}')
                writeVerilog(inputList, outputList, wireList, file_path=file_path, fileName=fileName + str(count),
                             gateInstanceInfo_all=gateInstance_list)
                count += 1
        except  Exception as e:
            print("An error occurred", e)
    print("Number of generated Trojan circuits:", count)


def creat_trojan(nodeInstance):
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


def kOrderMatrix(edge, N, edge_embedding, indexEdge, node_embedding):
    import torch
    from scipy.sparse import coo_matrix, csr_matrix, csc_matrix
    from torch_geometric.utils import from_scipy_sparse_matrix, add_self_loops
    print("Number of nodes:", N)
    print("Number of edges in the original graph:", len(edge[0]))
    # edge_set = edge.t().tolist()
    edge_set = edge
    print(len(edge_set))
    print(edge_set)
    # Build a k-order reachability matrix; the original first-order adjacency matrix is the basis and the others serve as positional encodings
    # Build the new edge_index here; features of the newly added edges are initialized to all zeros
    value = torch.ones(len(edge[0])).numpy()
    row_array, col_array = edge  # Convert tensor to a NumPy array
    adj_csr_matrix = csr_matrix((value, (row_array, col_array)), shape=(N, N))

    # for i in range(2, 3):
    # print("******************************************")
    k_adj_matrix = (adj_csr_matrix ** 3)
    print("k-order reachability:\n", k_adj_matrix.todense())

    # print("Reverse k-order reachability, forming cycles:\n", k_adj_matrix.transpose().todense())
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
    # edge_embedding = edge_embedding + new_edg_embedding

    # print(f'Number of graph edges at order {i}:', len(k_edge), len(index_edge))
    print(len(edge_set), len(edge_embedding))
    # edge_set = torch.tensor(edge_set, dtype=torch.float64)
    return edge_set


def checkPath(node_num, edge, start_node, end_node):
    # Create a simple directed graph
    G = nx.DiGraph()
    # Add nodes
    G.add_nodes_from(list(range(node_num)))
    # Convert to a list of (source, target) tuples required by NetworkX
    edge_tuples = [(src, dst) for src, dst in zip(edge[0], edge[1])]
    # Add edges
    G.add_edges_from(edge_tuples)
    # start_node = indexHashGate.index("U480")
    # end_node = indexHashGate.index("U466")
    # Check whether two nodes are reachable from each other
    is_reachable = nx.has_path(G, start_node, end_node)
    print(f"Node {start_node} to node {end_node} is reachable: {is_reachable}")
    try:
        # Get the shortest path
        shortest_path = nx.shortest_path(G, start_node, end_node)
        print(f"Node {start_node} to node {end_node}'s shortest path: {shortest_path}")

        # Get all simple paths
        # all_paths = list(nx.all_simple_paths(G, start_node, end_node))
        # print(f"All simple paths from node {start_node} to node {end_node}:")
        # for path in all_paths:
        #     print(path)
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


# def filter_json_by_trigger(input_file, output_file):
#     """Read a JSON file, filter trigger entries that do not contain 'dff', and save to a new file"""
#     try:
#         # Read the original JSON file
#         with open(input_file, 'r', encoding='utf-8') as f:
#             data = json.load(f)
#
#         # Create the filtered dict
#         filtered_data = {}
#         for key, item in data.items():
#             if 'trigger' in item and 'dff' not in item['trigger'].lower():
#                 filtered_data[key] = item
#
#         # Write the filtered JSON file
#         with open(output_file, 'w', encoding='utf-8') as f:
#             json.dump(filtered_data, f, indent=2)
#
#         print(f"Filtering complete; {len(filtered_data)} qualifying entries written to {output_file}")
#         return filtered_data
#
#     except FileNotFoundError:
#         print(f"Error: file not found {input_file}")
#         return None
#     except json.JSONDecodeError:
#         print(f"Error: file {input_file} is not valid JSON")
#         return None
#     except Exception as e:
#         print(f"Unknown error: {e}")
#         return None
#

import json


def filter_json_by_trigger(input_file):
    """Read a single JSON file and filter trigger entries that do not contain 'dff'."""
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        filtered_data = []  # Use a list to store the results
        for key, item in data.items():
            if 'trigger' in item and 'dff' not in item['trigger'].lower():
                # Keep the original key as source_key for traceability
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


def merge_and_save_filtered_data(file1, file2, output_file):
    """Merge the filtered results of two JSON files, renumber the keys, and save to a new file."""
    # Filter the two files separately, ensuring the results are lists
    filtered1 = filter_json_by_trigger(file1)
    filtered2 = filter_json_by_trigger(file2)

    # Merge the result lists
    merged_list = filtered1 + filtered2

    # Renumber: use consecutive integers as keys
    merged_data = {str(i): item for i, item in enumerate(merged_list)}

    # Write the merged JSON file
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(merged_data, f, indent=2)

        print(f"Merge complete; {len(merged_data)} qualifying entries written to {output_file}")
        return merged_data

    except Exception as e:
        print(f"Error writing file: {e}")
        return None


#
# if __name__ == "__main__":
#     # Replace with the actual JSON file paths
#     json1 = 'example1.json'  # First JSON file
#     json2 = 'example2.json'  # Second JSON file
#     combine_json = 'merged_filtered.json'  # Output merged file
#
#     merge_and_save_filtered_data(json1, json2, combine_json)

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
                30: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/sample_combine", #corresponding to combine
                31: "/home/xzj/GNN_xzj/NET4RNT/data/rareHT",
                32: "/home/xzj/GNN_xzj/NET4RNT/data/trusthubHT2",
                33: "/home/xzj/GNN_xzj/NET4RNT/RL/data/trusthub_single/select_EFPL_IWLS",

                }
    all_verilogLib = ['input', 'and', 'isolorx', 'or', 'bufx', 'ibuffx', 'clkbufx', 'nbuffx', 'nb', 'buf', 'invx',
                      'not', 'inv_x', 'hi', 'ib', 'i', 'inv', 'dffarx', 'tlatx', 'dffnx', 'dffx', 'lsdnenx', 'lsdnx',
                      'dffcs', 'dffles', 'dffs', 'dffp', 'dffnsrx', 'dffnrx', 'sdffnsrx', 'sdfftrx', 'sdffnx',
                      'sdffnrx', 'sdffx', 'sdffs', 'dff', 'dffscs', 'dffsrx', 'sdffsrx', 'sdffascs', 'sdffarx', 'larx',
                      'aldffpp', 'dlatchn', 'sdff', 'dffass', 'sdffss', 'haddx', 'faddx', 'addhx', 'isolandx', 'nor',
                      'nori', 'xnor', 'xor', 'nnd', 'nand', 'xnr', 'aoai', 'ao33', 'aoi33', 'ao222', 'aoi222', 'ao221',
                      'aoi221', 'ao211', 'aoi211', 'ao21', 'aoi21', 'ao22', 'oa33', 'oai33', 'oa222', 'oai222', 'oa221',
                      'oai221', 'oa211', 'oai211', 'oa21', 'oai21', 'oa22', 'aoai1112', 'aoi123', 'aoi2221', 'aoi4111',
                      'oaaoi1123', 'aoai122', 'oai1112', 'oai2222', 'oai322', 'oai321', 'oai32', 'oai13', 'aoi13',
                      'aoi23', 'oai24', 'aoi42', 'aoi22', 'oai22', 'cmpr', 'dffhqx', 'dfftrx', 'dfftrxl', 'dffsx',
                      'oai31x', 'oai2bb1x', 'aoi2bb2x', 'aoi2bb1x', 'aoi31x', 'aoi32x', 'oai2bb2x', 'addfx', 'mux',
                      'mx', 'dsmxc', 'mxi']
    # nodeTestData = createTrojanNodeDataSet.gateNetlistDataset(5)
    trojan_json = {}
    index = 0
    count = 0

    template_all = []
    for root, dirs, files in os.walk(filepath[77]):  # Iterate over all subfolders and files under the folder
        # Iterate over each file
        for file in files:
            # Get the file extension
            ext = os.path.splitext(file)[1]
            # Check whether it is a Verilog program
            if ext in ['.v', '.sv']:
                # Concatenate the full file path for feat2
                path = os.path.join(root, file)
                print("------->", path)
                count += 1
                # edge_index, node_feature, edge_feature, label, level_list, indexHashGate, indexHashEdge, edge_y, liveness, gateStrList = circuitParser2(
                #     path,
                #     generate=0,
                #     sample=0)
                # gate_instanceStr = circuitParser3(path)
                # netlist2Graph(path)
                # kOrderMatrix(edge_index, len(node_feature), edge_feature, indexHashEdge, node_feature)
                # # print(edge_index)
                # print(liveness)
                # print(gateStrList)
                # for s in gateStrList:
                #     print(s)
                # print(indexHashEdge)
                # for edge in indexHashEdge:
                #     start,end = map(int, edge.split('_'))
                #     print(indexHashGate[start],label[start],indexHashGate[end],label[end])
                # print("Circuit size:", len(node_feature))
                # print("Number of Trojan nets", sum(edge_y))
                # print("Number of Trojans", sum(label))
                # print("Original levels:", level_list)
                # calculateGraphFeature(indexHashGate, edge_index)
                # for i in range(len(node_feature)):
                #     print(node_feature[i])
                # circuitParser2(path, generate=1, sample=0)
    #             template = circuitParser2(
    #                 path,
    #                 generate=0,
    #                 sample=1)
    # print(template_all)
    # print("**************************************************")
    # template_json = {}
    # for i in range(len(template_all)):
    #     print(len(template_all[i][0].split(";")), template_all[i])
    #     template_json[i] = {"trigger": template_all[i][0], "payload": template_all[i][1]}
    # with open('./final_small_rnt_template.json', 'w') as json_file:
    #     json.dump(template_json, json_file, indent=4)
    # print(len(template_all))

    # json1 = "/home/xzj/GNN_xzj/NET4RNT/Util/final_rnt_template.json"
    # json2 = "/home/xzj/GNN_xzj/NET4RNT/Util/sample_trusthub_template.json"
    # combine_json = "/home/xzj/GNN_xzj/NET4RNT/Util/combine.json"

    # json_data = filter_json_by_trigger(json1,combine_json)
    # print(json_data)
    # merge_and_save_filtered_data(json1,json2,combine_json)

    # path = "/home/xzj/TrojanScope/simulation/target/s1423.v"
    # edge_index, node_feature, edge_feature, label, pb1_edge, indexHashGate, indexHashEdge, edge_y, liveness, gateStrList = circuitParser2(
    #     path,
    #     generate=0,
    #     sample=0)
    # print(pb1_edge)


# ==================== TS_PROB_BACKEND patch (2026-11-12) ====================
import os as _os_pb

_TS_PROB_DEPTH = int(_os_pb.environ.get("TS_PROB_DEPTH", "20"))
_TS_PROB_MODE = _os_pb.environ.get("TS_PROB_BACKEND", "")


def _ts_prob_fill(nii, pb1, pb0, og, filepath):
    """Fill netlist-level pb1 / pb0 according to TS_PROB_BACKEND. When empty, behaves verbatim like the original single-pass implementation."""
    mode = _os_pb.environ.get("TS_PROB_BACKEND", "")
    if mode in ("", "S20", "S30"):
        for key, value in nii.items():
            calculateProbabilityOfEachGate(pbG_1=pb1, pbG_0=pb0, gateType=value[0],
                                           inputPort=value[1], output=value[2],
                                           node_type=nii, outputgate=og, record={})
        return

    if mode == "I":
        for key, value in nii.items():
            for o in value[2]:
                pb1.setdefault(o, 0.5)
                pb0.setdefault(o, 0.5)
        tol = float(_os_pb.environ.get("TS_PROB_TOL", "1e-9"))
        mx = int(_os_pb.environ.get("TS_PROB_MAXSWEEP", "400"))
        sw = 0
        d = 0.0
        for sw in range(mx):
            prev = dict(pb1)
            for key, value in nii.items():
                calculateProbabilityOfEachGate(pbG_1=pb1, pbG_0=pb0, gateType=value[0],
                                               inputPort=value[1], output=value[2],
                                               node_type=nii, outputgate=og, record={})
            d = max((abs(pb1.get(k, 0.5) - prev.get(k, 0.5)) for k in pb1), default=0.0)
            if d < tol:
                break
        if _os_pb.environ.get("TS_PROB_VERBOSE") == "1":
            print("[prob] I sweeps=%d delta=%.3e" % (sw + 1, d))
        return

    if mode == "M":
        import importlib.util as _ilu
        mp = _os_pb.environ.get("TS_PROB_M_BACKEND", "")
        if not mp:
            raise SystemExit("TS_PROB_BACKEND=M requires TS_PROB_M_BACKEND to point to m_backend.py")
        spec = _ilu.spec_from_file_location("_ts_mb", mp)
        mb = _ilu.module_from_spec(spec)
        spec.loader.exec_module(mb)
        inst = int(_os_pb.environ.get("TS_PROB_M_INST", "2048"))
        cyc = int(_os_pb.environ.get("TS_PROB_M_CYCLES", "512"))
        warm = int(_os_pb.environ.get("TS_PROB_M_WARM", "64"))
        pmap, _nl, _meta = mb.simulate(filepath, n_inst=inst, n_cycles=cyc, warm=warm)
        for k, v in pmap.items():
            v = 0.0 if v < 0.0 else (1.0 if v > 1.0 else float(v))
            pb1[k] = v
            pb0[k] = 1.0 - v
        for key, value in nii.items():
            for o in value[2]:
                pb1.setdefault(o, 0.5)
                pb0.setdefault(o, 0.5)
        if _os_pb.environ.get("TS_PROB_VERBOSE") == "1":
            print("[prob] M nets=%d inst=%d cycles=%d" % (len(pmap), inst, cyc))
        return

    raise ValueError("unknown TS_PROB_BACKEND=%r" % mode)
