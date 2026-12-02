# -*- coding: utf-8 -*-
"""report.py — **unified structured report template v1.0** (mandatory for every experiment from 2026-11-14).

Author's requirements (must be satisfied by this and all subsequent LLM correction experiments):
  1. Report **before / after correction** metrics and changes **per dataset**, by model x prompt type;
  2. The frequency with which the LLM flips correct labels to wrong ones, with explicit **total / denominator / ratio**;
  3. Count pos->neg and neg->pos separately by **benchmark family**, marking in each the number of
     "correct labels flipped wrong";
  4. All results can be split and aggregated by model / prompt type / dataset / benchmark family;
  5. Cover all test-set circuits and retain **ground truth / Stage-1 label / LLM-corrected label**
     at three levels, so the statistical protocol can be checked node by node.

Fixed template outputs (results/<tag>/_UNIFIED/):
  report.md              human-readable, fixed 8 sections
  report.json            machine-readable full four-dimensional summary
  runs.json              experiment-spec fingerprint + 2x2 execution status matrix
  overall.csv            overall per group (macro average) before/after/change
  by_dataset.csv         per group x each dataset (legacy DID)
  by_family.csv          per group x each benchmark family
  flip_quadrant.csv      pos->neg / neg->pos four quadrants x family / dataset
  wrong_flip_rate.csv    frequency of correct labels flipped wrong (total/denominator/ratio), splittable four ways
  labels_index.csv       full test set x per-group three-level label summary
  labels_<m>__<k>.npz    per-node y / p / l three-level labels (all 1428)

Call sites: mandatorily refreshed at the end of scoring.finalize(); refreshed once more at the end of experiment.run();
can also be run standalone with ``python -m llmVerification.pipeline report --tag <tag>``.
"""
import csv
import json
import os
import time
from collections import defaultdict

import numpy as np

from llmVerification.core import metrics as MET
from . import config as C
from . import experiment as EXP
from . import fullscope as FS

TEMPLATE_VERSION = EXP.REPORT_TEMPLATE_VERSION
KEYS = ("TPR", "Precision", "F1", "FPR", "GDR")
FLIP_KEYS = ("n_flip", "n_pos2neg", "n_neg2pos",
             "correct_pos2neg", "wrong_pos2neg",
             "correct_neg2pos", "wrong_neg2pos",
             "n_flip_on_cand", "n_flip_on_added")

CSV_FILES = ("overall.csv", "by_dataset.csv", "by_family.csv",
             "flip_quadrant.csv", "wrong_flip_rate.csv", "labels_index.csv",
             "fullscope_overall.csv", "fullscope_by_dataset.csv",
             "fullscope_by_family.csv")


def _verify_labels_from_arrays(out, overall, label_rows):
    """Recompute "total / denominator / flips" node by node from the persisted three-level labels and compare with the summary numbers.

    This is the automatic implementation of the author's "retain three-level labels to verify the statistical protocol":
    the report must include label_check.json and all groups must PASS, otherwise it is not a valid unified report.
    """
    checks = []
    for key in sorted(overall):
        m, k = key
        f = os.path.join(out, "labels_%s__%s.npz" % (C.model_dir(m), k))
        if not os.path.isfile(f):
            checks.append(dict(model=m, prompt_mode=k, ok=False,
                               reason="missing label arrays"))
            continue
        z = np.load(f)
        rows = [r for r in label_rows
                if r["model"] == m and r["prompt_mode"] == k
                and int(r["llm_invoked"]) == 1]
        wrong = nc = p2n = n2p = 0
        for r in rows:
            i = "%04d" % int(r["id"])
            y, p, l = z["y" + i], z["p" + i], z["l" + i]
            correct = (p == y)
            wrong += int((correct & (l != y)).sum())
            nc += int(correct.sum())
            p2n += int(((p == 1) & (l == 0)).sum())
            n2p += int(((p == 0) & (l == 1)).sum())
        rep = overall[key]
        flips_reported = sum(int(r["n_flip"]) for r in rows)
        checks.append(dict(
            model=m, prompt_mode=k, n_circuits=len(rows),
            wrong_flip_total_recalc=wrong, wrong_flip_total_report=rep["wrong_flip_total"],
            n_correct_stage1_recalc=nc,
            n_correct_stage1_report=rep["n_correct_stage1_labels"],
            pos2neg_recalc=p2n, neg2pos_recalc=n2p,
            n_flip_recalc=p2n + n2p, n_flip_report=flips_reported,
            ok=(wrong == int(rep["wrong_flip_total"])
                and nc == int(rep["n_correct_stage1_labels"])
                and p2n + n2p == flips_reported)))
    return dict(all_pass=all(c["ok"] for c in checks),  # empty set = no completed groups yet
                n_checked=len(checks), checks=checks)


