# -*- coding: utf-8 -*-
"""Config loading: sota.yaml -> merge of the model/dataset sections + --set overrides.

Usage:
    cfg = load_sota()                       # default config/sota.yaml
    cfg = load_sota(overrides=["decision.M1=15"])
    env = build_env(cfg, phase="dump")      # full environment variables for training or export

2026-11-12 consolidation: the former config/legacy.yaml (the read-only reuse layer pointing to HT_Detection)
has been deleted. Netlist parsing, dataset construction, model definitions, and the training/export scripts
are all inside this project, so ``build_env`` only injects the project root and in-project data roots
(TND_* / TS_RESULT_DIR).
"""
import copy
import os

from . import paths

try:
    import yaml
except ImportError:                       # pragma: no cover - the remote GNN env ships PyYAML
    yaml = None


def load_yaml(path):
    p = paths.resolve(path)
    if not os.path.isfile(p):
        raise FileNotFoundError("Config file does not exist: %s" % p)
    if yaml is None:
        raise RuntimeError("PyYAML (pip install pyyaml) is required to read %s" % p)
    with open(p, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def _coerce(old, raw):
    if isinstance(old, bool):
        return str(raw).strip().lower() in ("1", "true", "yes", "on")
    if isinstance(old, int):
        return int(raw)
    if isinstance(old, float):
        return float(raw)
    if isinstance(old, list):
        parts = [x.strip() for x in str(raw).split(",") if x.strip()]
        try:
            return [int(x) for x in parts]
        except ValueError:
            try:
                return [float(x) for x in parts]
            except ValueError:
                return parts
    return raw


# Common shorthand -> real config path (supports both decision.M1=15 and sota.decision.M1=15)
_ALIAS_ROOTS = {
    "decision": "sota.decision",
    "stage2": "sota.stage2",
    "runtime": "sota.runtime",
    "paths": "sota.paths",
    "pure_threshold": "sota.pure_threshold",
}


def apply_overrides(cfg, specs):
    for spec in specs or []:
        if "=" not in spec:
            raise ValueError("--set must have the form a.b=value, got %r" % spec)
        key, raw = spec.split("=", 1)
        parts = key.strip().split(".")
        if parts[0] in _ALIAS_ROOTS and parts[0] not in cfg:
            parts = _ALIAS_ROOTS[parts[0]].split(".") + parts[1:]
        node = cfg
        for p in parts[:-1]:
            node = node.setdefault(p, {})
        node[parts[-1]] = _coerce(node.get(parts[-1]), raw)
    return cfg


def load_sota(path=None, overrides=None, root=None):
    """Load and merge the full config; return a dict with path fields resolved to absolute paths."""
    sota_path = paths.resolve(path or "config/sota.yaml", root)
    sota = load_yaml(sota_path)
    model = load_yaml(paths.resolve(sota["model_config"], root))
    dataset = load_yaml(paths.resolve(sota["dataset_config"], root))
    cfg = {
        "sota": sota,
        "model": model,
        "dataset": dataset,
        "legacy": {},                    # Backward-compatible legacy field: no external reuse layer anymore
        "_root": paths.ROOT,
        "_sota_path": sota_path,
        "_model_path": paths.resolve(sota["model_config"], root),
        "_dataset_path": paths.resolve(sota["dataset_config"], root),
    }
    apply_overrides(cfg, overrides)
    # Common absolute paths
    cfg["_paths"] = {k: paths.resolve(v, root) for k, v in sota.get("paths", {}).items()}
    cfg["_ckpt"] = paths.resolve(model.get("ckpt", ""), root) if model.get("ckpt") else ""
    return cfg


def load_model_config(name_or_path, root=None):
    """Load a single model config by name (st075/st085) or by yaml path."""
    p = name_or_path
    if not str(p).endswith((".yaml", ".yml")):
        p = os.path.join("config", "model", "%s.yaml" % p)
    return load_yaml(paths.resolve(p, root))


def data_env(cfg):
    """In-project data roots -> environment variables (shared by the dataset builder and training/export)."""
    ds = cfg.get("dataset") or {}
    pyg = paths.resolve(ds.get("pyg_root", "data/pyg"))
    merge = paths.resolve(ds.get("merge_root", "data/merge"))
    netl = paths.resolve(ds.get("netlist_root", "data/netlists"))
    embed = paths.resolve(ds.get("embed_model", "data/models/minilm"))
    return {
        "TND_ROOT": pyg if pyg.endswith("/") else pyg + "/",
        "TND_MERGE_ROOT": merge if merge.endswith("/") else merge + "/",
        "TND_NETLIST_ROOT": netl,
        "TS_LLM_MODEL_DIR": embed,
    }


def build_env(cfg, phase="train", extra=None):
    """Build the environment for the training/export subprocess.

    External leftover TS_/V2_/V4_/EXP_/TND_ variables are cleared to avoid environment contamination;
    the recipe comes verbatim from env_train / env_dump in config/model/<name>.yaml;
    data roots are injected by data_env() (all pointing to in-project data/).
    """
    prefixes = ("TS_", "V2_", "V4_", "EXP_", "TND_")
    thread_vars = ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS")
    env = {k: v for k, v in os.environ.items()
           if not (k.startswith(prefixes) or k in thread_vars or k == "PYTHONPATH")}
    # Self-contained within the project: PYTHONPATH includes only the project root (core/, dataset/, eval/, train/, util/ all live under it)
    env["PYTHONPATH"] = paths.ROOT
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.update(data_env(cfg))
    env["TS_RESULT_DIR"] = paths.resolve("train/runs") + "/"
    key = "env_dump" if phase == "dump" else "env_train"
    env.update({str(k): str(v) for k, v in cfg["model"].get(key, {}).items()})
    # Structural dimensions always follow the effective values in arch, avoiding "training changes H/L while export still uses old values"
    # which would cause a load_state_dict size mismatch or a silent mismatch.
    arch = cfg["model"].get("arch") or {}
    for env_key, arch_key, dflt in (("V4_LAYER_NUM", "transformer_layer", 8),
                                    ("V4_HIDDEN", "hidden", 96),
                                    ("V4_FFN", "dim_feedforward", 1024)):
        if arch.get(arch_key) is not None:
            env[env_key] = str(int(arch[arch_key]))
        elif env_key not in env:
            env[env_key] = str(dflt)
    if extra:
        env.update({str(k): str(v) for k, v in extra.items()})
    return env


def decision(cfg):
    """Frozen-decision parameters (dict)."""
    return copy.deepcopy(cfg["sota"].get("decision", {}))


def is_paper_default_decision(cfg):
    from .decision import FROZEN_DEFAULT
    d = decision(cfg)
    return all(float(d.get(k, -1)) == float(v) for k, v in FROZEN_DEFAULT.items())


def sota_name(cfg):
    return cfg["sota"].get("sota", cfg["model"].get("name", "sota"))


def short_summary(cfg):
    return {
        "sota": sota_name(cfg),
        "model_config": paths.rel(cfg["_model_path"]),
        "dataset_config": paths.rel(cfg["_dataset_path"]),
        "ckpt": paths.rel(cfg["_ckpt"]) if cfg["_ckpt"] else "",
        "decision": decision(cfg),
        "pure_threshold": cfg["sota"].get("pure_threshold", 0.99),
    }
