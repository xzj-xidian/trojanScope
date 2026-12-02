# -*- coding: utf-8 -*-
"""Statistics and Markdown report generation dedicated to stage1_only (completely independent of util/metrics.py).

Design constraints
------------------
1. This module **does not import util.metrics / util.decision** and does not reuse record_lines /
   table2, so as not to entangle with the existing statistics code for the paper's Table 2,
   BANDSUMMARY's five columns, and the three FPR conventions. The caller (eval/stage1_only.py)
   has already computed the masks for both conventions; here we only perform the three-level
   aggregation and formatting of "per-circuit rows -> dataset macro/pool -> overall macro/pool";
   the overall summary is split between "infected-circuit test sets" and "benign test sets"
   (author instruction, 2026-11-13).
2. The two reports are strictly separated: `record_<tag>_decide.md` uses only frozen-decision
   mask numbers, `record_<tag>_pure.md` uses only pure-model-threshold mask numbers; filenames,
   header conventions, and in-table values are never mixed.
3. Unified units: Recall / FPR / Precision / F1 / GDR are always percentages (%), time is in
   seconds; undefined values (benign circuits with no Trojan nodes) are written as `--`, never
   disguised as 0.

Input structure (constructed by eval/stage1_only.py)::

    records = [{
        "dataset": "TC_c2670",             # Dataset name (one table per value)
        "source": "data/pyg/DynamicHT_TC_c2670",
        "circuit_name": "c2670_T000.v",
        "circuit_size": 846,               # Total number of nodes
        "HT_size": 5,                      # Number of Trojan nodes
        "modes": {
            "decide": {"TP": 5, "FP": 0, "FN": 0, "TN": 841,
                       "Recall": 100.0, "FPR": 0.0, "Precision": 100.0,
                       "F1": 100.0, "hit": 1, "time_s": 0.013},
            "pure":   {...}
        }
    }, ...]

Usage::

    from eval import stage1_report
    paths = stage1_report.write_reports(records, out_dir, "record_rp_cls_s2031",
                                        meta={...}, tag="rp_cls_s2031")
"""
import datetime
import os
from collections import OrderedDict

# Per-circuit detail columns (strictly in the required order; the overall detail table
# additionally prepends a dataset column)
DETAIL_COLS = ("circuit_name", "circuit_size", "HT_size", "TP", "FP", "FN",
               "Recall", "FPR", "Precision", "F1", "time_s")
# Summary columns (two rows: macro / pool)
SUMMARY_COLS = ("Recall", "FPR", "Precision", "F1", "GDR", "avg_time(s)")
MODES = ("decide", "pure")
MODE_TITLE = {
    "decide": "Frozen decision decide()",
    "pure": "Pure model output score >= threshold",
}

# Author instruction 2026-11-13: the final "full per-circuit detail (all datasets)" is no
# longer emitted (each dataset section already lists every row; the merged table is redundant
# and mixes the infected/benign grouping conventions). The implementation is kept at the end
# of render(); set the flag below to True to restore it.
INCLUDE_FULL_DETAIL = False


# --------------------------------------------------------------------------
# Formatting helpers
# --------------------------------------------------------------------------
def _cell(text):
    """Markdown cell: escape pipes, collapse newlines."""
    return str(text).replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def _num(v, nd=2):
    return "--" if v is None else ("%.*f" % (nd, float(v)))


def _rate_cell(key, v):
    # FPR is usually very small, keep two extra decimals; other ratios two decimals; time three
    if key == "FPR":
        return _num(v, 4)
    if key == "time_s" or key == "avg_time(s)":
        return _num(v, 3)
    return _num(v, 2)


def _mean(vals):
    """Arithmetic mean of non-None values; returns None if all are None."""
    xs = [float(v) for v in vals if v is not None]
    return sum(xs) / len(xs) if xs else None


def _table(header, rows):
    out = ["| " + " | ".join(_cell(h) for h in header) + " |",
           "|" + "|".join(["---"] * len(header)) + "|"]
    out += ["| " + " | ".join(_cell(c) for c in r) + " |" for r in rows]
    return out


