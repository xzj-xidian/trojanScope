# -*- coding: utf-8 -*-
"""Metric statistics: paper Table II / BANDSUMMARY five columns / FPR three conventions / record per-graph rows.

The conventions are verbatim consistent with _band_summary.py, _stband_fpr3.py, and _stband_diag.py;
the four metric families are centralized here and reused by training, inference, LLM correction, and ablations.
"""
import os
from collections import defaultdict

import numpy as np

from . import paths


def counts(m, y):
    return (int((m & (y == 1)).sum()), int((m & (y == 0)).sum()),
            int((~m & (y == 1)).sum()), int((~m & (y == 0)).sum()))


def prf(tp, fp, fn):
    r = 100.0 * tp / (tp + fn) if (tp + fn) else 0.0
    p = 100.0 * tp / (tp + fp) if (tp + fp) else 0.0
    return r, p, (2 * r * p / (r + p) if (r + p) else 0.0)


def aggregate(rows, key="mask"):
    tp = sum(x["tp_" + key] for x in rows)
    fp = sum(x["fp_" + key] for x in rows)
    fn = sum(x["fn_" + key] for x in rows)
    tn = sum(x["tn_" + key] for x in rows)
    r, p, f1 = prf(tp, fp, fn)
    return dict(n=len(rows), tp=tp, fp=fp, fn=fn, tn=tn,
                fpr=100.0 * fp / (fp + tn) if (fp + tn) else 0.0,
                r=r, p=p, f1=f1,
                gdr=100.0 * sum(x["hit_" + key] for x in rows) / len(rows) if rows else 0.0)


def build_rows(graphs, cfg, masks_fn, mode_key="mask"):
    """Compute the decision mask and per-graph counts for each graph, returning a dict grouped by circuit name."""
    per = defaultdict(list)
    for g in graphs:
        m, b = masks_fn(g)
        tp, fp, fn, tn = counts(m, g["y"])
        r, p, f1 = prf(tp, fp, fn)
        per[g["name"]].append(dict(
            name=g["name"], rel=g["rel"], fn=g["fn"], npz=g["npz"],
            n_nodes=int(g["y"].size), n_pos=int((g["y"] == 1).sum()),
            mask=m, b=b,
            **{"tp_" + mode_key: tp, "fp_" + mode_key: fp,
               "fn_" + mode_key: fn, "tn_" + mode_key: tn,
               "r_" + mode_key: r, "p_" + mode_key: p, "f1_" + mode_key: f1,
               "hit_" + mode_key: int(tp > 0)},
        ))
    return per


def crosscheck(per, cfg, key="mask"):
    """BANDSUMMARY five columns + FPR three conventions (macro by fname / by graph / pooled + FP)."""
    ds = cfg["dataset"]
    benign_names = ds.get("benign_names", ["EFPL_dc", "ISCAS_IWLS_dc"])
    fams = ds.get("families", ["TC", "TS", "Att"])
    order = ds.get("table2_order", [])
    ben = [x for n in benign_names for x in per.get(n, [])]
    by_fn = defaultdict(lambda: [0, 0])
    per_graph_rate = []
    for x in ben:
        by_fn[x["fn"]][0] += x["fp_" + key]
        by_fn[x["fn"]][1] += x["n_nodes"]
        per_graph_rate.append(100.0 * x["fp_" + key] / max(x["n_nodes"], 1))
    rates = [100.0 * hit / tot if tot else 0.0 for hit, tot in by_fn.values()]
    fp_abs = int(sum(x["fp_" + key] for x in ben))
    tot_abs = int(sum(x["n_nodes"] for x in ben))
    fps = sorted((x["fp_" + key] for x in ben), reverse=True)

    famrows = defaultdict(list)
    inf_rows = []
    for _, cname in order:
        rs = per.get(cname, [])
        a = aggregate(rs, key)
        famrows[cname.split("_")[0]].append((a["r"], a["p"], a["f1"]))
        inf_rows += rs
    allr = float(np.mean([np.mean([v[0] for v in famrows[f]]) for f in fams]))
    allp_macro_fam = float(np.mean([np.mean([v[1] for v in famrows[f]]) for f in fams]))
    allp_macro_circ = float(np.mean([v[1] for f in famrows for v in famrows[f]]))
    tri = float(np.mean([np.mean([v[2] for v in famrows[f]]) for f in fams]))
    TP = sum(x["tp_" + key] for x in inf_rows)
    FP = sum(x["fp_" + key] for x in inf_rows)
    FN = sum(x["fn_" + key] for x in inf_rows)
    return dict(
        meanFPR_macro_by_fname=float(np.mean(rates)) if rates else 0.0,
        meanFPR_macro_by_graph=float(np.mean(per_graph_rate)) if per_graph_rate else 0.0,
        maxFPR=max(rates) if rates else 0.0,
        pooledFPR=100.0 * fp_abs / tot_abs if tot_abs else 0.0,
        FP_abs_benign=fp_abs, benign_nodes=tot_abs,
        zeroFP_graphs=sum(1 for v in fps if v == 0),
        top1_share=100.0 * fps[0] / fp_abs if fp_abs else 0.0,
        top5_share=100.0 * sum(fps[:5]) / fp_abs if fp_abs else 0.0,
        allR=allr,
        allP=100.0 * TP / max(TP + FP, 1),          # pooled P (pixel-level pooling over all infected graphs)
        allP_macro_fam=allp_macro_fam,              # macro P (mean of the per-family averages of circuit P)
        allP_macro_circuit=allp_macro_circ,         # macro P (arithmetic mean of P over the 17 circuits)
        pooledR=100.0 * TP / max(TP + FN, 1),       # pooled R (contrasted with the macro convention of allR)
        TriF1=tri,
        GDR_graph=100.0 * sum(x["hit_" + key] for x in inf_rows) / len(inf_rows)
        if inf_rows else 0.0,
        TP_infected=TP, FP_infected=FP, FN_infected=FN,
    )