def _num(x, nd=4):
    """NaN/None -> empty string; otherwise keep nd decimal places."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return ""
    if v != v:
        return ""
    return round(v, nd)


def _pct(x):
    return _num(None if x is None else 100.0 * float(x))


def _dpp(a, b):
    """Before/after difference in percentage points; left blank if either is NaN, so 'nan' is never written."""
    try:
        return _num(100.0 * (float(b) - float(a)))
    except (TypeError, ValueError):
        return ""


def _read_json(path, default=None):
    if not os.path.isfile(path):
        return default
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _read_circuits(path):
    rows = []
    with open(path, encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            r["id"] = int(r["id"])
            r["did"] = int(r["did"])
            r["n_nodes"] = int(r["n_nodes"])
            r["n_pos"] = int(r["n_pos"])
            r["n_candidates"] = int(r["n_candidates"])
            r["has_candidate"] = int(r["has_candidate"])
            rows.append(r)
    return rows


def _write_csv(path, columns, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def _sum_flips(rows):
    out = {k: sum(int(r.get(k, 0) or 0) for r in rows) for k in FLIP_KEYS}
    out["tp_gnn"] = sum(int(r.get("tp_gnn", 0) or 0) for r in rows)
    out["tn_gnn"] = sum(int(r.get("tn_gnn", 0) or 0) for r in rows)
    out["n_nodes"] = sum(int(r.get("n_nodes", 0) or 0) for r in rows)
    return out


def _cell(rows, label):
    """Aggregate a group of per-circuit records into one "before/after/change + flips" cell."""
    before = MET.aggregate_family([r["gnn_metrics"] for r in rows])
    after = MET.aggregate_family([r["llm_metrics"] for r in rows])
    f = _sum_flips(rows)
    n_correct_s1 = f["tp_gnn"] + f["tn_gnn"]
    wrong = f["wrong_pos2neg"] + f["wrong_neg2pos"]
    cell = dict(label)
    cell["n_circuits"] = len(rows)
    for k in KEYS:
        cell[k + "_before"] = _pct(before.get(k))
        cell[k + "_after"] = _pct(after.get(k))
        cell[k + "_delta_pp"] = _dpp(before.get(k), after.get(k))
    for k in ("TP", "FP", "FN", "POS"):
        cell[k + "_before"] = int(before.get(k, 0))
        cell[k + "_after"] = int(after.get(k, 0))
    cell.update({k: int(v) for k, v in f.items()})
    cell["n_correct_stage1_labels"] = n_correct_s1
    cell["wrong_flip_total"] = wrong
    cell["wrong_flip_rate"] = _num(wrong / n_correct_s1 if n_correct_s1 else "", 8)
    cell["wrong_flip_rate_pct"] = _pct(wrong / n_correct_s1 if n_correct_s1 else "")
    cell["wrong_flip_per_1k_nodes"] = _num(
        1000.0 * wrong / f["n_nodes"] if f["n_nodes"] else "", 6)
    cell["correct_flip_total"] = f["correct_pos2neg"] + f["correct_neg2pos"]
    return cell


def _overwrite_cell(cell, fsr):
    """Override the diagnostic metrics with fullscope's full-set metrics; flip statistics still come from records."""
    cell["subset"] = fsr["subset"]
    cell["n_circuits_full"] = fsr["s1_n_graph"]
    cell["n_invoked"] = ""  # per-dataset invocation counts are given by fullscope_by_dataset
    for k in KEYS:
        kk = {"TPR": "R", "Precision": "P"}.get(k, k)
        cell[k + "_before"] = _pct(fsr["s1_" + kk])
        cell[k + "_after"] = _pct(fsr["s2_" + kk])
        cell[k + "_delta_pp"] = _dpp(fsr["s1_" + kk], fsr["s2_" + kk])
    for k in ("TP", "FP", "FN", "POS"):
        cell[k + "_before"] = int(fsr["s1_" + k] or 0)
        cell[k + "_after"] = int(fsr["s2_" + k] or 0)


def _fs_overall_rows(model, kind, fs):
    out = []
    for subset, r in (("infected", fs["overall_infected"]),
                      ("benign", fs["overall_benign"])):
        row = dict(model=model, prompt_mode=kind, subset=subset,
                   n_circuits=r["s1_n_graph"], n_nodes=r["s1_n_nodes"],
                   n_invoked=fs["n_invoked"], n_not_invoked=fs["n_not_invoked"])
        for k in ("R", "P", "F1", "FPR", "GDR"):
            row[k + "_before"] = _pct(r["s1_" + k])
            row[k + "_after"] = _pct(r["s2_" + k])
            row[k + "_delta_pp"] = _dpp(r["s1_" + k], r["s2_" + k])
        for k in ("TP", "FP", "FN", "TN", "POS"):
            row[k + "_before"] = int(r["s1_" + k] or 0)
            row[k + "_after"] = int(r["s2_" + k] or 0)
        out.append(row)
    return out


