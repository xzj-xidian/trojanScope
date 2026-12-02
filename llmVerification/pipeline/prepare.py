# -*- coding: utf-8 -*-
"""prepare.py — frozen Stage-1 -> two English prompt sets per model + verifiable state (sole entry point).

From 2026-11-14, Stage-1 is frozen at the code level by experiment.STAGE1:
  * the score directory is fixed to data/scores/stband_s085m_infer (st085m / seed 2021 / 1428 graphs),
    **ignoring the CLI --score-dir**; verify_stage1() checks stage1.json, the weight, and the content sha1;
  * node labels = **pure model** ``DEC.pure(s, 0.99)``, not ``DEC.decide()``'s frozen decision;
    injected via RE.prepare(pred_override=...), with the paper reproduction chain's default path byte-for-byte unchanged.
  * prompt inclusion rule (specified by the user on 2026-11-18): **skip the LLM only when Stage-1 detects no Trojan and the subgraph is empty**;
    all other circuits get a prompt and are corrected without exception. In a full context the two are equivalent --
    ``SubgraphBuilder.build()`` returns an empty subgraph directly when ``np.where(pred==1)`` yields no seeds.
  * the statistics scope is completely decoupled from prompt inclusion: ``circuits.csv`` / ``preds.npz`` retain all 1428 graphs,
    and uncorrected circuits have l = p in ``labels.npz``; the final metrics are recomputed over the full set by
    ``pipeline/fullscope.py``, and must not be limited to corrected or changed samples.

Artifacts (<model> = filename-safe model name, e.g. gpt-oss_120b / gemma4_31b)
  prompts/local/<model>/<tag>/NNNN__*.txt  complete English prompts (local direct call)
  prompts/agent/<model>/<tag>/00_TASK_BACKGROUND.txt + NNNN__*.txt
                                            shared background + per-circuit local context
  Every model receives the full prompt set for the same batch of circuits; both prompt types are constructed,
  and whether they are executed is decided by experiment.EXEC_PROMPT_MODES (agent is not executed this round).
  state/<tag>/{manifest.json, items.json, preds.npz, circuits.csv,
               stage1.json, run_meta.json}
"""
import csv
import json
import os
import time

import numpy as np

from util import decision as DEC, paths, scores
from llmVerification import run_llm_eval as RE   # reuse its Stage-1/subgraph construction; definitions are not rewritten
from . import config as C, template as TPL, experiment as EXP


def safe(s):
    return "".join(ch if (ch.isalnum() or ch in "-_.") else "_" for ch in str(s))


def _opt(opts, key, default=None):
    return getattr(opts, key, default) if not isinstance(opts, dict) else opts.get(key, default)


def stage1_pred(g, d, mode, thr):
    """Generate Stage-1 node labels (0/1 int8) for a single graph under the frozen protocol."""
    if mode == "pure":
        return DEC.pure(g["s"], thr).astype(np.int8)
    if mode == "frozen":
        return DEC.decide(g["s"], g["ei"], d)[0].astype(np.int8)
    raise SystemExit("[prepare] unknown stage1_mode=%r (only pure / frozen)" % mode)


def select_graphs(gs, mode, cfg, opts, pred_all, context="full"):
    """Filter prompts by the user's rule: skip only on **no detection and an empty subgraph**; all others are corrected. No cherry-picking, no re-sampling."""
    if mode == "sample":
        picked, info = RE.sample_graphs(
            gs, int(_opt(opts, "n_per_family", 20)), int(_opt(opts, "sample_seed", 2031)),
            benign_all_detected=True,
            dparams=DEC.normalize(cfg["sota"]["decision"]), only_with_cand=True)
        return picked, dict(mode="sample", families=info)
    if mode != "all_with_cand":
        raise SystemExit("[prepare] unknown selection=%r" % mode)
    picked, excluded = [], []
    for g in gs:
        pred = np.asarray(pred_all[g["npz"]])
        has_detection = int(pred.sum()) > 0
        # core/subgraph.py:build() uses np.where(pred==1) as seeds; with no seeds it returns empty directly.
        # The light fallback also generates candidates from gnn_pred, so the subgraph is empty when nothing is detected.
        subgraph_empty = not has_detection
        skip = (not has_detection) and subgraph_empty
        if not skip:
            picked.append(g)
        else:
            excluded.append(g["npz"])
    n_with_cand = len(picked)
    lim = int(_opt(opts, "limit", 0) or 0)
    if lim > 0:
        picked = picked[:lim]
    return picked, dict(mode="all_with_cand", n_total=len(gs),
                        n_no_candidate=len(excluded),
                        n_with_candidate=n_with_cand, n_picked=len(picked),
                        limited_by=lim or None, excluded_npz=excluded,
                        skip_rule="no_detection_and_empty_subgraph",
                        scope_rule="all_1428_circuits_in_final_metrics")