def brief(cc):
    """One-line summary: FPR three conventions + macro and pooled conventions for R/P + TriF1/GDR."""
    return ("macroFPR=%.5f pooledFPR=%.5f FP=%d | "
            "R(macro)=%.2f R(pool)=%.2f | P(macro_circ)=%.2f P(macro_fam)=%.2f "
            "P(pool)=%.2f | TriF1=%.2f GDR=%.2f"
            % (cc["meanFPR_macro_by_fname"], cc["pooledFPR"], cc["FP_abs_benign"],
               cc["allR"], cc["pooledR"], cc["allP_macro_circuit"],
               cc["allP_macro_fam"], cc["allP"], cc["TriF1"], cc["GDR_graph"]))


def table2(per, cfg, key="mask"):
    """Paper Table II: 17 rows + Average + benign rows; return (lines, averages, benign_tuple)."""
    ds = cfg["dataset"]
    order = ds.get("table2_order", [])
    benign_names = ds.get("benign_names", ["EFPL_dc", "ISCAS_IWLS_dc"])
    lines = ["| Benchmark | FPR(%) | R(%) | P(%) | F1(%) | GDR(%) |",
             "|---|---|---|---|---|---|",
             "| *Infected Datasets (Gate-level RNT Localization)* | | | | | |"]
    vals, last = [], None
    for disp, cname in order:
        a = aggregate(per.get(cname, []), key)
        vals.append(a)
        fam = ("TRIT-TC" if disp.startswith("TRIT-TC") else
               "TRIT-TS" if disp.startswith("TRIT-TS") else "Attrition")
        if fam != last:
            lines.append("| **%s** | | | | | |" % fam)
            last = fam
        lines.append("| %s | %.3f | %.2f | %.2f | %.2f | %.2f |"
                     % (disp, a["fpr"], a["r"], a["p"], a["f1"], a["gdr"]))
    m = {k: float(np.mean([a[k] for a in vals])) for k in ("fpr", "r", "p", "f1", "gdr")}
    ben = [x for n in benign_names for x in per.get(n, [])]
    ba = aggregate(ben, key)
    bgdr = 100.0 * sum(1 for x in ben if x["fp_" + key] == 0) / len(ben) if ben else 0.0
    lines.append("| **Average** | **%.3f** | **%.2f** | **%.2f** | **%.2f** | **%.2f** |"
                 % (m["fpr"], m["r"], m["p"], m["f1"], m["gdr"]))
    lines.append("| *Benign Datasets (Circuit-level GDR)* | | | | | |")
    lines.append("| EPFL & IWLS (%d) | %.3f | -- | -- | -- | %.2f |"
                 % (len(ben), ba["fpr"], bgdr))
    lines += ["", "> FPR = pooled FP/(FP+TN) over all graphs of the circuit; R/P/F1 pooled over all nodes of the circuit;",
              "> GDR = fraction of graphs hitting at least 1 real Trojan node (benign row = fraction of zero-false-alarm graphs).",
              "> FPR must be reported together with macroFPR + pooledFPR + the absolute FP count."]
    return lines, m, (ba["fpr"], bgdr, len(ben))


