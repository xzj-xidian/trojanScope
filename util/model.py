# -*- coding: utf-8 -*-
"""Model layer: architecture/hyperparameters/env -> training command, score export command, ckpt validation and archive location.

After consolidation all commands point to in-project scripts (train/train_sota_v2.py, eval/infer.py),
no longer calling HT_Detection through a bridge; weights and score caches are also inside the project:
    train/runs/<date>/...           training artifacts (bestloss / besttest / record.txt)
    model/<name>/<date>__<detail>/  archived weights
    data/scores/<tag>/              per-graph node-score npz files
"""
import glob
import os

from . import config as CFG
from . import paths
from . import runner


def arch_args(arch):
    """Translate the arch section of config/model/*.yaml into the structural parameters shared by training and export.

    Note: the underlying script `rnt_GNN(layer_num=L)` internally uses `n_blocks = L - 1`,
    so L=8 actually builds 7 LocalAttentionBlocks (consistent with the paper/model card).
    """
    a = arch or {}
    return dict(hidden=int(a.get("hidden", 96)),
                layer_num=int(a.get("transformer_layer", 8)),
                dim_feedforward=int(a.get("dim_feedforward", 1024)),
                transformer_head=int(a.get("transformer_head", 1)),
                encoder_layer=int(a.get("encoder_layer", 1)))


def runs_dir(cfg):
    """Root directory for training artifacts (where TS_RESULT_DIR points)."""
    return paths.resolve((cfg.get("_paths") or {}).get("runs", "train/runs"))


def train_command(cfg, device=0, tag=None, train_dids=None, dry_run=False):
    """Build and execute training according to config/model/*.yaml (in-project train/train_sota_v2.py)."""
    m = cfg["model"]
    hp = m.get("hyperparams", {})
    aa = arch_args(m.get("arch"))
    args = ["--epochs", str(hp.get("epochs_arg", 101)),
            "--hidden", str(aa["hidden"]),
            "--transformer_layer", str(aa["layer_num"]),
            "--dim_feedforward", str(aa["dim_feedforward"]),
            "--transformer_head", str(aa["transformer_head"]),
            "--encoder_layer", str(aa["encoder_layer"]),
            "--device", str(device),
            "--train-data"] + [str(d) for d in (train_dids or [m["train_did"]])] + \
           ["--tag", tag or m["tag"]]
    # Paired seed arms: pass --seed only when yaml explicitly provides seed_arg; otherwise omit it and keep the underlying default of 1234567,
    # so that already-completed st075/st085 arms do not acquire a hidden difference of "explicitly specified or not".
    seed_arg = hp.get("seed_arg")
    if seed_arg is not None:
        args += ["--seed", str(int(seed_arg))]
    return runner.run("train/train_sota_v2.py", args, cfg=cfg,
                      phase="train", dry_run=dry_run)


def infer_command(cfg, ckpt=None, out_dir=None, tag=None, device="", dry_run=False):
    """Run Stage-1 forward export in-project (eval/infer.py), writing artifacts to data/scores/<tag>.

    H / L / FFN are passed explicitly from arch, eliminating size mismatches such as "training uses H128 while export builds with H96".
    """
    ckpt = ckpt or cfg["_ckpt"]
    if not ckpt or not (dry_run or os.path.isfile(paths.resolve(ckpt))):
        raise FileNotFoundError("ckpt does not exist: %s" % ckpt)
    aa = arch_args(cfg["model"].get("arch"))
    tag = tag or cfg["model"]["tag"]
    out_dir = os.path.abspath(paths.resolve(out_dir or os.path.join("data", "scores", tag)))
    args = ["--ckpt", paths.resolve(ckpt),
            "--out", out_dir,
            "--layer-num", str(aa["layer_num"]),
            "--hidden", str(aa["hidden"]),
            "--ffn", str(aa["dim_feedforward"]),
            "--force-beta", str(cfg["model"].get("hyperparameters", {})
                                .get("beta_eval_force", 2.0)),
            "--tag", tag]
    if device:
        args += ["--device", str(device)]
    extra = {}
    if device:
        dev = str(device)
        extra["V4_GPU"] = dev if dev.startswith("cuda") else "cuda:%s" % dev
    return runner.run("eval/infer.py", args, cfg=cfg, phase="dump",
                      extra_env=extra, dry_run=dry_run)


def dump_command(cfg, ckpt=None, tag=None, dry_run=False, gpu=None):
    """Legacy alias: equivalent to infer_command (the old _dumpv2.py has been replaced by eval/infer.py)."""
    return infer_command(cfg, ckpt=ckpt, tag=tag, dry_run=dry_run,
                         device=("cuda:%s" % gpu) if gpu is not None else "")


def find_bestloss(cfg, tag=None, train_dids=None):
    """Find the latest bestloss ckpt under in-project train/runs (square brackets need glob.escape)."""
    m = cfg["model"]
    dids = train_dids or [m["train_did"]]
    pat = os.path.join(runs_dir(cfg), "*",
                       "train_sota_v2_%s_rnt_GNN_data%s_*_bestloss_cuda:*.pth"
                       % (tag or m["tag"], glob.escape(str(dids))))
    fs = sorted(glob.glob(pat), key=os.path.getmtime)
    return fs[-1] if fs else ""


def validate_ckpt(path, expected_keys=126, must_have=("exp_cls_w1", "exp_cls_w2")):
    """Lightweight self-check: keys / exp_cls branch / parameter count; does not use the GPU.

    When expected_keys=None the key count is not checked (changing H/L changes the number of keys).
    """
    import torch
    sd = torch.load(paths.resolve(path), map_location="cpu")
    return dict(path=paths.resolve(path), n_keys=len(sd),
                has_exp_cls=all(k in sd for k in must_have),
                n_params=sum(int(v.numel()) for v in sd.values() if hasattr(v, "numel")),
                keys_ok=(True if expected_keys is None else len(sd) == expected_keys))


def score_cache_dir(cfg, tag=None):
    """Directory of exported node scores: data/scores/<tag>."""
    return os.path.join(paths.resolve((cfg.get("_paths") or {}).get("scores", "data/scores")),
                        tag or cfg["model"]["tag"])


def env_summary(cfg, phase="train"):
    env = CFG.build_env(cfg, phase=phase)
    keep = ("TS_", "V2_", "V4_", "EXP_", "TND_")
    return {k: env[k] for k in sorted(env) if k.startswith(keep)}
