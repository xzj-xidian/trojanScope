# -*- coding: utf-8 -*-
"""util/runner.py -- in-project script executor (replacing the former read-only bridge layer bridge.py).

After consolidation, training / export / dataset construction scripts are all inside the project (train/, eval/, dataset/),
so this module only does three things: build the command, inject a clean environment, and set the working directory.
It no longer points to any external workspace nor imports other people's modules.
"""
import os
import subprocess
import sys

from . import config as CFG
from . import paths


def python_bin(cfg=None):
    """Use the current interpreter by default: the subprocess uses the same environment as the project launcher."""
    return (cfg or {}).get("python") or sys.executable


def script_path(rel):
    return os.path.join(paths.ROOT, rel)


def run(rel, args=None, cfg=None, phase="train", extra_env=None,
        dry_run=False, cwd=None):
    """Execute an in-project script <project root>/<rel>; return (cmd, env). Does not execute when dry_run is set."""
    cmd = [python_bin(cfg), "-u", script_path(rel)] + [str(a) for a in (args or [])]
    env = CFG.build_env(cfg or {}, phase=phase, extra=extra_env)
    cwd = cwd or paths.ROOT
    print("[run] cwd=%s" % cwd, flush=True)
    print("[run] %s" % " ".join(cmd), flush=True)
    if dry_run:
        print("[run] dry-run: not executed", flush=True)
        return cmd, env
    rc = subprocess.call(cmd, cwd=cwd, env=env)
    if rc != 0:
        raise RuntimeError("Script exit code %d: %s" % (rc, " ".join(cmd)))
    return cmd, env


def describe(cfg):
    from .config import short_summary
    return dict(project_root=paths.ROOT,
                data_env=CFG.data_env(cfg or {}),
                sota=short_summary(cfg or {}))