# --------------------------------------------------------------------------
# Three-level statistics
# --------------------------------------------------------------------------
def _dataset_groups(records):
    """Group by first-appearance order, preserving the test-set manifest order."""
    g = OrderedDict()
    for r in records:
        g.setdefault(r["dataset"], {"source": r.get("source", ""), "rows": []})["rows"].append(r)
    for v in g.values():
        v["source"] = next((r.get("source", "") for r in v["rows"] if r.get("source")),
                           v["source"])
    return g


def _summarize(rows, mode, kind):
    """rows: list of records for one dataset; kind in {macro, pool}."""
    ms = [r["modes"][mode] for r in rows]
    inf = [(r, m) for r, m in zip(rows, ms) if int(r["HT_size"]) > 0]
    times = [m.get("time_s") for m in ms]

    if kind == "pool":
        tp = sum(int(m["TP"]) for m in ms)
        fp = sum(int(m["FP"]) for m in ms)
        fn = sum(int(m["FN"]) for m in ms)
        tn = sum(int(m["TN"]) for m in ms)
        recall = 100.0 * tp / (tp + fn) if (tp + fn) else None
        prec = 100.0 * tp / (tp + fp) if (tp + fp) else None
        f1 = (2 * recall * prec / (recall + prec)) if (recall is not None and
                                                       prec is not None and
                                                       (recall + prec)) else (0.0 if (tp + fp + fn) else None)
        fpr = 100.0 * fp / (fp + tn) if (fp + tn) else None
    else:
        recall = _mean([m["Recall"] for _, m in inf])
        prec = _mean([m["Precision"] for _, m in inf])
        f1 = _mean([m["F1"] for _, m in inf])
        fpr = _mean([m["FPR"] for m in ms])

    # GDR is a graph-level quantity: the fraction of Trojan-bearing graphs with "at least one
    # true Trojan node hit"; the macro / pool rows take the same value (there is no node-level
    # pooled definition of GDR).
    hits = [m["hit"] for _, m in inf if m.get("hit") is not None]
    gdr = 100.0 * sum(hits) / len(hits) if hits else None
    return dict(n=len(rows), n_inf=len(inf), Recall=recall, FPR=fpr,
                Precision=prec, F1=f1, GDR=gdr, avg_time=_mean(times))


def overall(records, mode, kind="pool"):
    """Public API: overall macro / pool summary across all datasets (for the CLI one-line digest)."""
    return _summarize(records, mode, kind)


def overall_split(records, mode):
    """Public API: overall summary split by test-set category, for the CLI digest.

    Returns {"infected": pool summary, "benign": three FPR conventions or None,
             "n_inf_datasets": int, "n_ben_datasets": int}.
    """
    groups = _dataset_groups(records)
    inf, ben = split_dataset_groups(groups)
    inf_rows = [r for g in inf.values() for r in g["rows"]]
    ben_rows = [r for g in ben.values() for r in g["rows"]]
    return dict(infected=_summarize(inf_rows, mode, "pool") if inf_rows else None,
                benign=_benign_stats(ben_rows, mode) if ben_rows else None,
                n_inf_datasets=len(inf), n_ben_datasets=len(ben))


def _summary_row(label, s):
    return [label] + [_rate_cell(k, s[k]) for k in SUMMARY_COLS[:-1]] + \
           [_rate_cell("avg_time(s)", s["avg_time"])]


def _overall_row(dataset, n, s):
    return [dataset, n] + [_rate_cell(k, s[k]) for k in SUMMARY_COLS[:-1]] + \
           [_rate_cell("avg_time(s)", s["avg_time"])]


# --------------------------------------------------------------------------
# Infected / benign test-set grouping
# --------------------------------------------------------------------------
def _is_benign_dataset(rows):
    """All graphs in the dataset have HT_size=0 -> benign test set; otherwise infected-circuit test set."""
    return bool(rows) and all(int(r["HT_size"]) == 0 for r in rows)