def record_lines(per, cfg, key="mask", title=""):
    """Per-graph record rows (replicating CAGNet_Trainer.py's row format + standard metric tail fields)."""
    ds = cfg["dataset"]
    out = ["=" * 78, "Per-circuit test record -- bestloss checkpoint after training, single test run",
           "Convention = %s" % title, "=" * 78, ""]
    for disp, cname in ds.get("table2_order", []):
        rs = per.get(cname, [])
        if not rs:
            continue
        a = aggregate(rs, key)
        out.append("===============")
        out.append("[Dataset] %s  (%s)   #graphs=%d" % (disp, cname, a["n"]))
        for x in rs:
            m = x["mask"]
            N, P = x["n_nodes"], x["n_pos"]
            tp, fp, fn, tn = (x["tp_" + key], x["fp_" + key],
                              x["fn_" + key], x["tn_" + key])
            forecast = int(m.sum())
            sfpr = 100.0 * fp / (fp + tn) if (fp + tn) else 0.0
            r, p, f1 = (x["r_" + key], x["p_" + key], x["f1_" + key])
            if P > 0:
                line = ("%s:#nodes:%d,#Trojan nodes:%d,#Trojan detected:%d,detection rate:%.4f, "
                        "#missed:%d,miss rate:%.4f,#false alarms:%d,false alarm rate:%s,"
                        "predicted probability:%s,prediction error:%s"
                        % (x["rel"], N, P, forecast, tp / N, fn, fn / P, fp,
                           str(fp / N), str(forecast / N), str(fp / (forecast + 1))))
                extra = ",FPR:%.6f,R:%.4f,P:%.4f,F1:%.4f,TP:%d,FP:%d,FN:%d,b:%d" % (
                    sfpr, r, p, f1, tp, fp, fn, x["b"])
            else:
                line = ("%s:#nodes:%d,#nodes falsely detected as Trojan circuits:%d,benign circuit false detection rate:%.4f"
                        % (x["rel"], N, fp, fp / N))
                extra = ",FPR:%.6f,R:--,P:--,F1:--,TP:0,FP:%d,FN:0,b:%d" % (sfpr, fp, x["b"])
            out.append(line + extra)
        out.append("[Dataset summary] name=%s #graphs=%d FPR=%.5f R=%.2f P=%.2f F1=%.2f "
                   "GDR=%.2f TP=%d FP=%d FN=%d"
                   % (cname, a["n"], a["fpr"], a["r"], a["p"], a["f1"], a["gdr"],
                      a["tp"], a["fp"], a["fn"]))
        out.append("")
    for n in ds.get("benign_names", []):
        rs = per.get(n, [])
        if not rs:
            continue
        a = aggregate(rs, key)
        out.append("===============")
        out.append("[Dataset] %s  (benign)   #graphs=%d" % (n, a["n"]))
        out.append("[Dataset summary] pooledFPR=%.5f zero-false-alarm graphs=%d"
                   % (a["fpr"], sum(1 for x in rs if x["fp_" + key] == 0)))
        out.append("")
    return out


def write_report(out_dir, per, cfg, key="mask", title="", prefix="result"):
    """Write record / Table II / metric JSON in one pass, shared by training and the full pipeline."""
    import json
    p = paths.ensure(out_dir)
    cc = crosscheck(per, cfg, key)
    t2, avg, ben = table2(per, cfg, key)
    with open(os.path.join(p, prefix + "_record.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(record_lines(per, cfg, key, title)) + "\n")
    with open(os.path.join(p, prefix + "_table2.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(["### %s" % title, ""] + t2) + "\n")
    doc = dict(title=title, crosscheck=cc, table2_average=avg,
               table2_benign=dict(zip(("fpr", "gdr", "n"), ben)))
    with open(os.path.join(p, prefix + "_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
    return doc