def _fs_row(model, kind, r, dataset):
    row = dict(model=model, prompt_mode=kind,
               dataset_id=r["did"], dataset_name=r["name"], family=r["family"],
               subset=r["subset"], n_circuits=r["s1_n_graph"],
               n_nodes=r["s1_n_nodes"])
    for k in ("R", "P", "F1", "FPR", "GDR"):
        row[k + "_before"] = _pct(r["s1_" + k])
        row[k + "_after"] = _pct(r["s2_" + k])
        row[k + "_delta_pp"] = _dpp(r["s1_" + k], r["s2_" + k])
    for k in ("TP", "FP", "FN", "TN", "POS"):
        row[k + "_before"] = int(r["s1_" + k] or 0)
        row[k + "_after"] = int(r["s2_" + k] or 0)
    row["n_hit_before"] = int(r["s1_n_hit"] or 0)
    row["n_hit_after"] = int(r["s2_n_hit"] or 0)
    row["n_clean_before"] = int(r["s1_n_clean"] or 0)
    row["n_clean_after"] = int(r["s2_n_clean"] or 0)
    return row


def _groups(records, keyfn):
    g = defaultdict(list)
    for r in records:
        g[keyfn(r)].append(r)
    return g


def _macro(records):
    """Same as RE.aggregate: aggregate by family first, then take an equal-weight macro average over families."""
    fam = defaultdict(lambda: {"gnn": [], "llm": []})
    for r in records:
        fam[r["family"]]["gnn"].append(r["gnn_metrics"])
        fam[r["family"]]["llm"].append(r["llm_metrics"])
    fa = {k: dict(gnn=MET.aggregate_family(v["gnn"]),
                  llm=MET.aggregate_family(v["llm"])) for k, v in fam.items()}
    dids = sorted(fa)
    before = MET.macro_over({d: fa[d]["gnn"] for d in dids}, dids, keys=KEYS)
    after = MET.macro_over({d: fa[d]["llm"] for d in dids}, dids, keys=KEYS)
    return before, after


def _md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return out