def _write_circuits_csv(path, gs, npz_to_id, pred_all, cfg):
    """Full test-set index: the report rebuilds the three-level labels of all 1428 circuits from this."""
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "circuit", "did", "dataset", "family", "npz",
                    "n_nodes", "n_pos", "n_candidates", "has_candidate"])
        for g in gs:
            did = RE.did_of(g)
            y = np.asarray(g["y"]).astype(np.int8)
            n_cand = int(pred_all[g["npz"]].sum())
            w.writerow([npz_to_id[g["npz"]],
                        g["name"] + "__" + g["npz"].replace(".npz", ""),
                        did, EXP.dataset_name(cfg, did),
                        RE.FAMILY.get(did, "OTHER"), g["npz"],
                        int(y.size), int(y.sum()), n_cand, int(n_cand > 0)])


def run(cfg, opts):
    """Generate two prompt sets for every model plus one shared state. Returns a summary dict."""
    d = C.merge({k: _opt(opts, k) for k in C.DEFAULTS})
    tag = str(_opt(opts, "tag") or "en_verifier")
    mode = str(_opt(opts, "prompt_mode", "both"))
    assert mode in ("both", "local", "agent"), mode
    assert d["lang"] == "en", "this flow issues English prompts only"
    models = C.model_list(_opt(opts, "prompt_models") or d["prompt_models"])
    if not models:
        raise SystemExit("[prepare] --prompt-models is empty; no model under test specified")
    PS = C.paths_for(tag, cfg=cfg)

    # ---- Stage-1 frozen: paths, protocol, and content fingerprint may not be changed by this run ----
    score_dir = EXP.stage1_score_dir()
    cli_dir = _opt(opts, "score_dir")
    if cli_dir and os.path.abspath(paths.resolve(cli_dir)) != score_dir:
        print("[prepare][WARN] ignoring CLI score_dir=%s, using frozen value %s"
              % (cli_dir, score_dir), flush=True)
    gs = scores.load_graphs(score_dir)
    snap = _opt(opts, "stage1_snapshot") or EXP.verify_stage1(cfg, gs)
    stage1_mode = str(d["stage1_mode"])
    thr = float(d["pure_threshold"])
    dparams = DEC.normalize(cfg["sota"]["decision"])
    pred_all = {g["npz"]: stage1_pred(g, dparams, stage1_mode, thr) for g in gs}
    npz_to_id = {g["npz"]: i + 1 for i, g in enumerate(gs)}

    picked, sel = select_graphs(gs, d["selection"], cfg, opts, pred_all,
                                context=d["context"])
    sel.update(stage1_mode=stage1_mode, pure_threshold=thr)
    print("[prepare] Stage-1=%s | %s | %d/%d graphs with candidates, %d included this round (%s%s) | models %s"
          % (EXP.STAGE1["spec_id"], stage1_mode,
             sel.get("n_with_candidate", len(picked)), len(gs), len(picked),
             sel["mode"], ", limit=%d" % sel["limited_by"] if sel.get("limited_by") else "",
             ", ".join(models)), flush=True)

    # Reuse the same subgraph construction chain as the paper reproduction; RE.prepare constructs a
    # PromptBuilder whose __init__ ensures the old prompt_zh / prompt_en directories. Here we only
    # redirect that path to an explicitly labeled intermediate-artifact directory for this call and restore it afterwards.
    scratch = os.path.join("llmVerification", "results", "_pipe_prompts")
    saved = (cfg["_paths"].get("prompts_zh"), cfg["_paths"].get("prompts_en"))
    cfg["_paths"]["prompts_zh"] = os.path.join(scratch, "zh")
    cfg["_paths"]["prompts_en"] = os.path.join(scratch, "en")
    try:
        items = RE.prepare(cfg, picked, d["variant"], "en", "_pipe_" + tag,
                           d["context"],
                           pred_override={g["npz"]: pred_all[g["npz"]] for g in picked})
    finally:
        cfg["_paths"]["prompts_zh"], cfg["_paths"]["prompts_en"] = saved
    chk = TPL.self_check()
    print("[prepare] English canonical self-check passed: shared=%d chars, byte-for-byte identical to core.prompts"
          % chk["shared_chars"], flush=True)

    # ---- First pass: collect model-independent content (ids use the full numbering for easy checking) ----
    meta, detail, preds, payload, shared_seen = [], {}, {}, [], []
    n_shared_chars = n_ctx_chars = 0
    for it in items:
        nid = npz_to_id[it["g"]["npz"]]
        full = it["text"]
        shared, head, ctx_text, out = TPL.split_full(full)
        assert shared == TPL.sections()[0], "shared section of item %d differs from the canonical" % nid
        shared_seen.append(shared)
        n_shared_chars += len(shared) + len(out)
        n_ctx_chars += len(ctx_text)

        fn = "%04d__%s__%s.txt" % (nid, safe(it["family"]), safe(it["circuit"]))
        y = np.asarray(it["g"]["y"]).astype(np.int8)
        gp = np.asarray(it["gnn_pred"]).astype(np.int8)
        assert np.array_equal(gp, pred_all[it["g"]["npz"]]), \
            "Stage-1 label injection did not take effect; prompt and statistics would be misaligned"
        detail[str(nid)] = dict(name_to_id=it["name_to_id"],
                                cand_ids=list(map(int, it["cand_ids"])),
                                ctx_ids=list(map(int, it["ctx_ids"])))
        meta.append(dict(id=nid, file=fn, circuit=it["circuit"], family=it["family"],
                         did=int(it["did"]), dataset=EXP.dataset_name(cfg, it["did"]),
                         npz=it["g"]["npz"], n_nodes=int(y.size),
                         n_pos=int(y.sum()),
                         n_candidates=int(it["n_candidates"]),
                         n_context=int(it["n_context"]),
                         n_prompt_chars=len(full), n_context_chars=len(ctx_text),
                         has_candidate=1))
        payload.append((fn, full, ctx_text, nid, it["circuit"]))
    assert len(set(shared_seen)) == 1, "shared sections are not byte-for-byte identical; cannot extract a single background file"

    # preds.npz stores the ground truth and Stage-1 labels for **all 1428 graphs** (levels 1 and 2 of the three-level labels)
    for g in gs:
        nid = npz_to_id[g["npz"]]
        preds["p%04d" % nid] = np.asarray(pred_all[g["npz"]], dtype=np.int8)
        preds["y%04d" % nid] = np.asarray(g["y"], dtype=np.int8)

    # ---- Second pass: write two complete per-circuit prompt sets for each model ----
    per_model = {}
    for model in models:
        P = C.paths_for(tag, model=model, cfg=cfg)
        for fn, full, ctx_text, nid, circuit in payload:
            if mode in ("both", "local"):
                with open(os.path.join(P["local_prompts"], fn), "w", encoding="utf-8") as fh:
                    fh.write(full)
            if mode in ("both", "agent"):
                with open(os.path.join(P["agent_prompts"], fn), "w", encoding="utf-8") as fh:
                    fh.write(TPL.agent_circuit(ctx_text, nid, circuit))
        if mode in ("both", "agent"):
            with open(os.path.join(P["agent_prompts"], C.BACKGROUND_FILE),
                      "w", encoding="utf-8") as fh:
                fh.write(TPL.agent_background())
        head = dict(tag=tag, model=model, model_dir=C.model_dir(model), kind=mode,
                    background=C.BACKGROUND_FILE if mode != "local" else None,
                    items=meta)
        for key, folder in (("local", P["local_prompts"]), ("agent", P["agent_prompts"])):
            if mode not in ("both", key):
                continue
            with open(os.path.join(folder, "manifest.json"), "w", encoding="utf-8") as fh:
                json.dump(head, fh, ensure_ascii=False, indent=2, default=str)
        per_model[model] = dict(local_dir=P["local_prompts"] if mode != "agent" else None,
                                agent_dir=P["agent_prompts"] if mode != "local" else None,
                                answer_dir=P["local_answers"])
        print("[prepare]   -> %-24s %d local/agent prompts"
              % (C.model_dir(model), len(meta)), flush=True)

    spec = EXP.spec_dict()
    spec["tag"] = tag
    spec["stage1"].update(dict(snap))
    manifest = dict(
        generated=time.strftime("%Y-%m-%d %H:%M:%S"),
        tag=tag, lang=d["lang"], variant=d["variant"], context=d["context"],
        prompt_mode=mode, prompt_models=models,
        model_dirs={m: C.model_dir(m) for m in models},
        background_file=C.BACKGROUND_FILE,
        score_dir=score_dir,
        stage1=snap, selection=sel,
        decision=cfg["sota"]["decision"], model=cfg["model"]["name"],
        ckpt=cfg.get("_ckpt", ""),
        report_template_version=EXP.REPORT_TEMPLATE_VERSION,
        prompt_modes_built=list(EXP.BUILD_PROMPT_MODES),
        prompt_modes_executed=list(EXP.EXEC_PROMPT_MODES),
        circuits_csv="circuits.csv", items=meta)
    for name, obj in (("manifest.json", manifest), ("items.json", detail),
                      ("stage1.json", snap), ("run_meta.json", spec)):
        with open(os.path.join(PS["state"], name), "w", encoding="utf-8") as fh:
            json.dump(obj, fh, ensure_ascii=False, indent=2, default=str)
    np.savez_compressed(os.path.join(PS["state"], "preds.npz"), **preds)
    _write_circuits_csv(os.path.join(PS["state"], "circuits.csv"),
                        gs, npz_to_id, pred_all, cfg)

    print("[prepare] DONE  %d models x %d circuits | local=%s | agent=%s"
          % (len(models), len(meta),
             "yes" if mode in ("both", "local") else "no",
             "yes" if mode in ("both", "agent") else "no"), flush=True)
    return dict(tag=tag, n_circuits=len(meta), n_test_graphs=len(gs),
                mode=mode, models=models, per_model=per_model,
                state_dir=PS["state"], selection=sel, stage1=snap)
