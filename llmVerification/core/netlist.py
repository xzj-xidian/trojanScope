# -*- coding: utf-8 -*-
"""netlist.py — extract gate-instance statements and ports from netlist files (plain text, no probability propagation).

Why not circuitParser3
----------------------
circuitParser3 redoes static probability propagation, which is expensive (tens of seconds for a single aes netlist),
and throws KeyError on some TRIT netlists because of "dangling instances" (missing gate_output[name]).
However, the St and P0 it returns share the same definition as the dataset node features, and these two quantities are
already stored in the node features (x[:, -3]=p0, x[:, -2]=p1, produced by circuitParser2, exactly the same source as the stage-1 input).
St is computed per the paper's Definition 1: St = exp(-2*P0*P1), consistent with the template bg_st and with run_llm_eval / rule_post.
Therefore this module only parses "instance statements + ports"; St/P0 are computed by subgraph directly from the feature columns.

Public interface:
    nf = NetlistInfo(path)
    nf.stmt(name) / nf.kind(name) / nf.ins(name) / nf.outs(name)
"""
import hashlib
import os
import pickle
import re
import sys

from . import config as C

OUT_PORTS = {"Q", "QN", "Y", "SO", "ZN", "Z", "IQ", "CO", "COUT", "S", "SN", "OUT", "O"}

_INST_RE = re.compile(r"^\s*([A-Za-z_]\w*)\s+(\S+)\s*\((.*)\)\s*;\s*$", re.S)
_PORT_RE = re.compile(r"\.\s*([A-Za-z_]\w*)\s*\(\s*([^()]*?)\s*\)")


def _strip_comments(text):
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    text = re.sub(r"//[^\n]*", " ", text)
    return text


def _split_statements(text):
    """Split statements on ';', preserving multi-line instantiations."""
    out = []
    buf = []
    for line in text.split("\n"):
        buf.append(line)
        joined = "\n".join(buf)
        if ";" in line and joined.count("(") <= joined.count(")"):
            out.append(joined.strip())
            buf = []
    if buf:
        out.append("\n".join(buf).strip())
    return out


def parse_instances(path):
    """Return {instance name: dict(type, stmt, ins, outs, ports)}."""
    with open(path, encoding="utf-8", errors="ignore") as f:
        raw = f.read()
    text = _strip_comments(raw)
    # Strip the module header/footer to avoid treating port declarations as instances
    insts = {}
    for stmt in _split_statements(text):
        s = " ".join(stmt.split())
        if not s.endswith(";"):
            continue
        if s.startswith(("module", "endmodule", "input", "output", "wire", "assign",
                         "reg", "supply", "parameter", "`")):
            continue
        m = _INST_RE.match(s)
        if not m:
            continue
        gtype, name, body = m.group(1), m.group(2), m.group(3)
        if "(" not in body or "." not in body:
            continue
        ports = _PORT_RE.findall(body)
        if not ports:
            continue
        ins, outs = [], []
        for p, net in ports:
            net = net.strip()
            if not net:
                continue
            if p.upper() in OUT_PORTS:
                outs.append(net)
            else:
                ins.append(net)
        insts[name] = dict(type=gtype, stmt=s, ins=ins, outs=outs,
                           ports=[p for p, _ in ports])
    return insts


class NetlistInfo(object):
    """Instance information for a single netlist (with disk cache)."""

    def __init__(self, path, use_cache=True):
        self.path = path
        self.use_cache = use_cache
        self._insts = None

    def _key(self):
        st = os.stat(self.path)
        raw = "%s|%d|%d" % (os.path.abspath(self.path), int(st.st_mtime), st.st_size)
        return hashlib.md5(raw.encode("utf-8")).hexdigest()

    def _load(self):
        if self._insts is not None:
            return
        cache_dir = os.path.join(C.CACHE_DIR, "netlist_txt")
        os.makedirs(cache_dir, exist_ok=True)
        cp = os.path.join(cache_dir, self._key() + ".pkl")
        if self.use_cache and os.path.exists(cp):
            with open(cp, "rb") as f:
                self._insts = pickle.load(f)
            return
        self._insts = parse_instances(self.path)
        if self.use_cache:
            with open(cp, "wb") as f:
                pickle.dump(self._insts, f, protocol=4)

    # -- Accessors ---------------------------------------------------------
    def has(self, name):
        self._load()
        return name in self._insts

    def stmt(self, name):
        self._load()
        d = self._insts.get(name)
        return d["stmt"] if d else None

    def kind(self, name):
        self._load()
        d = self._insts.get(name)
        return d["type"] if d else None

    def ins(self, name):
        self._load()
        d = self._insts.get(name)
        return d["ins"] if d else []

    def outs(self, name):
        self._load()
        d = self._insts.get(name)
        return d["outs"] if d else []

    def n_inst(self):
        self._load()
        return len(self._insts)