def build_unified(tag, cfg=None):
    """Generate this round's unified report and return the output directory; incomplete / unexecuted groups are recorded as status only, with no numbers fabricated."""
    P = C.paths_for(tag)
    state, results = P["state"], P["results"]
    out = os.path.join(results, "_UNIFIED")
    os.makedirs(out, exist_ok=True)
    manifest = _read_json(os.path.join(state, "manifest.json"), {}) or {}
    run_meta = _read_json(os.path.join(state, "run_meta.json"), {}) or {}
    circuits = _read_circuits(os.path.join(state, "circuits.csv"))
    preds_path = os.path.join(state, "preds.npz")
    preds = np.load(preds_path) if os.path.isfile(preds_path) else None

    models = list(manifest.get("prompt_models") or run_meta.get("models") or EXP.MODELS)
    built = list(manifest.get("prompt_modes_built") or run_meta.get("prompt_modes_built")
                 or EXP.BUILD_PROMPT_MODES)
    executed = list(manifest.get("prompt_modes_executed")
                    or run_meta.get("prompt_modes_executed") or EXP.EXEC_PROMPT_MODES)
    scope = dict(
        n_test_graphs=len(circuits),
        n_in_scope=sum(1 for c in circuits if c["has_candidate"]),
        n_excluded_no_candidate=sum(1 for c in circuits if not c["has_candidate"]),
        selection=manifest.get("selection", {}),
    )
    # How many prompts were actually generated this round (with --limit self-check it is < n_in_scope);
    # used to decide whether each group is complete, avoiding mistaking smoke results for final full-set numbers.
    n_expected = int((manifest.get("selection") or {}).get(
        "n_picked", scope["n_in_scope"]))

    by_id = {c["id"]: c for c in circuits}
    runs, all_records = [], []
    dataset_rows, family_rows, quadrant_rows, rate_rows = [], [], [], []
    fs_overall_rows, fs_dataset_rows, fs_family_rows = [], [], []
    label_rows = []
    overall = {}

    for model in models:
        for kind in built:
            mdir = C.model_dir(model)
            rdir = os.path.join(results, kind, mdir)
            pc = os.path.join(rdir, "per_circuit.jsonl")
            done = os.path.isfile(pc)
            if kind in executed:
                status = "done" if done else "pending"
            else:
                status = "constructed / NOT executed"
            run = dict(model=model, prompt_mode=kind, model_dir=mdir,
                       status=status, result_dir=rdir, n_circuits=0,
                       n_expected=n_expected,
                       completeness=("not_executed" if kind not in executed
                                     else "pending (0/%d)" % n_expected))
            runs.append(run)
            if not done:
                continue
            records = _read_jsonl(pc)
            run["n_circuits"] = len(records)
            run["completeness"] = ("complete" if len(records) >= n_expected
                                   else "PARTIAL %d/%d" % (len(records), n_expected))
            run["summary"] = _read_json(os.path.join(rdir, "summary.json"), {})
            all_records.append((model, kind, records))

            # --- Full-circuit protocol (user rule of 2026-11-18): uncorrected circuits have l=p, all 1428 enter the denominator ---
            lab_path = os.path.join(rdir, "labels.npz")
            lab = np.load(lab_path) if os.path.isfile(lab_path) else None
            labels = {k: lab[k] for k in lab.files} if lab is not None else None
            fs = FS.build(circuits, preds, labels) if preds is not None else None
            fs_ds = {r["name"]: r for r in fs["by_dataset"]} if fs else {}
            fs_fam = {r["name"]: r for r in fs["by_family"]} if fs else {}
            if fs:
                fs_overall_rows.extend(
                    _fs_overall_rows(model, kind, fs))
                for r in fs["by_dataset"]:
                    fs_dataset_rows.append(_fs_row(model, kind, r, dataset=True))
                for r in fs["by_family"]:
                    fs_family_rows.append(_fs_row(model, kind, r, dataset=False))

            # --- Overall: the macro average is diagnostic only; the main protocol uses pooling over infected circuits in the full set ---
            b, a = _macro(records)
            ov = dict(model=model, prompt_mode=kind, n_circuits=len(records))
            for k in KEYS:
                ov[k + "_before"] = _pct(b.get(k))
                ov[k + "_after"] = _pct(a.get(k))
                ov[k + "_delta_pp"] = _dpp(b.get(k), a.get(k))
            if fs:  # main-protocol override: infected-set pooling over all 1428; the macro average is demoted to a diagnostic column
                fi = fs["overall_infected"]
                ov["n_circuits_full"] = fs["n_circuits"]
                ov["n_invoked"] = fs["n_invoked"]
                ov["n_not_invoked"] = fs["n_not_invoked"]
                for k in KEYS:
                    kk = {"TPR": "R", "Precision": "P"}.get(k, k)
                    ov[k + "_before"] = _pct(fi["s1_" + kk])
                    ov[k + "_after"] = _pct(fi["s2_" + kk])
                    ov[k + "_delta_pp"] = _dpp(fi["s1_" + kk], fi["s2_" + kk])
                fb = fs["overall_benign"]
                for k in ("FPR", "GDR"):
                    ov["benign_" + k + "_before"] = _pct(fb["s1_" + k])
                    ov["benign_" + k + "_after"] = _pct(fb["s2_" + k])
                    ov["benign_" + k + "_delta_pp"] = _dpp(fb["s1_" + k], fb["s2_" + k])
                for k in ("TP", "FP", "FN", "POS"):
                    ov[k + "_before"] = int(fi["s1_" + k] or 0)
                    ov[k + "_after"] = int(fi["s2_" + k] or 0)
            f_all = _sum_flips(records)
            nc = f_all["tp_gnn"] + f_all["tn_gnn"]
            w = f_all["wrong_pos2neg"] + f_all["wrong_neg2pos"]
            ov.update(n_correct_stage1_labels=nc, wrong_flip_total=w,
                      wrong_flip_rate=_num(w / nc if nc else "", 8),
                      wrong_flip_rate_pct=_pct(w / nc if nc else ""),
                      wrong_flip_per_1k_nodes=_num(
                          1000.0 * w / f_all["n_nodes"] if f_all["n_nodes"] else "", 6))
            overall[(model, kind)] = ov

            # --- By dataset / by benchmark family ---
            for did, rs in sorted(_groups(
                    records, lambda r: int(by_id.get(r.get("id", -1), {}).get(
                        "did", r.get("did", 0)))).items()):
                c0 = by_id.get(rs[0].get("id", -1), {})
                cell = _cell(rs, dict(
                    model=model, prompt_mode=kind, dataset_id=did,
                    dataset_name=c0.get("dataset") or rs[0].get("dataset", ""),
                    family=rs[0]["family"]))
                fsr = fs_ds.get(c0.get("dataset") or rs[0].get("dataset", ""))
                if fsr:
                    _overwrite_cell(cell, fsr)
                dataset_rows.append(cell)
            for fam, rs in sorted(_groups(records, lambda r: r["family"]).items()):
                cell = _cell(rs, dict(
                    model=model, prompt_mode=kind, family=fam,
                    dataset_id="ALL", dataset_name="(family aggregate)"))
                fsr = fs_fam.get(fam)
                if fsr:
                    _overwrite_cell(cell, fsr)
                family_rows.append(cell)

            # --- Four quadrants (family / dataset levels) ---
            for level, keyfn, label in (
                ("family", lambda r: r["family"], "family"),
                ("dataset", lambda r: int(by_id.get(r.get("id", -1), {}).get(
                    "did", r.get("did", 0))), "dataset_id"),
            ):
                for key, rs in sorted(_groups(records, keyfn).items()):
                    f = _sum_flips(rs)
                    row = dict(model=model, prompt_mode=kind, level=level,
                               family=(rs[0]["family"] if level == "family" else "ALL"),
                               dataset_id=("ALL" if level == "family" else key),
                               dataset_name=("(family aggregate)" if level == "family"
                                             else by_id.get(rs[0].get("id", -1), {}).get(
                                                 "dataset", "")),
                               n_circuits=len(rs))
                    row.update({k: int(v) for k, v in f.items()})
                    quadrant_rows.append(row)

            # --- Frequency of correct labels flipped wrong (splittable by dataset / family) ---
            for level, keyfn in (("dataset", lambda r: int(by_id.get(
                    r.get("id", -1), {}).get("did", r.get("did", 0)))),
                                 ("family", lambda r: r["family"]),
                                 ("overall", lambda r: "ALL")):
                for key, rs in sorted(_groups(records, keyfn).items()):
                    f = _sum_flips(rs)
                    nc2 = f["tp_gnn"] + f["tn_gnn"]
                    w2 = f["wrong_pos2neg"] + f["wrong_neg2pos"]
                    rate_rows.append(dict(
                        model=model, prompt_mode=kind, level=level,
                        dataset_id=key if level == "dataset" else "ALL",
                        family=key if level == "family" else "ALL",
                        n_circuits=len(rs), n_nodes=f["n_nodes"],
                        n_correct_stage1_labels=nc2,
                        wrong_flip_total=w2,
                        wrong_flip_rate=_num(w2 / nc2 if nc2 else "", 8),
                        wrong_flip_rate_pct=_pct(w2 / nc2 if nc2 else ""),
                        wrong_flip_per_1k_nodes=_num(
                            1000.0 * w2 / f["n_nodes"] if f["n_nodes"] else "", 6),
                        wrong_pos2neg=f["wrong_pos2neg"],
                        wrong_neg2pos=f["wrong_neg2pos"],
                        wrong_rate_pos2neg=_num(
                            f["wrong_pos2neg"] / f["n_pos2neg"]
                            if f["n_pos2neg"] else "", 6),
                        wrong_rate_neg2pos=_num(
                            f["wrong_neg2pos"] / f["n_neg2pos"]
                            if f["n_neg2pos"] else "", 6)))

            # --- Three-level labels: cover all test-set circuits (lab was loaded at the start of this round) ---
            keys_out = {}
            for c in circuits:
                i = c["id"]
                ky, kp, kl = "y%04d" % i, "p%04d" % i, "l%04d" % i
                if preds is None or ky not in preds.files or kp not in preds.files:
                    continue
                y = np.asarray(preds[ky], dtype=np.int8)
                p = np.asarray(preds[kp], dtype=np.int8)
                invoked = bool(lab is not None and kl in lab.files)
                l = np.asarray(lab[kl], dtype=np.int8) if invoked else p.copy()
                keys_out[ky], keys_out[kp], keys_out[kl] = y, p, l
                label_rows.append(dict(
                    model=model, prompt_mode=kind, id=i, circuit=c["circuit"],
                    did=c["did"], dataset=c["dataset"], family=c["family"],
                    n_nodes=int(y.size), y_pos=int(y.sum()),
                    s1_pos=int(p.sum()), llm_pos=int(l.sum()),
                    llm_invoked=int(invoked),
                    has_candidate=c["has_candidate"],
                    excluded_reason=("" if invoked else
                                     "no_candidate" if not c["has_candidate"]
                                     else "not_yet_invoked"),
                    n_flip=int((p != l).sum()),
                    label_arrays="labels_%s__%s.npz" % (mdir, kind)))
            if keys_out:
                np.savez_compressed(
                    os.path.join(out, "labels_%s__%s.npz" % (mdir, kind)), **keys_out)

    # ---------------------------------------------------------------- Persistence
    _ov_cols = (["model", "prompt_mode", "n_circuits", "n_circuits_full",
                 "n_invoked", "n_not_invoked"] +
                [k + s for k in KEYS for s in ("_before", "_after", "_delta_pp")] +
                ["benign_" + k + s for k in ("FPR", "GDR")
                 for s in ("_before", "_after", "_delta_pp")] +
                ["n_correct_stage1_labels", "wrong_flip_total", "wrong_flip_rate",
                 "wrong_flip_rate_pct", "wrong_flip_per_1k_nodes"])
    _write_csv(os.path.join(out, "overall.csv"), _ov_cols,
               [overall[k] for k in sorted(overall)])
    _cell_cols = (["model", "prompt_mode", "dataset_id", "dataset_name", "family",
                   "subset", "n_circuits", "n_circuits_full"] +
                  [k + s for k in KEYS for s in ("_before", "_after", "_delta_pp")] +
                  ["TP_before", "TP_after", "FP_before", "FP_after",
                   "FN_before", "FN_after", "POS_before", "POS_after",
                   "n_nodes", "tp_gnn", "tn_gnn"] +
                  list(FLIP_KEYS) +
                  ["n_correct_stage1_labels", "wrong_flip_total", "wrong_flip_rate",
                   "wrong_flip_rate_pct", "wrong_flip_per_1k_nodes",
                   "correct_flip_total"])
    _write_csv(os.path.join(out, "by_dataset.csv"), _cell_cols, dataset_rows)
    _write_csv(os.path.join(out, "by_family.csv"), _cell_cols, family_rows)

    # Machine-readable main table for the full-circuit protocol (infected/benign strictly separated, suitable as the final reference)
    _fs_stat_cols = ["R", "P", "F1", "FPR", "GDR"]
    _fs_cols = ["model", "prompt_mode", "subset", "dataset_id", "dataset_name",
                "family", "n_circuits", "n_nodes", "n_invoked", "n_not_invoked"]
    _fs_cols += [k + s for k in _fs_stat_cols
                 for s in ("_before", "_after", "_delta_pp")]
    _fs_cols += [k + s for k in ("TP", "FP", "FN", "TN", "POS")
                 for s in ("_before", "_after")]
    _fs_cols += ["n_hit_before", "n_hit_after", "n_clean_before", "n_clean_after"]
    _write_csv(os.path.join(out, "fullscope_overall.csv"), _fs_cols, fs_overall_rows)
    _write_csv(os.path.join(out, "fullscope_by_dataset.csv"), _fs_cols, fs_dataset_rows)
    _write_csv(os.path.join(out, "fullscope_by_family.csv"), _fs_cols, fs_family_rows)
    _write_csv(os.path.join(out, "flip_quadrant.csv"),
               ["model", "prompt_mode", "level", "dataset_id", "dataset_name",
                "family", "n_circuits"] + list(FLIP_KEYS) +
               ["tp_gnn", "tn_gnn", "n_nodes"], quadrant_rows)
    _write_csv(os.path.join(out, "wrong_flip_rate.csv"),
               ["model", "prompt_mode", "level", "dataset_id", "family",
                "n_circuits", "n_nodes", "n_correct_stage1_labels",
                "wrong_flip_total", "wrong_flip_rate", "wrong_flip_rate_pct",
                "wrong_flip_per_1k_nodes", "wrong_pos2neg", "wrong_neg2pos",
                "wrong_rate_pos2neg", "wrong_rate_neg2pos"], rate_rows)
    _write_csv(os.path.join(out, "labels_index.csv"),
               ["model", "prompt_mode", "id", "circuit", "did", "dataset",
                "family", "n_nodes", "y_pos", "s1_pos", "llm_pos",
                "llm_invoked", "has_candidate", "excluded_reason",
                "n_flip", "label_arrays"],
               label_rows)

    spec = dict(
        template_version=TEMPLATE_VERSION, generated=time.strftime("%Y-%m-%d %H:%M:%S"),
        tag=tag, stage1=manifest.get("stage1", {}),
        stage1_spec=run_meta.get("stage1", {}),
        decision=manifest.get("decision", {}),
        variant=manifest.get("variant"), context=manifest.get("context"),
        lang=manifest.get("lang"),
        models=models, prompt_modes_built=built, prompt_modes_executed=executed,
        scope=scope, n_expected=n_expected, runs=runs)
    with open(os.path.join(out, "runs.json"), "w", encoding="utf-8") as fh:
        json.dump(spec, fh, ensure_ascii=False, indent=2, default=str)

    label_check = _verify_labels_from_arrays(out, overall, label_rows)
    with open(os.path.join(out, "label_check.json"), "w", encoding="utf-8") as fh:
        json.dump(label_check, fh, ensure_ascii=False, indent=2, default=str)
    structured = dict(spec=spec, overall=[overall[k] for k in sorted(overall)],
                      by_dataset=dataset_rows, by_family=family_rows,
                      flip_quadrant=quadrant_rows, wrong_flip_rate=rate_rows,
                      labels_index_rows=len(label_rows), label_check=label_check)
    with open(os.path.join(out, "report.json"), "w", encoding="utf-8") as fh:
        json.dump(structured, fh, ensure_ascii=False, indent=2, default=str)

    _write_markdown(os.path.join(out, "report.md"), spec, overall,
                    dataset_rows, family_rows, quadrant_rows, rate_rows,
                    label_check)
    return out


