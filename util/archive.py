# -*- coding: utf-8 -*-
"""Model archiving: each tuning run creates a subdirectory named "date + tuning details"; source/config/hash are traceable.

Convention:
    model/<name>/<YYYY-MM-DD>__<detail>/
        bestloss.pth       copy of the weights
        meta.json          source, config, command, sha256, date, metrics (if any)
    model/<name>/latest.pth -> bestloss.pth in that subdirectory
"""
import datetime
import hashlib
import json
import os
import shutil

from . import paths


def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            b = fh.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def slug(detail):
    keep = []
    for ch in str(detail):
        keep.append(ch if (ch.isalnum() or ch in "-_+.") else "_")
    return "".join(keep).strip("_")


def archive_ckpt(src, name, detail, cfg=None, date=None, extra=None, force=False):
    """Copy the ckpt into the archive directory and write meta; return (directory, meta path)."""
    src = paths.resolve(src)
    if not os.path.isfile(src):
        raise FileNotFoundError("ckpt to archive does not exist: %s" % src)
    date = date or datetime.date.today().isoformat()
    folder = "%s__%s" % (date, slug(detail))
    dest_dir = paths.ensure(os.path.join("model", name, folder))
    dest = os.path.join(dest_dir, "bestloss.pth")
    if not (os.path.isfile(dest) and not force):
        shutil.copy2(src, dest)
    meta = dict(
        name=name, date=date, detail=detail, folder=folder,
        source=src, sha256=sha256(dest), size_bytes=os.path.getsize(dest),
        archived_at=datetime.datetime.now().isoformat(timespec="seconds"),
    )
    if cfg:
        meta["config"] = {
            "sota_yaml": cfg.get("_sota_path"),
            "model_yaml": cfg.get("_model_path"),
            "dataset_yaml": cfg.get("_dataset_path"),
            "arch": cfg["model"].get("arch"),
            "hyperparams": cfg["model"].get("hyperparams"),
            "decision": cfg["sota"].get("decision"),
        }
    if extra:
        meta.update(extra)
    mp = os.path.join(dest_dir, "meta.json")
    with open(mp, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)
    link = os.path.join(paths.resolve("model"), name, "latest.pth")
    if os.path.islink(link) or os.path.isfile(link):
        os.remove(link)
    os.symlink(os.path.relpath(dest, os.path.dirname(link)), link)
    return dest_dir, mp


def list_archives(name=None):
    root = paths.resolve("model")
    out = []
    for d in sorted(glob_safe(os.path.join(root, "**", "meta.json"))):
        with open(d, "r", encoding="utf-8") as fh:
            m = json.load(fh)
        if name and m.get("name") != name:
            continue
        m["meta_path"] = d
        out.append(m)
    return out


def glob_safe(pattern):
    import glob
    return glob.glob(pattern, recursive=True)


def _arch_base(name):
    """Strip the trailing _H<dim> from the architecture name to avoid duplication with an explicit H<dim> later."""
    import re
    return re.sub(r"_H\d+$", "", str(name))


def detail_from_cfg(cfg):
    """Generate a tuning-detail tag from the config: <arch>_H<width>_L<layers>[_FF<feedforward>]_DID<data>_<epochs>ep.

    Width/layers/FFN all come from the effective values in arch (not the strings in arch.name),
    so H/L/FF tuning arms under the same base architecture do not land in the same archive directory.
    """
    m = cfg["model"]
    a = m.get("arch", {})
    parts = [_arch_base(a.get("name", "arch")),
             "H%d" % int(a.get("hidden", 96)),
             "L%d" % int(a.get("transformer_layer", 8))]
    ff = int(a.get("dim_feedforward", 1024))
    if ff != 1024:
        parts.append("FF%d" % ff)
    parts.append("DID%d" % int(m["train_did"]))
    parts.append("%dep" % int(m["hyperparams"]["epochs_real"]))
    return "_".join(parts)
