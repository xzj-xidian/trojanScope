# -*- coding: utf-8 -*-
"""parse.py — parse gate-level verdicts returned by open-source models.

The output format of the paper prompt is:
    { Gate_i: { "verified_label":"0" or "1"， "reasoning_summary": "......" }, ...... }
This is not valid JSON by itself (unquoted keys, full-width commas), and open-source models additionally include markdown code blocks,
natural-language preambles, and thinking sections. Therefore three levels of fallback are used:
  1) extract the outermost {...}, normalize full-width to half-width characters, then json.loads;
  2) if that fails, extract (Gate_x, verified_label) pairs one by one with a regex;
  3) if that fails too, fall back to the loose rule of "Gate_x + 0/1 on the same line", recording parse_mode for statistics.
"""
import json
import re

_FW = {"，": ",", "：": ":", "“": "\"", "”": "\"", "；": ";", "　": " ",
       "（": "(", "）": ")", "｛": "{", "｝": "}", "＝": "="}

_GATE_RE = re.compile(r"(Gate_\d+)")
_LABEL_RE = re.compile(r"verified_label\"?\s*[:=]\s*\"?([01])")
_VERDICT_RE = re.compile(r"verdict\"?\s*[:=]\s*\"?(trojan|normal|rnt|benign|1|0)", re.I)


def _normalize(text):
    t = text
    # Remove the reasoning section (some models put their thought process into response as well)
    t = re.sub(r"<\|?think\|?>.*?<\|?/think\|?>", " ", t, flags=re.S | re.I)
    for k, v in _FW.items():
        t = t.replace(k, v)
    return t


def _strip_fences(text):
    m = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.S)
    return m.group(1).strip() if m else text


def _outermost_json(text):
    i = text.find("{")
    if i < 0:
        return None
    depth = 0
    in_str = False
    esc = False
    for j in range(i, len(text)):
        ch = text[j]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == "\"":
                in_str = False
            continue
        if ch == "\"":
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[i:j + 1]
    return None


def parse_verdicts(text):
    """Return (verdicts, info).

    verdicts: {gate_name: 0/1}
    info:     dict(parse_mode, n_pairs, n_label_hits, raw_len)
    """
    info = {"parse_mode": "none", "n_pairs": 0, "n_label_hits": 0, "raw_len": len(text or "")}
    if not text:
        return {}, info

    t = _strip_fences(_normalize(text))

    # ---- 1) Valid JSON (including the analysis list format) ----
    blk = _outermost_json(t)
    if blk:
        try:
            obj = json.loads(blk)
            v = _from_json_obj(obj)
            if v:
                info["parse_mode"] = "json"
                info["n_pairs"] = len(v)
                return v, info
        except Exception:
            # Unquoted keys: add quotes to Gate_x: and retry
            try:
                patched = re.sub(r'(?<!")\b(Gate_\d+)\b(?!\s*\")\s*:', r'"\1":', blk)
                obj = json.loads(patched)
                v = _from_json_obj(obj)
                if v:
                    info["parse_mode"] = "json_patched"
                    info["n_pairs"] = len(v)
                    return v, info
            except Exception:
                pass

    # ---- 2) Extract pairs one by one with a regex ----
    v = {}
    hits = 0
    for m in _GATE_RE.finditer(t):
        gate = m.group(1)
        window = t[m.end():m.end() + 260]
        lm = _LABEL_RE.search(window)
        if lm is None:
            vm = _VERDICT_RE.search(window)
            if vm is None:
                continue
            hits += 1
            lab = vm.group(1).lower()
            v[gate] = 1 if lab in ("trojan", "rnt", "1") else 0
        else:
            hits += 1
            v[gate] = int(lm.group(1))
    info["n_label_hits"] = hits
    if v:
        info["parse_mode"] = "regex"
        info["n_pairs"] = len(v)
    return v, info


def _from_json_obj(obj):
    """Compatible with three structures: {Gate_x:{...}} / {"analysis":[{gate_name,verdict}]} / {Gate_x:0}"""
    v = {}
    if not isinstance(obj, dict):
        return v
    if isinstance(obj.get("analysis"), list):
        for it in obj["analysis"]:
            if not isinstance(it, dict):
                continue
            name = it.get("gate_name") or it.get("node") or it.get("gate")
            verdict = it.get("verdict", it.get("verified_label", it.get("label")))
            if name is None or verdict is None:
                continue
            v[str(name)] = _as_label(verdict)
        return v
    for k, val in obj.items():
        if not re.match(r"^Gate_\d+$", str(k)):
            continue
        if isinstance(val, dict):
            lab = val.get("verified_label", val.get("verdict", val.get("label")))
            if lab is None:
                continue
            v[str(k)] = _as_label(lab)
        else:
            v[str(k)] = _as_label(val)
    return v


def _as_label(x):
    s = str(x).strip().lower()
    if s in ("1", "trojan", "rnt", "true", "yes"):
        return 1
    if s in ("0", "normal", "benign", "false", "no"):
        return 0
    try:
        return 1 if float(s) >= 0.5 else 0
    except Exception:
        return 0


def extract_reasons(text, max_chars=400):
    """Best-effort extraction of each gate's reasoning (for failure-case analysis); returns an empty dict on failure."""
    t = _strip_fences(_normalize(text))
    out = {}
    for m in re.finditer(r"(Gate_\d+)\s*[:=]?\s*\{([^{}]*)\}", t):
        gate, body = m.group(1), m.group(2)
        rm = re.search(r"reasoning_summary\"?\s*[:=]\s*\"([^\"]{0,%d})" % max_chars, body)
        if rm:
            out[gate] = rm.group(1)
    return out
