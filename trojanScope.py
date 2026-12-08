#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""trojanScope.py — End-to-end integrated entry point (Stage-1 CAGNet classification + Stage-2 LLM correction).

    Stage 1 : Calls the architecture/hyperparameters/weights specified in config/model/<sota>.yaml,
              and outputs node classification results for a given circuit netlist (or the fixed 1428-graph test set);
    Stage 2 : The legacy chain (--stage stage2) keeps a lightweight bilingual (Chinese/English) flow; the new chain lives in
              llmVerification/pipeline/, with unified English prompts, split into two paths: "local closed loop with open-source models"
              and "two-stage commercial Agent", each handling generation/collection/statistics.

One-shot / individual execution:
    python trojanScope.py                          # Default: both stages (pipeline self-check, 3 graphs, no LLM)
    python trojanScope.py --stage stage1           # Classification only (uses the fixed 1428-graph test set)
    python trojanScope.py --stage stage2           # LLM correction only (reads the most recent Stage-1)
                                                  # If MODE_SWITCHES["stage2"]=True in the dict, this is a joint run
    python trojanScope.py --stage all --limit 0 --llm --llm-model gpt-oss:120b
    python trojanScope.py --model st085 --stage stage1 --set decision.M1=15

Stage 1 only (new): needs only weights + architecture + paths to the circuit datasets under test, skipping all downstream steps,
and emits two Markdown per-circuit reports: record_<tag>_decide.md / record_<tag>_pure.md:
    python trojanScope.py --stage stage1_only \
        --ckpt model/st075/<...>/bestloss.pth --model st075 \
        --hidden 96 --layer-num 8 --ffn 1024 --device cuda:2 \
        --test-data TC_c2670=data/pyg/DynamicHT_TC_c2670 \
        --test-data data/pyg/DynamicHT_TC_c3540 \
        --name record_rp_cls_s2031 --out-dir train/record/stage1_only/rp_cls_s2031
    # --test-data also accepts DIDs (--dids 233,234) and npz score directories (--from-scores ..., no GPU needed)

New flow (llmVerification/pipeline/, unified English prompts, two categories kept separate; one set per model):
    python trojanScope.py --stage all_local --tag en_v1 --limit 0 \
        --prompt-models qwen3.8:27b,gpt-oss:120b
        Stage-1 -> prompts/local/<model>/<tag>/ one full prompt per circuit -> open-source LLM -> statistics
    python trojanScope.py --stage agent_prepare --tag en_v1 --limit 0 \
        --prompt-models claude-opus-4,gemini-3.1-pro
        Stage-1 -> prompts/agent/<model>/<tag>/00_TASK_BACKGROUND.txt + per-circuit context
    python trojanScope.py --stage agent_collect --tag en_v1 --answer-model claude-opus-4
        Read the answer section at the end of each prompt under that model directory -> collect and analyze -> final results

PyCharm (dictionary-driven, no command-line configuration needed):
    Just click Run. There are two dictionaries at the top of the file:
      * MODE_SWITCHES — unified mode switches; each key = an existing --stage mode, with a boolean value;
        at most one True at a time (a conflict prints the list and blocks execution);
      * PYCHARM_DEFAULTS — all remaining parameters (model/weights/thresholds/test-set paths/LLM, etc.).
    By default MODE_SWITCHES["all"]=True, matching the original no-argument run verbatim: limit=3, no_llm=True,
    no forward-pass re-run, full results within seconds, no GPU or ollama calls; edit the dictionary to switch features.
    The command line still works; MODE_SWITCHES is overridden only when --stage is explicitly passed, all other parameters are merged as before.
    Mode semantics:
      stage1=True        -> Run the test standalone and produce model test results only (does not trigger Stage-2)
      stage2=True        -> Joint execution: Stage-1 classification results -> generate prompts -> call LLM
      stage1_only=True   -> Stage 1 only, emitting two Markdown per-circuit reports
      all / all_local / agent_prepare / agent_collect -> same semantics as the original --stage modes