def split_dataset_groups(groups):
    """Split the result of _dataset_groups() into two OrderedDicts by category."""
    inf, ben = OrderedDict(), OrderedDict()
    for ds, g in groups.items():
        (ben if _is_benign_dataset(g["rows"]) else inf)[ds] = g
    return inf, ben


def _benign_stats(rows, mode):
    """Benign test set: three FPR conventions (absolute FP count / macroFPR / pooledFPR) + timing."""
    ms = [r["modes"][mode] for r in rows]
    fp = sum(int(m["FP"]) for m in ms)
    tn = sum(int(m["TN"]) for m in ms)
    return dict(n=len(rows), FP_abs=fp,
                FPR_macro=_mean([m["FPR"] for m in ms]),
                FPR_pool=(100.0 * fp / (fp + tn) if (fp + tn) else None),
                avg_time=_mean([m.get("time_s") for m in ms]))


BENIGN_COLS = ("FP_abs", "FPR_macro(%)", "FPR_pool(%)", "avg_time(s)")


def _benign_row(label, s):
    return [label, s["n"], s["FP_abs"], _rate_cell("FPR", s["FPR_macro"]),
            _rate_cell("FPR", s["FPR_pool"]),
            _rate_cell("avg_time(s)", s["avg_time"])]


# --------------------------------------------------------------------------
# Report body
# --------------------------------------------------------------------------
def _header(meta, mode, n_ds, n_graph):
    L = []
    L.append("# Stage-1 Per-Circuit Test Results — `%s` — %s" % (meta.get("tag", "stage1"), mode))
    L.append("")
    L.append("- **Convention**: `%s` — %s" % (mode, MODE_TITLE[mode]))
    if mode == "decide":
        d = meta.get("decision") or {}
        L.append("- **Frozen decision**: M1=%s M2=%s rho=%s kmin=%s T=%s%s"
                 % (d.get("M1"), d.get("M2"), d.get("rho"), d.get("kmin"), d.get("T"),
                    " (paper default)" if meta.get("decision_is_default", True) else
                    " (overridden: diagnostic only, not publishable)"))
    else:
        L.append("- **Pure-model threshold**: score >= %s (no decide, no cluster filtering, no LLM)"
                 % meta.get("pure_threshold", 0.99))
    if meta.get("model_name"):
        L.append("- **Model (this run's SOTA convention)**: `%s` (overridden at runtime by "
                 "`--model`, config/sota.yaml unchanged)" % meta["model_name"])
    L.append("- **Weights**: `%s`" % meta.get("ckpt", "(not provided)"))
    a = meta.get("arch") or {}
    L.append("- **Architecture**: hidden=%s layer=%s ffn=%s beta=%s device=%s"
             % (a.get("hidden"), a.get("layer_num"), a.get("ffn"),
                a.get("force_beta"), meta.get("device", "auto")))
    L.append("- **Test data**: %d datasets / %d graphs; source mode `%s`"
             % (n_ds, n_graph, meta.get("source_mode", "-")))
    L.append("- **Generated at**: %s" % meta.get("generated_at", ""))
    L.append("- **Units**: Recall / FPR / Precision / F1 / GDR are all percentages (%); time is in seconds.")
    L.append("")
    L.append("> This report covers only the `%s` decision convention; see the corresponding file "
             "in the same directory for the other convention; the two files are strictly "
             "separated and values must not be cross-referenced." % mode)
    L.append("> Per-circuit `circuit_size` = total node count, `HT_size` = Trojan node count; "
             "`--` means the circuit has no Trojan nodes and Recall/Precision/F1/GDR are undefined.")
    L.append("> `time_s` = per-circuit forward time + decision and statistics time for that "
             "convention; the dataset summary's `avg_time(s)` is the arithmetic mean of per-circuit "
             "times within that dataset (not pooled).")
    L.append("> `macro` = graph-equal-weight average (Recall/Precision/F1/GDR averaged only over "
             "Trojan-bearing graphs, FPR over all graphs); `pool` = accumulate TP/FP/FN/TN across "
             "graphs, then compute ratios; GDR is a graph-level quantity and takes the same value "
             "in both rows.")
    L.append("> **Convention note (do not mix with the paper's Table 2)**: this report is computed "
             "independently by `eval/stage1_report.py` and does not reuse `util/metrics.py`. Here "
             "`F1 = 2*R*P/(R+P)`, not Table 2's `TriF1` (mean of per-circuit F1 within each of three "
             "families, then equal-weight average over families); the denominator of `GDR` is the "
             "number of Trojan-bearing graphs, while the official `GDR_graph` uses all infected-set "
             "circuits (including a few Trojan-free `TjFree` graphs), so the two differ by about 0.5 "
             "points. Only Table C's `FPR_macro / FPR_pool / FP_abs` are synonymous with the official "
             "three FPR conventions.")
    L.append("")
    return L