def _write_markdown(path, spec, overall, dataset_rows, family_rows,
                    quadrant_rows, rate_rows, label_check=None):
    s1 = spec.get("stage1", {}) or {}
    sc = spec.get("scope", {}) or {}
    L = ["# Unified LLM Verification Report — `%s`" % spec["tag"], "",
         "Template v%s · generated %s · **this template is mandatory for every "
         "subsequent LLM-correction experiment**." % (TEMPLATE_VERSION, spec["generated"]), ""]

    L += ["## 0. Frozen experiment specification", "",
          "| Item | Value |", "|---|---|",
          "| Stage-1 spec | `%s` |" % s1.get("spec_id", "--"),
          "| Stage-1 model / seed | %s / %s |" % (s1.get("model", "--"), s1.get("seed", "--")),
          "| Stage-1 labels | %s (threshold %s) |" %
          (s1.get("label_mode", "--"), s1.get("pure_threshold", "--")),
          "| Score directory | `%s` |" % s1.get("score_dir_abs", "--"),
          "| Content SHA-1 | `%s` |" % s1.get("content_sha1", "--"),
          "| Stage-1 graphs | %d |" % s1.get("n_graphs", 0),
          "| Models | %s |" % ", ".join(spec["models"]),
          "| Prompt types built | %s |" % ", ".join(spec["prompt_modes_built"]),
          "| Prompt types executed | %s |" % ", ".join(spec["prompt_modes_executed"]),
          "| Circuits in scope | %d / %d (excluded, no candidate: %d) |" %
          (sc.get("n_in_scope", 0), sc.get("n_test_graphs", 0),
           sc.get("n_excluded_no_candidate", 0)),
          "| Circuits expected THIS run | %d |" % spec.get("n_expected", 0),
          "| Selection | `%s` |" % str((sc.get("selection") or {}).get("mode", "--")),
          "", "> Stage-1 is the **pure model** `score >= 0.99`, not the frozen "
          "`decide()` post-processing; results here are NOT comparable with the "
          "paper's Chinese / decide-based LLM numbers.", ""]

    L += ["## 1. Overall metrics: before vs after (family-macro, "
          "by model x prompt type)", ""]
    head = ["Model", "Prompt", "n"] + [k + " (before / after / Δpp)" for k in KEYS]
    rows = []
    for key in sorted(overall):
        o = overall[key]
        rows.append([o["model"], o["prompt_mode"], o["n_circuits"]] +
                    ["%s / %s / %s" % (o[k + "_before"], o[k + "_after"],
                                       o[k + "_delta_pp"]) for k in KEYS])
    L += _md_table(head, rows) + [""]
    if not overall:
        L += ["_(no completed runs yet)_", ""]

    L += ["## 2. Per-dataset metrics: before / after / change", "",
          "Full 20-dataset breakdown is in `by_dataset.csv`; "
          "family aggregates are in `by_family.csv`. "
          "Below is the family-level view (percent; Δ in percentage points).", ""]
    head = ["Model", "Prompt", "Family", "n", "TPR b/a/Δ", "P b/a/Δ",
            "F1 b/a/Δ", "FPR b/a/Δ", "GDR b/a/Δ"]
    rows = []
    for r in family_rows:
        rows.append([r["model"], r["prompt_mode"], r["family"], r["n_circuits"]] +
                    ["%s / %s / %s" % (r[k + "_before"], r[k + "_after"],
                                       r[k + "_delta_pp"]) for k in KEYS])
    L += _md_table(head, rows) + [""]

    L += ["### 2b. Per-dataset detail (before / after / change in pp)", ""]
    head2 = ["Model", "Prompt", "DID", "Dataset", "n"] + [k + " b/a/Δ" for k in KEYS]
    rows2 = []
    for r in dataset_rows:
        rows2.append([r["model"], r["prompt_mode"], r["dataset_id"],
                      r["dataset_name"], r["n_circuits"]] +
                     ["%s / %s / %s" % (r[k + "_before"], r[k + "_after"],
                                        r[k + "_delta_pp"]) for k in KEYS])
    L += _md_table(head2, rows2) + [""]

    L += ["## 3. Correct-label -> wrong-label flip frequency", "",
          "**Denominator** = number of Stage-1 labels that were correct "
          "(`TP_gnn + TN_gnn`). **Numerator** = labels that were correct before "
          "verification but wrong after (`wrong_pos2neg` + `wrong_neg2pos`). "
          "Rates are also given per 1,000 nodes.", ""]
    head = ["Model", "Prompt", "Level", "Dataset", "Family", "n_circ",
            "Wrong flips (total)", "Correct Stage-1 labels (denominator)",
            "Rate", "Rate %", "per 1k nodes"]
    rows = []
    for r in rate_rows:
        if r["level"] != "overall":
            continue
        rows.append([r["model"], r["prompt_mode"], r["level"], r["dataset_id"],
                     r["family"], r["n_circuits"], r["wrong_flip_total"],
                     r["n_correct_stage1_labels"], r["wrong_flip_rate"],
                     r["wrong_flip_rate_pct"], r["wrong_flip_per_1k_nodes"]])
    L += _md_table(head, rows) + [""]
    L += ["Per-dataset and per-family splits of the same three numbers are in "
          "`wrong_flip_rate.csv` and `by_dataset.csv` / `by_family.csv`.", ""]

    L += ["## 4. Label flips by benchmark family", "",
          "`pos->neg` / `neg->pos` counts and **how many of them flipped a "
          "correct Stage-1 label into a wrong one** "
          "(`wrong_pos2neg` = true positives deleted; "
          "`wrong_neg2pos` = new false positives).", ""]
    head = ["Model", "Prompt", "Family", "pos->neg", "of which wrong",
            "of which correct", "neg->pos", "of which wrong",
            "of which correct", "on cand.", "on added"]
    rows = []
    for r in quadrant_rows:
        if r["level"] != "family":
            continue
        rows.append([r["model"], r["prompt_mode"], r["family"],
                     r["n_pos2neg"], r["wrong_pos2neg"], r["correct_pos2neg"],
                     r["n_neg2pos"], r["wrong_neg2pos"], r["correct_neg2pos"],
                     r["n_flip_on_cand"], r["n_flip_on_added"]])
    L += _md_table(head, rows) + ["",
          "Dataset-level quadrants are in `flip_quadrant.csv`.", ""]

    L += ["## 5. Coverage and label provenance", "",
          "- Test-set circuits indexed: **%d**; in statistical scope: **%d**; "
          "excluded (Stage-1 produced zero candidate gates): **%d**." %
          (sc.get("n_test_graphs", 0), sc.get("n_in_scope", 0),
           sc.get("n_excluded_no_candidate", 0)),
          "- `labels_index.csv` covers **all** circuits for every completed "
          "(model, prompt type) pair, with `llm_invoked=0` for excluded circuits "
          "(their LLM label is identical to the Stage-1 label, so no label can "
          "be flipped there).",
          "- `labels_<model>__<prompt>.npz` stores the three node-level arrays "
          "per circuit: `y%04d` = ground truth, `p%04d` = Stage-1 label, "
          "`l%04d` = LLM-corrected label. Every number in this report can be "
          "recomputed from these three arrays.",
          "- Statistical tables count only in-scope circuits; the excluded "
          "circuits are retained in the label files so the denominator can be "
          "audited end to end.",
          "- **Automatic label check: %s** — every reported wrong-flip total, "
          "denominator and flip count was recomputed node-by-node from the three "
          "arrays (details in `label_check.json`)." %
          ("PASS" if (label_check or {}).get("all_pass") else "**FAIL**"), ""]

    L += ["## 6. Run status (model x prompt type)", "",
          "| Model | Prompt type | Status | Circuits | Completeness |",
          "|---|---|---|---:|---|"]
    for r in spec["runs"]:
        L.append("| %s | %s | %s | %d | %s |" %
                 (r["model"], r["prompt_mode"], r["status"], r["n_circuits"],
                  r.get("completeness", "--")))
    L += ["", "> `agent` prompts were **constructed but not executed** in this "
          "round (author decision); only `local` prompts were sent to the two "
          "local ollama models.", ""]

    L += ["## 7. Reproducibility", "",
          "```",
          "python -m llmVerification.pipeline experiment --tag %s" % spec["tag"],
          "python -m llmVerification.pipeline status    --tag %s" % spec["tag"],
          "python -m llmVerification.pipeline report    --tag %s" % spec["tag"],
          "```", "",
          "- Stage-1 score dir, checkpoint, seed and content SHA-1 are frozen in "
          "`experiment.STAGE1`; `verify_stage1()` hard-fails on any drift.",
          "- Temperature 0, seed 0, `num_ctx` / `num_predict` per model as in "
          "`pipeline/config.py`; `--force` disables the disk cache.",
          "- Metric definitions: `llmVerification/core/metrics.py`; "
          "family macro average is identical to `run_llm_eval.aggregate()`.",
          "", "---", "",
          "Files: `report.md`, `report.json`, `runs.json`, `label_check.json`, "
          "`overall.csv`, `by_dataset.csv`, `by_family.csv`, "
          "`flip_quadrant.csv`, `wrong_flip_rate.csv`, `labels_index.csv`, "
          "`labels_*__*.npz`.", ""]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))


def assert_template(tag):
    """Verify that the unified template is complete (for CI / self-check)."""
    out = os.path.join(C.paths_for(tag)["results"], "_UNIFIED")
    need = ["report.md", "report.json", "runs.json", "label_check.json",
            "labels_index.csv"] + list(CSV_FILES)
    missing = [n for n in need if not os.path.isfile(os.path.join(out, n))]
    if missing:
        raise SystemExit("[report] unified template missing files: %s" % ", ".join(missing))
    chk = _read_json(os.path.join(out, "label_check.json"), {}) or {}
    if not chk.get("all_pass"):
        raise SystemExit("[report] three-level label node-by-node check failed; see label_check.json")
    return out