Paths: all resolved by config/sota.yaml + config/dataset/*.yaml;
       code, model definitions, datasets and weights are all inside this project, with no external workspace dependencies.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from util import config as CFG, decision as DEC, metrics, model as MODEL, paths, scores  # noqa: E402
from util import dataset_builder as DB, runner  # noqa: E402

# =============================================================================
# Unified mode-switch dictionary (edit here directly in PyCharm; no need to configure command-line arguments in Run Configuration)
# -----------------------------------------------------------------------------
# Each key corresponds to an existing --stage mode in build_parser(); its value must be boolean True/False:
#   True = enable that mode, False = disable it.
# Mutual exclusion: at most one True at a time; by default only all=True is allowed (preserves the original default behavior).
# Conflicts, missing keys, non-boolean values, and all-False are all reported with clear messages in parse_args() and block execution.
# =============================================================================
MODE_SWITCHES = dict(
    all=False,            # Default: Stage-1 + Stage-2 (same as the original no-argument PyCharm run)
    stage1=False,        # Run the test standalone and produce model test results only
    stage2=False,        # Joint execution: model classification results -> prompt -> LLM
    stage1_only=True,   # Stage 1 only: record_<tag>_{decide,pure}.md
    all_local=False,     # Stage-1 -> local English prompt -> open-source LLM closed loop -> statistics
    agent_prepare=False,  # Stage-1 -> Agent English prompt, then stop and wait for human/Agent answers
    agent_collect=False,  # Read Agent answer sections -> collect and analyze
)

# Dictionary switches -> (existing args.stage value, whether to run Stage-1 first for "joint execution").
# Only the stage2 switch is a joint execution; an explicit CLI --stage stage2 keeps the legacy semantics
# (read only the most recent Stage-1 result), so the joint flag here is set only via the dictionary channel, leaving the original CLI logic unchanged.
MODE_PLAN = {
    "all":           ("all",           False),
    "stage1":        ("stage1",        False),
    "stage2":        ("stage2",        True),
    "stage1_only":   ("stage1_only",   False),
    "all_local":     ("all_local",     False),
    "agent_prepare": ("agent_prepare", False),
    "agent_collect": ("agent_collect", False),
}
STAGE_CHOICES = tuple(MODE_PLAN)      # = choices for --stage, single source of truth

# ---- Remaining parameters used when running directly in PyCharm (modes are not in this dict, see MODE_SWITCHES) ----
PYCHARM_DEFAULTS = dict(
    sota="config/sota.yaml",
    model="st075",
    ckpt="",
    tag="",
    from_scores="",
    from_stage1="",
    infer=False,
    device="",
    stage1_limit=0,          # 0 = all 1428 graphs
    limit=3,                 # Stage-2 processes only 3 graphs, for quick self-checks
    langs="zh,en",
    variant="full",
    no_llm=True,             # Set to False to actually call local ollama
    llm_model="",
    ollama_url="",
    with_graphs=False,
    dry_run=False,
    prompt_models=None,
    prompt_mode="both",
    selection="all_with_cand",
    answer_model="",
    agent_list=False,
    no_cache=False,
    force=False,
    set=[],
    # ---- Stage 1 only mode (stage1_only) ----
    test_data=[],            # Paths to circuit datasets under test, repeatable; accepts name=path / DID / npz directory
    dids="",                 # Short DIDs for built-in test sets, comma-separated
    out_dir="",              # Output directory for the two Markdown reports
    name="",                 # Filename prefix (default record_<tag>)
    hidden=None,             # Architecture parameter; None = take from config/model/<name>.yaml::arch
    layer_num=None,
    ffn=None,
    force_beta=None,
    pure_threshold=None,
    limit_graphs=0,          # Take only the first N graphs from each dataset (for pipeline self-checks)
)


def build_parser():
    p = argparse.ArgumentParser("trojanScope two-stage pipeline")
    p.add_argument("--stage", choices=list(STAGE_CHOICES),
                   default=None,
                   help="When explicitly specified, overrides MODE_SWITCHES; stage1_only = run Stage 1 only "
                        "and emit two Markdown per-circuit reports")
    p.add_argument("--sota", default=None, help="Path to the SOTA configuration")
    p.add_argument("--model", default=None, help="Model name st075/st085 or path to a yaml file")
    p.add_argument("--ckpt", default="", help="Override the checkpoint path")
    p.add_argument("--tag", default="", help="Identifier for this run (determines the output subdirectory)")
    p.add_argument("--from-scores", default="", help="Stage-1 directly reuses this score directory")
    p.add_argument("--from-stage1", default="", help="Stage-2 reads the specified Stage-1 result directory")
    p.add_argument("--infer", action="store_true", help="Stage-1 actually runs a model forward pass (needs a free GPU)")
    p.add_argument("--device", default="", help="Forward device, e.g. cuda:5")
    p.add_argument("--stage1-limit", type=int, default=None, help="Maximum number of Stage-1 graphs (0 = all)")
    p.add_argument("--limit", type=int, default=None, help="Maximum number of Stage-2 graphs (0 = all)")
    p.add_argument("--langs", default=None, help="Prompt languages, comma-separated, e.g. zh,en")
    p.add_argument("--variant", default=None, help="Prompt variant full/no_cot/no_shot/...")
    p.add_argument("--llm", dest="no_llm", action="store_false", default=None,
                   help="Enable the local LLM (default per sota.yaml)")
    p.add_argument("--no-llm", dest="no_llm", action="store_true", default=None,
                   help="Disable the LLM and use the keep-original-decision baseline")
    p.add_argument("--llm-model", default=None, help="ollama model name")
    p.add_argument("--ollama-url", default=None, help="ollama /api/generate address")
    p.add_argument("--with-graphs", action="store_true", default=None,
                   help="Build full subgraph context from PyG gate names/features (lightweight by default)")
    p.add_argument("--dry-run", action="store_true", help="Only print the configuration and commands")
    # ---- New verification flow (llmVerification/pipeline) ----
    p.add_argument("--prompt-models", default=None,
                   help="Comma-separated; each model has a full prompt set under prompts/{local,agent}/<model>/")
    p.add_argument("--prompt-mode", choices=["both", "local", "agent"], default=None)
    p.add_argument("--selection", choices=["all_with_cand", "sample"], default=None)
    p.add_argument("--answer-model", default=None, help="Model label used when collecting Agent answers")
    p.add_argument("--agent-list", action="store_true", help="Only list Agent answering progress")
    p.add_argument("--no-cache", action="store_true", help="Disable the ollama disk cache")
    p.add_argument("--force", action="store_true", help="Ignore existing answers and re-invoke")
    p.add_argument("--set", action="append", default=None, help="Override configuration a.b=value")
    # ---- Stage 1 only mode (stage1_only) ----
    p.add_argument("--test-data", action="append", default=None,
                   help="Circuit dataset to test: PyG directory / DID / *.npz score directory / manifest file; "
                        "can be repeated or comma-separated, supports name=path to set the table name")
    p.add_argument("--dids", default=None, help="Built-in test-set DIDs, comma-separated; default = fixed 1428-graph test set")
    p.add_argument("--out-dir", default=None, help="Output directory for the two Markdown reports")
    p.add_argument("--name", default=None, help="Filename prefix (default record_<tag>)")
    p.add_argument("--hidden", type=int, default=None, help="Architecture hidden size (default from model.yaml)")
    p.add_argument("--layer-num", type=int, default=None, help="Architecture transformer_layer")
    p.add_argument("--ffn", type=int, default=None, help="Architecture dim_feedforward")
    p.add_argument("--force-beta", type=float, default=None, help="Beta of St at runtime (default from model.yaml)")
    p.add_argument("--pure-threshold", type=float, default=None,
                   help="Pure-model threshold (default from sota.yaml::pure_threshold)")
    p.add_argument("--limit-graphs", type=int, default=None,
                   help="Take only the first N graphs from each dataset (pipeline self-check only, metrics not publishable)")
    return p


def validate_mode_switches(switches=None):
    """Validate the mode-switch dictionary and return the single enabled mode name; on invalid input, print a hint and block execution.

    Rules: keys must correspond one-to-one with existing --stage modes; values must be boolean; at most one True;
           all-False is also disallowed (no executable mode). All channels (PyCharm / CLI) are validated first.
    """
    sw = MODE_SWITCHES if switches is None else switches
    valid = list(STAGE_CHOICES)
    hint = ("Please keep only one True in MODE_SWITCHES at the top of the file (set all others to False) and rerun;\n"
            "         the command line --stage <mode> can temporarily override the dictionary, but the dictionary itself must still satisfy mutual exclusion.")

    missing = [k for k in valid if k not in sw]
    if missing:
        raise SystemExit("[mode switch missing] MODE_SWITCHES lacks existing modes: %s\n"
                         "         Please add them; available modes: %s"
                         % (", ".join(missing), ", ".join(valid)))
    unknown = [k for k in sw if k not in valid]
    if unknown:
        raise SystemExit("[mode switch unknown key] %s is not an existing mode; available modes: %s"
                         % (", ".join(sorted(unknown)), ", ".join(valid)))
    bad = [k for k, v in sw.items() if not isinstance(v, bool)]
    if bad:
        raise SystemExit("[mode switch type error] Values must be boolean True/False; problematic keys: %s\n"
                         "         %s" % (", ".join(sorted(bad)), hint))
    on = [k for k in valid if sw[k]]
    if len(on) > 1:
        raise SystemExit("[mode switch conflict] At most one mode may be True at a time; "
                         "%d are currently enabled: %s\n         %s"
                         % (len(on), ", ".join(on), hint))
    if not on:
        raise SystemExit("[mode switch not enabled] MODE_SWITCHES is entirely False; there is no executable mode.\n"
                         "         Please set the mode you want to run to True (only one) and rerun.")
    return on[0]


def parse_args(argv=None):
    """Dual channel (command line + dictionary); mode source priority: explicit --stage > MODE_SWITCHES.

    * PyCharm no-argument run: all parameters come from PYCHARM_DEFAULTS, mode from MODE_SWITCHES;
    * Command-line run: an explicit --stage overrides the dictionary (original CLI behavior unchanged verbatim);
      when --stage is absent, the mode is also decided by the dictionary; all other parameters are still merged with defaults as before.
    """
    dict_mode = validate_mode_switches()          # Always validate mutual exclusion; a conflict blocks execution
    pycharm = (argv is None and len(sys.argv) == 1)
    if pycharm:
        d = dict(PYCHARM_DEFAULTS)
        explicit_stage = None
    else:
        a = build_parser().parse_args(argv)
        explicit_stage = a.stage                  # None = --stage not specified on the command line
        d = dict(PYCHARM_DEFAULTS)
        for k, v in vars(a).items():
            if v is not None:
                d[k] = v
    if explicit_stage:
        d["stage"] = explicit_stage
        d["mode_source"] = "CLI --stage %s (overrides dictionary)" % explicit_stage
        d["joint_stage2"] = False                 # CLI keeps legacy semantics: only reads the last Stage-1
    else:
        stage, joint = MODE_PLAN[dict_mode]
        d["stage"] = stage
        d["mode_source"] = "dictionary MODE_SWITCHES[%s]=True" % dict_mode
        d["joint_stage2"] = joint
    return argparse.Namespace(**d)


def use_model(cfg, name):
    if not name:
        return cfg
    m = CFG.load_model_config(name)
    cfg["model"] = m
    cfg["sota"]["sota"] = m["name"]
    cfg["sota"]["model_config"] = ("config/model/%s.yaml" % m["name"]
                                   if not str(name).endswith((".yaml", ".yml"))
                                   else str(name))
    cfg["_model_path"] = paths.resolve(cfg["sota"]["model_config"])
    cfg["_ckpt"] = paths.resolve(m.get("ckpt", "")) if m.get("ckpt") else ""
    return cfg


def default_tag(args, cfg):
    return args.tag or "%s_%s" % (cfg["model"]["name"],
                                  datetime.date.today().strftime("%Y%m%d"))


def show_config(cfg, args):
    print("=" * 78)
    print("trojanScope  sota=%s  model=%s  stage=%s" %
          (CFG.sota_name(cfg), cfg["model"]["name"], args.stage))
    print("  run mode     %s   source: %s" %
          (args.stage, getattr(args, "mode_source", "CLI")))
    print("  sota.yaml    %s" % paths.rel(cfg["_sota_path"]))
    print("  model.yaml   %s" % paths.rel(cfg["_model_path"]))
    print("  dataset.yaml %s" % paths.rel(cfg["_dataset_path"]))
    print("  ckpt         %s" % (paths.rel(cfg["_ckpt"]) if cfg["_ckpt"] else "(not set)"))
    print("  project root %s" % paths.ROOT)
    print("  data root    %s  (TND_ROOT)" % paths.rel(DB.pyg_root(cfg)))
    print("  frozen decision %s%s" % (cfg["sota"]["decision"],
                                 "" if DEC.is_default(cfg["sota"]["decision"])
                                 else "  [custom: diagnostic only, not publishable]"))
    print("=" * 78, flush=True)


def run_infer(cfg, args, out_dir, ckpt):
    """Run a forward pass inside the project (eval/infer.py), writing output to data/scores.

    Model definitions (core/), test-set loading (eval/dataset.py), and the dataset builder (dataset/)
    are all inside the project; PYTHONPATH includes only the project root, with no external workspace references.
    """
    arch = cfg["model"]["arch"]
    cargs = ["--ckpt", paths.resolve(ckpt),
             "--out", paths.resolve(out_dir),
             "--tag", cfg["model"]["tag"],
             "--hidden", str(arch["hidden"]),
             "--layer-num", str(arch["transformer_layer"]),
             "--ffn", str(arch["dim_feedforward"])]
    if args.device:
        cargs += ["--device", args.device]
    return runner.run("eval/infer.py", cargs, cfg=cfg, phase="dump",
                      dry_run=args.dry_run)


def run_stage1(args, cfg, tag):
    """Stage-1: node classification + record / summary table / five-column metrics."""
    from util import decision as D
    ckpt = args.ckpt or cfg["_ckpt"] or MODEL.find_bestloss(cfg)
    if not ckpt:
        raise SystemExit("[stage1] No checkpoint found; specify one with --ckpt or config/model/*.yaml")
    cfg["_ckpt"] = paths.resolve(ckpt)

    if args.infer:
        score_dir = os.path.join(cfg["_paths"]["scores"], cfg["model"]["tag"] + "_infer")
        run_infer(cfg, args, score_dir, ckpt)
    else:
        score_dir = (args.from_scores or
                     os.path.join(cfg["_paths"]["scores"], cfg["model"]["tag"]))
        if not os.path.isdir(paths.resolve(score_dir)):
            score_dir = MODEL.score_cache_dir(cfg)
        print("[stage1] Reusing node scores (= one forward result of that checkpoint): %s"
              % paths.resolve(score_dir), flush=True)

    gs = scores.load_graphs(score_dir, limit=args.stage1_limit)
    if not gs:
        raise SystemExit("[stage1] Score directory is empty: %s" % score_dir)
    n_expected = cfg["sota"]["runtime"]["n_test_graphs"]
    if not args.stage1_limit and len(gs) != n_expected:
        print("[stage1][WARN] npz=%d != %d; counting by the actual number of graphs" % (len(gs), n_expected))
    out_dir = os.path.join(cfg["_paths"]["stage1_out"], tag)
    paths.ensure(out_dir)
    scores.link_scores(score_dir, out_dir)
    d = D.normalize(cfg["sota"]["decision"])

    def frozen_fn(g):
        m, _, b = D.decide(g["s"], g["ei"], d)
        return m, b

    results = {}
    for mode, fn in (
        ("frozen", frozen_fn),
        ("pure", lambda g: (D.pure(g["s"], cfg["sota"]["pure_threshold"]), 0)),
    ):
        per = metrics.build_rows(gs, cfg, fn)
        results[mode] = metrics.write_report(os.path.join(out_dir, mode), per, cfg,
                                             title="%s / Stage-1 / %s" % (tag, mode))
    publishable = D.is_default(cfg["sota"]["decision"])
    scores.write_manifest(out_dir, score_dir, cfg,
                          {"n_graphs_used": len(gs), "tag": tag,
                           "infer": bool(args.infer), "results": results,
                           "publishable": publishable,
                           "note": ("Frozen decision uses the paper's default value" if publishable else
                                    "Frozen decision overridden: diagnostic only, not publishable, not backfilled into tables")})
    cc = results["frozen"]["crosscheck"]
    print("\n--- Stage-1 frozen decision (aligned with BANDSUMMARY) ---")
    print("meanFPR=%.5f  allR=%.2f  allP=%.2f  TriF1=%.2f  GDR=%.2f"
          % (cc["meanFPR_macro_by_fname"], cc["allR"], cc["allP"],
             cc["TriF1"], cc["GDR_graph"]))
    print("--- FPR: three definitions ---")
    print("macro=%.5f  pooled=%.5f  FP_abs=%d  top1=%.1f%%"
          % (cc["meanFPR_macro_by_fname"], cc["pooledFPR"],
             cc["FP_abs_benign"], cc["top1_share"]))
    print("[stage1] DONE -> %s\n" % paths.rel(out_dir))
    return out_dir


def run_stage1_only(args, cfg, tag):
    """Stage 1 only: weights + architecture + paths to the circuit datasets under test -> two Markdown per-circuit reports.

    Differences from run_stage1
    ---------------------------
    * Does not write stage1.json / summary tables / the BANDSUMMARY five columns, nor trigger any Stage-2 step;
    * Statistics and formatting are handled solely by eval/stage1_report.py, without calling util/metrics.py;
    * The test set is given by --test-data / --dids / --from-scores, falling back to the fixed 1428 graphs only when absent.
    """
    from util import decision as D

    ckpt = args.ckpt or cfg["_ckpt"] or MODEL.find_bestloss(cfg)
    arch = cfg["model"].get("arch") or {}
    hp = cfg["model"].get("hyperparams") or {}
    hidden = int(args.hidden if args.hidden is not None else arch.get("hidden", 96))
    layer = int(args.layer_num if args.layer_num is not None
                else arch.get("transformer_layer", 8))
    ffn = int(args.ffn if args.ffn is not None else arch.get("dim_feedforward", 1024))
    beta = float(args.force_beta if args.force_beta is not None
                 else hp.get("beta_eval_force", 2.0))
    pure_thr = float(args.pure_threshold if args.pure_threshold is not None
                     else cfg["sota"].get("pure_threshold", 0.99))
    d = D.normalize(cfg["sota"]["decision"])
    rec_root = cfg["_paths"].get("train_record") or paths.resolve("train/record")
    out_dir = paths.resolve(args.out_dir or os.path.join(rec_root, "stage1_only", tag))
    name = args.name or ("record_%s" % tag)
    if not args.dry_run:
        paths.ensure(out_dir)

    cargs = ["--ckpt", paths.resolve(ckpt) if ckpt else "",
             "--out-dir", out_dir, "--name", name, "--tag", tag,
             "--hidden", str(hidden), "--layer-num", str(layer), "--ffn", str(ffn),
             "--force-beta", str(beta), "--pure-threshold", str(pure_thr),
             "--decision-json", json.dumps(dict(d), ensure_ascii=False)]
    if args.device:
        cargs += ["--device", args.device]
    if args.from_scores:
        cargs += ["--from-scores", paths.resolve(args.from_scores)]
    for spec in (args.test_data or []):
        cargs += ["--test-data", str(spec)]
    if args.dids:
        cargs += ["--dids", str(args.dids)]
    if not (args.from_scores or args.test_data or args.dids):
        dids = (cfg.get("dataset") or {}).get("test", {}).get("dids", {}) or {}
        ids = ",".join(str(k) for k in sorted(dids))
        if ids:
            cargs += ["--dids", ids]
            print("[stage1_only] No test-set path given; falling back to fixed test-set DID %s" % ids,
                  flush=True)
        else:
            raise SystemExit("[stage1_only] Requires --test-data / --dids / --from-scores")
    if args.limit_graphs:
        cargs += ["--limit-graphs", str(args.limit_graphs)]
    ds = cfg.get("dataset") or {}
    ds_order = [cname for _, cname in ds.get("table2_order", [])] + \
               list(ds.get("benign_names", []))
    if ds_order:
        cargs += ["--dataset-order", ",".join(ds_order)]
    if not (args.from_scores or ckpt):
        raise SystemExit("[stage1_only] Requires --ckpt or a ckpt in config/model/*.yaml")

    print("[stage1_only] ckpt=%s arch=H%d/L%d/FFN%d beta=%.2f pure>=%.4f"
          % (paths.rel(ckpt) if ckpt else "(reuse scores)", hidden, layer, ffn, beta, pure_thr),
          flush=True)
    runner.run("eval/stage1_only.py", cargs, cfg=cfg, phase="dump",
               dry_run=args.dry_run)
    if args.dry_run:
        return out_dir
    print("[stage1_only] DONE -> %s" % paths.rel(out_dir))
    print("  %s_decide.md  /  %s_pure.md  (the two definitions are kept strictly separate)" % (name, name))
    return out_dir


def find_stage1_dir(cfg, preferred):
    """When running Stage-2 / ablation variants standalone, fall back to the most recent complete Stage-1 result."""
    import glob
    base = cfg["_paths"]["stage1_out"]
    need = cfg["sota"]["runtime"]["n_test_graphs"]
    cands = []
    for p in glob.glob(os.path.join(base, "*", "stage1.json")):
        try:
            with open(p, "r", encoding="utf-8") as fh:
                d = json.load(fh)
            cands.append((d.get("n_graphs_used", 0), os.path.getmtime(p),
                          os.path.dirname(p)))
        except Exception:
            continue
    full = [c for c in cands if c[0] >= need]
    pool = full or cands                      # Prefer complete 1428-graph runs, then the most recent
    return max(pool, key=lambda x: x[1])[2] if pool else preferred


def run_stage2(args, cfg, tag, stage1_dir=None):
    """Stage-2: prompt construction -> local LLM correction -> re-statistics."""
    from llmVerification.prompt_builder import PromptBuilder
    from llmVerification.local_llm import LocalLLM
    from llmVerification.result_analyzer import ResultAnalyzer
    from util import decision as D

    st1 = args.from_stage1 or stage1_dir or os.path.join(cfg["_paths"]["stage1_out"], tag)
    if not os.path.isfile(os.path.join(paths.resolve(st1), "stage1.json")):
        fallback = find_stage1_dir(cfg, st1)
        print("[stage2] No Stage-1 result found for %s; falling back to %s"
              % (paths.rel(st1), paths.rel(fallback)), flush=True)
        st1 = fallback
    man = scores.read_manifest(st1)
    gs = scores.load_graphs(man["score_dir"], limit=args.limit)
    if not gs:
        raise SystemExit("[stage2] Stage-1 scores are empty: %s" % man["score_dir"])
    langs = [x.strip() for x in (args.langs or "zh,en").split(",") if x.strip()]
    no_llm = args.no_llm
    if no_llm is None:
        no_llm = bool(cfg["sota"]["stage2"].get("no_llm", False))
    pb = PromptBuilder(cfg, variant=args.variant, langs=langs,
                       with_graphs=bool(args.with_graphs))
    llm = LocalLLM(cfg, model=args.llm_model or None, url=args.ollama_url or None,
                   no_llm=no_llm)
    an = ResultAnalyzer(cfg)
    d = D.normalize(cfg["sota"]["decision"])
    print("[stage2] n=%d  langs=%s  variant=%s  llm=%s"
          % (len(gs), langs, pb.variant, "RuleOnly(keep original decision)" if no_llm else llm.model),
          flush=True)

    rows, prompt_index = [], []
    for gi, g in enumerate(gs):
        gnn_pred, b = D.decide(g["s"], g["ei"], d)[0], 0
        if args.with_graphs:
            ctx, name_to_id, cstat = pb.build_full_context(g, gnn_pred, {})
        else:
            ctx, name_to_id, cstat = pb.build_context(g, gnn_pred)
        files = pb.build(g["name"] + "__" + g["npz"].replace(".npz", ""),
                         ctx, name_to_id, langs=langs, tag=tag)
        res = llm.correct(open(files[langs[0]], "r", encoding="utf-8").read())
        verdicts, pinfo = an.parse(res["text"])
        llm_pred, applied, fstat = an.apply(gnn_pred, name_to_id, verdicts)
        rows.append(dict(circuit=g["name"] + "__" + g["npz"],
                         family=g["name"].split("_")[0],
                         y=g["y"], gnn_pred=gnn_pred.astype(np_dtype()),
                         llm_pred=llm_pred.astype(np_dtype()),
                         n_applied=len(applied), n_verdicts=len(verdicts),
                         b=int(b), llm_ok=res["ok"], llm_mode=res["mode"],
                         context_mode=cstat.get("context_mode")))
        prompt_index.append(dict(circuit=rows[-1]["circuit"], files=files,
                                 n_context=cstat.get("n_context", 0),
                                 n_candidates=cstat.get("n_candidates", 0)))
        if (gi + 1) % 10 == 0:
            print("  processed %d/%d" % (gi + 1, len(gs)), flush=True)

    summary = an.analyze(rows, tag=tag)
    out = an.write(summary, [{k: v for k, v in r.items()
                              if k not in ("y", "gnn_pred", "llm_pred")}
                             for r in rows], tag=tag,
                   extra={"llm": llm.describe(), "prompt_variant": pb.variant,
                          "langs": langs, "stage1": paths.rel(st1),
                          "n_graphs": len(rows)})
    with open(os.path.join(out, "prompt_index.json"), "w", encoding="utf-8") as fh:
        json.dump(prompt_index, fh, ensure_ascii=False, indent=2)
    s1, s2 = summary["stage1_macro"], summary["stage2_macro"]
    print("\n--- Stage-2 final statistics (macro average) ---")
    print("Stage-1 F1=%.2f%%  FPR=%.4f%%  |  Stage-2 F1=%.2f%%  FPR=%.4f%%"
          % (100 * float(s1.get("F1", 0)), 100 * float(s1.get("FPR", 0)),
             100 * float(s2.get("F1", 0)), 100 * float(s2.get("FPR", 0))))
    print("[stage2] DONE -> %s" % paths.rel(out))
    return out


def prompt_models_of(args):
    """List of models to evaluate: --prompt-models is comma-separated; if absent, use the config default."""
    from llmVerification.pipeline import config as PC
    return (PC.model_list(getattr(args, "prompt_models", None))
            or PC.model_list(PC.DEFAULTS["prompt_models"]))


def verifier_opts(args, stage1_dir=None, prompt_mode=None):
    """Organize CLI arguments into pipeline opts; the Stage-1 score directory is passed explicitly."""
    opts = dict(
        tag=getattr(args, "tag", "") or "en_verifier",
        score_dir="",
        prompt_mode=prompt_mode or getattr(args, "prompt_mode", None) or "both",
        prompt_models=getattr(args, "prompt_models", None),
        selection=getattr(args, "selection", None),
        n_per_family=getattr(args, "n_per_family", None),
        sample_seed=getattr(args, "sample_seed", None),
        limit=getattr(args, "limit", None),
        stage1_limit=getattr(args, "stage1_limit", None),
        llm_model=getattr(args, "llm_model", None),
        answer_model=getattr(args, "answer_model", None),
        force=bool(getattr(args, "force", False)),
        list_only=bool(getattr(args, "agent_list", False)),
        use_cache=not bool(getattr(args, "no_cache", False)))
    if stage1_dir:
        opts["score_dir"] = scores.read_manifest(stage1_dir)["score_dir"]
    return opts


def run_stage2_prepare(args, cfg, tag, stage1_dir=None, prompt_mode="both"):
    """Stage-1 results -> two kinds of English prompts written to disk (no LLM calls, no GPU)."""
    from llmVerification.pipeline import prepare
    st1 = stage1_dir or args.from_stage1 or os.path.join(
        cfg["_paths"]["stage1_out"], tag)
    if not os.path.isfile(os.path.join(paths.resolve(st1), "stage1.json")):
        st1 = find_stage1_dir(cfg, st1)
    opts = verifier_opts(args, st1, prompt_mode)
    opts["tag"] = tag or opts["tag"]
    return prepare.run(cfg, opts)


def run_stage2_local(args, cfg, tag, model=None):
    """Read prompts/local/<model>/<tag> -> local open-source LLM -> answers -> statistics (local closed loop)."""
    from llmVerification.pipeline import run_local
    opts = verifier_opts(args)
    opts["tag"] = tag or opts["tag"]
    if model:
        opts["llm_model"] = model
    return run_local.run(cfg, opts)


def run_agent_collect(args, cfg, tag):
    """After all Agents have answered, read the answer sections -> analyze -> output final results."""
    from llmVerification.pipeline import collect_agent
    opts = verifier_opts(args)
    opts["tag"] = tag or opts["tag"]
    if not opts.get("answer_model"):
        opts["answer_model"] = prompt_models_of(args)[0]
    return collect_agent.run(cfg, opts)


def np_dtype():
    import numpy as np
    return np.int8


def main(argv=None):
    args = parse_args(argv)
    cfg = CFG.load_sota(args.sota, overrides=args.set)
    use_model(cfg, args.model)
    tag = default_tag(args, cfg)
    show_config(cfg, args)
    if args.stage == "stage1_only":
        # A dry run still prints the resolved commands and environment, so the test-set paths can be checked first
        run_stage1_only(args, cfg, tag)
        return 0
    if args.dry_run:
        print("[dry-run] No stage was executed")
        return 0
    # With dictionary stage2=True, run jointly: first let the model produce Stage-1 classification results, then hand them to
    # run_stage2 to sequentially complete prompt construction and LLM correction; CLI --stage stage2 is unaffected.
    joint = bool(getattr(args, "joint_stage2", False))
    if joint:
        print("[mode] stage2 = joint execution: Stage-1 classification results -> prompt -> LLM", flush=True)
        if args.no_llm:
            print("[mode][WARN] PYCHARM_DEFAULTS.no_llm=True, so the LLM takes the 'keep original decision' baseline; "
                  "to actually call ollama, set it to False and configure llm_model", flush=True)
    st1 = None
    if args.stage in ("all", "stage1", "all_local", "agent_prepare") or \
            (args.stage == "stage2" and joint):
        st1 = run_stage1(args, cfg, tag)
    if args.stage in ("all", "stage2"):
        run_stage2(args, cfg, tag, st1)
    if args.stage == "all_local":
        run_stage2_prepare(args, cfg, tag, st1, prompt_mode="local")
        for m in prompt_models_of(args):
            run_stage2_local(args, cfg, tag, model=m)
    if args.stage == "agent_prepare":
        run_stage2_prepare(args, cfg, tag, st1, prompt_mode="agent")
    if args.stage == "agent_collect":
        run_agent_collect(args, cfg, tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
