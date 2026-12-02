#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""trainer.py — Model-tuning training entry point (the only entry point under train/).

Responsibilities: load config/model/<name>.yaml + config/dataset/*.yaml + config/sota.yaml,
reuse the original workspace training script read-only via util.bridge, then archive bestloss under
model/ by "date + tuning details", and write training/testing results into train/record/.

CLI:
    python train/trainer.py --model st075 --device 3
    python train/trainer.py --model st085 --dry-run
    python train/trainer.py --model st075 --eval-only --device 5
    python train/trainer.py --set model.hyperparams.epochs_arg=101 --dry-run

PyCharm:
    Just click Run (with no arguments). In that case PYCHARM_DEFAULTS at the top of the file is used;
    by default dry_run=True only prints commands; set dry_run to False to actually train.
"""
import argparse
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from util import archive, config as CFG, metrics, model as MODEL, paths, scores  # noqa: E402

# ---- Parameters used when running directly in PyCharm (edit here, no command line needed) -----------------
PYCHARM_DEFAULTS = dict(
    model="st075",
    sota="config/sota.yaml",
    device=3,
    dry_run=True,          # Set to False to actually start training (~1.5 h)
    eval_only=False,
    eval_after=False,
    tag="",
    epochs=None,
    train_dids=None,
    no_archive=False,
    set=[],
)


def build_parser():
    p = argparse.ArgumentParser("trojanScope train/trainer.py")
    p.add_argument("--model", default=None, help="Model name st075/st085 or path to config/model/*.yaml")
    p.add_argument("--sota", default=None, help="SOTA configuration file (default config/sota.yaml)")
    p.add_argument("--device", type=int, default=None, help="Training GPU index")
    p.add_argument("--tag", default="", help="Override the training tag (affects ckpt and score-cache names)")
    p.add_argument("--epochs", type=int, default=None, help="Override --epochs (changing the epoch count requires a separate control with the same count)")
    p.add_argument("--train-dids", default="", help="Override training DIDs, comma-separated")
    p.add_argument("--dry-run", action="store_true", help="Only print commands, do not execute")
    p.add_argument("--eval-only", action="store_true", help="Skip training; only export scores from an existing ckpt and evaluate")
    p.add_argument("--eval-after", action="store_true", help="Automatically export and evaluate after training")
    p.add_argument("--reuse-scores", action="store_true",
                   help="Skip export when data/scores/<tag> already has 1428 graphs, and evaluate directly")
    p.add_argument("--no-archive", action="store_true", help="Do not archive the ckpt")
    p.add_argument("--set", action="append", default=[], help="Override configuration, e.g. a.b=value")
    return p


def parse_args(argv=None):
    if argv is None and len(sys.argv) == 1:      # Click Run in PyCharm
        return argparse.Namespace(**PYCHARM_DEFAULTS)
    return build_parser().parse_args(argv)


def use_model(cfg, name):
    """Switch cfg to the specified model configuration (also updating the sota pointer and ckpt)."""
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


def write_record(out_dir, cfg, cmd, phase, extra=None):
    p = paths.ensure(out_dir)
    doc = dict(phase=phase, at=datetime.datetime.now().isoformat(timespec="seconds"),
               model=cfg["model"]["name"], tag=cmd_tag(cfg),
               sota_yaml=cfg["_sota_path"], model_yaml=cfg["_model_path"],
               dataset_yaml=cfg["_dataset_path"], ckpt=cfg.get("_ckpt", ""),
               command=" ".join(cmd) if isinstance(cmd, (list, tuple)) else str(cmd),
               env_train=MODEL.env_summary(cfg, "train"),
               env_dump=MODEL.env_summary(cfg, "dump"))
    if extra:
        doc.update(extra)
    with open(os.path.join(p, "run_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
    return os.path.join(p, "run_meta.json")


def cmd_tag(cfg):
    return cfg["model"].get("tag", cfg["model"]["name"])


def run_eval(cfg, ckpt, out_dir, tag=None, dry_run=False, reuse_scores=False, device=""):
    """Export 1428 npz files (project-local data/scores/<tag>) plus two reports: frozen decision / pure model."""
    from util import decision as DEC
    tag = tag or cmd_tag(cfg)
    exp_n = int(cfg["sota"]["runtime"]["n_test_graphs"])
    if os.environ.get("TS_SKIP_AES") == "1":
        # The text-ablation batch removes the AES family (DID 317, 65 graphs) => expected graph count drops accordingly
        exp_n -= int(cfg["sota"]["runtime"].get("n_skip_aes_graphs", 65))
    score_dir = os.path.join("data", "scores", tag)
    n_have = 0
    if os.path.isdir(paths.resolve(score_dir)):
        n_have = len([f for f in os.listdir(paths.resolve(score_dir)) if f.endswith(".npz")])
    if reuse_scores and n_have == exp_n:
        print("[trainer] Reusing existing score cache %s (%d graphs)" % (score_dir, n_have))
    else:
        MODEL.infer_command(cfg, ckpt=ckpt, out_dir=score_dir, tag=tag,
                            device=device, dry_run=dry_run)
    if dry_run:
        return {}
    gs = scores.load_graphs(score_dir)
    if len(gs) != exp_n:
        raise RuntimeError("Exported npz %d != %d; evaluation is not allowed" % (len(gs), exp_n))
    d = DEC.normalize(cfg["sota"]["decision"])

    def frozen_fn(g):
        m, _, b = DEC.decide(g["s"], g["ei"], d)
        return m, b

    out = {}
    for mode, fn in (("frozen", frozen_fn),
                     ("pure", lambda g: (DEC.pure(g["s"], cfg["sota"]["pure_threshold"]), 0))):
        per = metrics.build_rows(gs, cfg, fn)
        out[mode] = metrics.write_report(os.path.join(out_dir, mode), per, cfg,
                                         title="%s / %s" % (tag, mode))
        print("[trainer] %-6s %s" % (mode, metrics.brief(out[mode]["crosscheck"])))
    with open(os.path.join(paths.ensure(out_dir), "eval_summary.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    return out


def main(argv=None):
    a = parse_args(argv)
    cfg = CFG.load_sota(a.sota, overrides=a.set)
    use_model(cfg, a.model)
    if a.epochs:
        cfg["model"]["hyperparams"]["epochs_arg"] = int(a.epochs)
    dids = [int(x) for x in a.train_dids.split(",") if x.strip()] or None
    tag = a.tag or cmd_tag(cfg)
    date = datetime.date.today().isoformat()
    detail = archive.detail_from_cfg(cfg)
    rec = os.path.join("train", "record", "%s__%s" % (date, tag))
    print("[trainer] model=%s  tag=%s  sota=%s  device=%s  dry_run=%s"
          % (cfg["model"]["name"], tag, CFG.sota_name(cfg), a.device, a.dry_run))
    print("[trainer] config: %s | %s" % (paths.rel(cfg["_model_path"]),
                                         paths.rel(cfg["_dataset_path"])))

    if a.eval_only:
        ckpt = cfg["_ckpt"] or MODEL.find_bestloss(cfg)
        if not ckpt:
            raise SystemExit("[trainer] No ckpt found; specify one with --model / --set")
        print("[trainer] eval-only ckpt = %s" % ckpt)
        r = run_eval(cfg, ckpt, rec, tag=tag, dry_run=a.dry_run,
                     reuse_scores=a.reuse_scores, device=a.device)
        write_record(rec, cfg, "eval-only", "eval_only", {"results": r})
        return 0

    cmd, _ = MODEL.train_command(cfg, device=a.device or 0, tag=tag,
                                 train_dids=dids, dry_run=a.dry_run)
    write_record(rec, cfg, cmd, "train")
    if a.dry_run:
        print("[trainer] dry-run complete (no training, no archiving)")
        return 0

    ckpt = MODEL.find_bestloss(cfg, tag=tag, train_dids=dids)
    if not ckpt:
        raise RuntimeError("Training finished but no bestloss ckpt was found")
    print("[trainer] bestloss = %s" % ckpt)
    extra = {"command": " ".join(cmd)}
    if not a.no_archive:
        dest, mp = archive.archive_ckpt(ckpt, cfg["model"]["name"], detail, cfg=cfg)
        print("[trainer] archive -> %s" % paths.rel(dest))
        extra["archive"] = paths.rel(dest)
        extra["archive_meta"] = paths.rel(mp)
    if a.eval_after:
        extra["results"] = run_eval(cfg, ckpt, rec, tag=tag,
                                    reuse_scores=a.reuse_scores, device=a.device)
    write_record(rec, cfg, cmd, "train_done", extra)
    print("[trainer] record -> %s" % paths.rel(rec))
    return 0


if __name__ == "__main__":
    sys.exit(main())