def _detail_rows(rows, mode, with_dataset=False):
    out = []
    for r in rows:
        m = r["modes"][mode]
        cells = ([_cell(r["dataset"])] if with_dataset else []) + [
            _cell(r["circuit_name"]), r["circuit_size"], r["HT_size"],
            m["TP"], m["FP"], m["FN"],
            _rate_cell("Recall", m["Recall"]),
            _rate_cell("FPR", m["FPR"]),
            _rate_cell("Precision", m["Precision"]),
            _rate_cell("F1", m["F1"]),
            _rate_cell("time_s", m["time_s"]),
        ]
        out.append(cells)
    return out


def render(records, meta, mode, tag):
    """Return the Markdown text for a single convention (no disk write, for easy testing)."""
    groups = _dataset_groups(records)
    L = _header(meta, mode, len(groups), len(records))
    sums = OrderedDict()

    # ---- Per dataset: per-circuit table + macro/pool summary ----
    for i, (ds, g) in enumerate(groups.items(), 1):
        rows = g["rows"]
        s_macro = _summarize(rows, mode, "macro")
        s_pool = _summarize(rows, mode, "pool")
        sums[ds] = dict(macro=s_macro, pool=s_pool, n=len(rows))
        is_ben = _is_benign_dataset(rows)
        kind = "benign test set" if is_ben else "infected-circuit test set"
        L.append("## %d. Dataset `%s` (%s)" % (i, ds, kind))
        L.append("")
        L.append("- Source: `%s`  ·  Graphs: %d (Trojan-bearing %d / Trojan-free %d)"
                 % (g["source"] or "-", s_macro["n"], s_macro["n_inf"],
                    s_macro["n"] - s_macro["n_inf"]))
        L.append("")
        L.append("### Per-Circuit Details")
        L.append("")
        L += _table(list(DETAIL_COLS), _detail_rows(rows, mode))
        L.append("")
        L.append("### Dataset Summary")
        L.append("")
        L += _table(["Convention"] + list(SUMMARY_COLS),
                    [_summary_row("macro", s_macro), _summary_row("pool", s_pool)])
        L.append("")
        if is_ben:
            L.append("> This dataset has no Trojan nodes, so Recall / Precision / F1 / GDR are "
                     "undefined; false positives are given separately under the three FPR "
                     "conventions in 'Overall Summary - Table C'.")
            L.append("")
        L.append("---")
        L.append("")

    # ---- Overall summary: infected test sets (Tables A/B) and benign test sets (Table C)
    #      strictly separated ----
    inf_groups, ben_groups = split_dataset_groups(groups)
    inf_records = [r for g in inf_groups.values() for r in g["rows"]]
    ben_records = [r for g in ben_groups.values() for r in g["rows"]]
    inf_sums = OrderedDict((ds, sums[ds]) for ds in inf_groups)

    L.append("## Overall Summary")
    L.append("")
    L.append("> Infected-circuit test sets and benign test sets are **counted separately**: Tables "
             "A / B contain only infected test sets, and benign-set false positives are listed "
             "separately in Table C; the two kinds of numbers are neither pooled nor averaged "
             "together.")
    L.append("")

    for kind, title, tail in (
        ("macro", "Table A: Infected-Circuit Test Sets — per-dataset macro average summary",
         "**AVERAGE (infected dataset macro)**"),
        ("pool", "Table B: Infected-Circuit Test Sets — per-dataset pool summary",
         "**TOTAL (infected graphs pooled)**"),
    ):
        L.append("### %s" % title)
        L.append("")
        body = [_overall_row(ds, v["n"], v[kind]) for ds, v in inf_sums.items()]
        if kind == "macro":
            avg = {k: _mean([v[kind][k] for v in inf_sums.values()])
                   for k in SUMMARY_COLS[:-1]}
            avg["avg_time"] = _mean([v[kind]["avg_time"] for v in inf_sums.values()])
            body.append(_overall_row(tail, len(inf_records), avg))
        else:
            body.append(_overall_row(tail, len(inf_records),
                                     _summarize(inf_records, mode, "pool")))
        L += _table(["dataset", "n_graphs"] + list(SUMMARY_COLS), body)
        L.append("")

    L.append("### Table C: Benign Test Sets — False-Positive Summary (Three FPR Conventions)")
    L.append("")
    if ben_groups:
        body = [_benign_row(ds, _benign_stats(g["rows"], mode))
                for ds, g in ben_groups.items()]
        body.append(_benign_row("**TOTAL (benign)**",
                                _benign_stats(ben_records, mode)))
        L += _table(["dataset", "n_graphs"] + list(BENIGN_COLS), body)
    else:
        L.append("(This test batch contains no separate benign test dataset.)")
    L.append("")
    L.append("> The last row of Table A = equal-weight average of the macro rows across infected "
             "datasets (datasets equally weighted, not graphs); the last row of Table B = ratios "
             "after pooling all infected-test-set graphs across datasets; Table C gives the "
             "absolute `FP` count, `FPR_macro` (graph-equal-weight), and `FPR_pool` (cumulative "
             "FP/(FP+TN)); the three cannot replace one another.")
    L.append("")

    # ---- Full per-circuit detail --------------------------------------------------
    # Author instruction 2026-11-13: not emitted by default. Each dataset section already
    # lists all circuits, and the merged table mixes with the "infected / benign separated"
    # summary convention and is redundant. The implementation is kept for restoration: set
    # INCLUDE_FULL_DETAIL to True at the top of the module to regenerate this section.
    if INCLUDE_FULL_DETAIL:
        L.append("### Full Per-Circuit Detail (all datasets, %d rows)" % len(records))
        L.append("")
        L.append("> Row-by-row identical to the per-dataset tables above, merged into one table "
                 "for easier filtering/sorting; this table also covers only the `%s` "
                 "convention." % mode)
        L.append("")
        L += _table(["dataset"] + list(DETAIL_COLS), _detail_rows(records, mode, True))
        L.append("")
    return "\n".join(L) + "\n"


def write_reports(records, out_dir, name, meta, tag=""):
    """Write two Markdown files; return {mode: absolute path}.

    ``name`` is the filename prefix (e.g. ``record_rp_cls_s2031``); a trailing ``_decide`` /
    ``_pure`` is stripped automatically to avoid a duplicated suffix.
    """
    os.makedirs(out_dir, exist_ok=True)
    prefix = str(name)
    for suf in ("_decide", "_pure"):
        if prefix.endswith(suf):
            prefix = prefix[:-len(suf)]
    meta = dict(meta or {})
    meta.setdefault("tag", tag or prefix)
    meta.setdefault("generated_at",
                    datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    out = {}
    for mode in MODES:
        p = os.path.join(out_dir, "%s_%s.md" % (prefix, mode))
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(render(records, meta, mode, meta["tag"]))
        out[mode] = os.path.abspath(p)
    return out
