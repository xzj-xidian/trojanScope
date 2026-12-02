#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R1-1(b) band-out test set: re-implant TRIT-TC / TRIT-TS triggers in St[0.65,0.75).

For a fixed subset of the third-party TRIT-TC and TRIT-TS benchmarks this script
strips every Trojan instance from each infected netlist, parses the clean host
once, and reconnects the SAME trigger inputs to host wires drawn from a band the
synthesis rule never used. Everything else is byte-identical:

  * the host netlist (lines other than Trojan instances are untouched),
  * the Trojan gate-level structure, instance names and instance count,
  * the payload wiring and the number of trigger inputs,
  * the graph count and the host frequency.

Keeping instance names is mandatory: ground-truth labels are produced by a
name heuristic in the netlist parser, so renaming an instance would silently
change the labels.

The only changing factor is the dormancy band of the host wires feeding the
trigger cone. This is the "Trojans whose triggers were not selected by your St
bands" test that reviewer R1-1(b) asks for, applied to third-party benchmarks
rather than to our own synthesised pool.

Usage:
  # smoke test: one netlist per subset
  python3 -u dataset/stband/reimplant_trit_oob.py --per-subset 1 \
      --out /tmp/oob_probe

  # real run: 20 netlists per subset, 12 subsets = 240 graphs
  python3 -u dataset/stband/reimplant_trit_oob.py --per-subset 20 \
      --out data/netlists/DynamicHT_OOB_st065_075 \
      --report /tmp/oob065_report.jsonl
"""
import argparse
import collections
import csv
import hashlib
import json
import math
import os
import random
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_PROJ = os.path.dirname(os.path.dirname(_HERE))
sys.path.insert(0, _PROJ)

from dataset.stband import pair_transform as pt     # noqa: E402
from dataset.stband import ops as g3                # noqa: E402

DEFAULT_SRC = "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist"
FAMILIES = ("TRIT-TC", "TRIT-TS")


def enumerate_subsets(src_root):
    """(subset_name, absolute_dir) for the 12 TRIT-TC / TRIT-TS host dirs."""
    out = []
    for fam in FAMILIES:
        fdir = os.path.join(src_root, fam)
        if not os.path.isdir(fdir):
            continue
        for host in sorted(os.listdir(fdir)):
            hdir = os.path.join(fdir, host)
            if os.path.isdir(hdir):
                out.append(("%s_%s" % (fam.split("-")[-1], host), hdir))
    return out


def collect_nets(root, limit, seed, subset_name):
    """All .v files under the subset, then a stable-seeded random sample."""
    files = []
    for dirpath, _dirs, filenames in os.walk(root):
        for f in filenames:
            if f.endswith(".v"):
                files.append(os.path.join(dirpath, f))
    files.sort()
    rng = random.Random(pt.stable_seed("oob_sample", subset_name, seed))
    if 0 < limit < len(files):
        files = sorted(rng.sample(files, limit))
    return files, rng


def wire_st_map(ctx):
    """St for every valid wire, using the same dual-dictionary rule as the
    candidate collector (pb1 and pb0 are not always complementary)."""
    m = {}
    for pm in (ctx["pb1"], ctx["pb0"]):
        for w, v in pm.items():
            if w not in ctx["valid"]:
                continue
            q = min(v, 1.0 - v)
            if q <= 0.0:
                continue
            s = math.exp(-2.0 * q * (1.0 - q))
            m.setdefault(w, s)
    return m


def main():
    ap = argparse.ArgumentParser("reimplant_trit_oob.py")
    ap.add_argument("--src-root", default=DEFAULT_SRC)
    ap.add_argument("--out", required=True)
    ap.add_argument("--band", default="0.65:0.75", help="St band lo:hi")
    ap.add_argument("--per-subset", type=int, default=20)
    ap.add_argument("--seed", type=int, default=2031)
    ap.add_argument("--report", default="", help="per-graph jsonl (default <out>/../<tag>_report.jsonl)")
    ap.add_argument("--manifest", default="", help="per-graph csv")
    ap.add_argument("--parse-every", type=int, default=0,
                    help="full NetlistParser re-parse every N graphs (0=off)")
    args = ap.parse_args()

    lo, hi = (float(x) for x in args.band.split(":"))
    tag = "oob_st%03d_%03d" % (round(lo * 100), round(hi * 100))
    out = args.out if os.path.isabs(args.out) else os.path.join(_PROJ, args.out)
    os.makedirs(out, exist_ok=True)
    parent = os.path.dirname(out.rstrip("/"))
    report_path = args.report or os.path.join(parent, tag + "_report.jsonl")
    manifest_path = args.manifest or os.path.join(parent, tag + "_manifest.csv")
    summary_path = os.path.join(parent, tag + "_summary.json")

    subsets = enumerate_subsets(args.src_root)
    if not subsets:
        raise SystemExit("no TRIT-TC / TRIT-TS subsets under %s" % args.src_root)
    print("[cfg] band=[%.2f,%.2f) per_subset=%d seed=%d subsets=%d out=%s"
          % (lo, hi, args.per_subset, args.seed, len(subsets), out), flush=True)

    ctx_cache, pool_caches = {}, {}
    stats = collections.Counter()
    per_subset = collections.defaultdict(collections.Counter)
    manifest_rows = []
    report = open(report_path, "w", encoding="utf-8")
    t0 = time.time()

    for subset, root in subsets:
        files, _ = collect_nets(root, args.per_subset, args.seed, subset)
        print("[%s] %d netlists" % (subset, len(files)), flush=True)
        per_subset[subset]["total"] = len(files)

        for path in files:
            rel = os.path.relpath(path, root)
            with open(path, "r", errors="ignore") as fh:
                text = fh.read()
            lines = pt.split_lines(text)
            mask = [pt.is_trojan_line(x) for x in lines]
            tlines = [x for x, m in zip(lines, mask) if m]
            base = dict(subset=subset, file=rel, band=tag, st_band=[lo, hi])
            if not tlines:
                stats["no_trojan_line"] += 1
                per_subset[subset]["no_trojan_line"] += 1
                report.write(json.dumps(dict(base, status="no_trojan_line"),
                                        ensure_ascii=False) + "\n")
                continue

            inp_refs, out_refs, _clocks = pt.trojan_refs(tlines)
            clean = pt.normalize_module(pt.strip_clean(text))
            ckey = hashlib.sha256(clean.encode()).hexdigest()[:16]
            if ckey not in ctx_cache:
                tmp = os.path.join(out, "_clean_%s.v" % ckey)
                with open(tmp, "w") as fh:
                    fh.write(clean)
                try:
                    ctx_cache[ckey] = g3.prepare_circuit(tmp)
                except Exception as e:
                    stats["clean_parse_fail"] += 1
                    per_subset[subset]["clean_parse_fail"] += 1
                    print("  !! clean parse FAIL %s/%s: %s" % (subset, rel, e), flush=True)
                    os.remove(tmp)
                    report.write(json.dumps(dict(base, status="clean_parse_fail",
                                                 err=str(e)[:200]),
                                            ensure_ascii=False) + "\n")
                    continue
                finally:
                    if os.path.exists(tmp):
                        os.remove(tmp)
            ctx = ctx_cache[ckey]
            valid = ctx["valid"]
            prim = set(ctx["parser"]._primInput) | set(ctx["parser"]._primOutput)
            const = {"0", "1", "1x"}

            def is_internal(w):
                lw = w.lower()
                return (lw.startswith(("troj", "trojan", "trig", "tmp", "payload",
                                       "trigger_en", "trojan_out"))
                        or w in prim or w in const or lw.startswith("temp"))

            trig = [w for w in inp_refs if not is_internal(w)]
            exclude = set(w for w in out_refs if w in valid) | set(w for w in trig if w in valid)
            if not trig:
                stats["no_trigger"] += 1
                per_subset[subset]["no_trigger"] += 1
                report.write(json.dumps(dict(base, status="no_trigger"),
                                        ensure_ascii=False) + "\n")
                continue

            rng = random.Random(pt.stable_seed("oob_wire", tag, subset, rel, args.seed))
            picked, info, extra = pt.sample_with_mix(
                ctx, pool_caches, ckey, tag, lo, hi, len(trig), rng, exclude, None)
            stmap = extra[1]
            if picked is None:
                stats["dropped"] += 1
                per_subset[subset]["dropped"] += 1
                print("  !! band pool too small %s/%s need=%d %s"
                      % (subset, rel, len(trig), info), flush=True)
                report.write(json.dumps(dict(base, status="dropped", info=info),
                                        ensure_ascii=False) + "\n")
                continue

            variant = pt.apply_mapping(text, dict(zip(trig, picked)))
            vlines = pt.split_lines(variant)
            changed = [i for i, (a, b) in enumerate(zip(lines, vlines)) if a != b]
            checks = dict(
                only_trojan_lines_changed=all(mask[i] for i in changed),
                same_line_count=(len(vlines) == len(lines)),
                trojan_instance_names_kept=(
                    [pt.instance_name(x) for x in tlines] ==
                    [pt.instance_name(x) for x, m in zip(vlines, mask) if m]),
                st_in_band=all(lo - 1e-12 <= stmap.get(w, -1) <= hi + 1e-12
                               for w in picked),
            )
            ok = all(checks.values())

            dst = os.path.join(out, subset, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "w") as fh:
                fh.write(variant)

            full_st = wire_st_map(ctx)
            orig_st = [full_st.get(w) for w in trig if w in full_st]
            new_st = [stmap.get(w) for w in picked if w in stmap]
            rec = dict(base,
                       status="ok" if ok else "check_fail",
                       clean_key=ckey,
                       n_trojan_lines=len(tlines),
                       n_trigger=len(trig),
                       trigger_orig=trig,
                       trigger_new=picked,
                       st_orig=[round(x, 6) for x in orig_st],
                       st_new=[round(x, 6) for x in new_st],
                       st_min=min(new_st) if new_st else None,
                       st_max=max(new_st) if new_st else None,
                       n_changed_lines=len(changed),
                       checks=checks,
                       info=info)
            report.write(json.dumps(rec, ensure_ascii=False) + "\n")
            report.flush()
            manifest_rows.append(dict(
                subset=subset, file=rel, out=os.path.join(subset, rel),
                n_trigger=len(trig),
                trigger_orig="|".join(trig), trigger_new="|".join(picked),
                st_orig_min=round(min(orig_st), 6) if orig_st else "",
                st_orig_max=round(max(orig_st), 6) if orig_st else "",
                st_new_min=round(min(new_st), 6) if new_st else "",
                st_new_max=round(max(new_st), 6) if new_st else "",
                status=rec["status"]))
            stats["done" if ok else "check_fail"] += 1
            per_subset[subset]["done" if ok else "check_fail"] += 1

            if args.parse_every and stats["done"] % args.parse_every == 0:
                try:
                    from util import parseNetlist_oop as pn
                    p = pn.NetlistParser(dst)
                    g3.quiet(p.parse)
                    stats["parsed_variants"] += 1
                except Exception as e:
                    stats["variant_parse_fail"] += 1
                    print("  !! variant parse FAIL %s/%s: %s" % (subset, rel, e), flush=True)

    report.close()
    with open(manifest_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(manifest_rows[0].keys())
                           if manifest_rows else
                           ["subset", "file", "out", "n_trigger", "trigger_orig",
                            "trigger_new", "st_orig_min", "st_orig_max",
                            "st_new_min", "st_new_max", "status"])
        w.writeheader()
        w.writerows(manifest_rows)

    summary = dict(tag=tag, band=[lo, hi], per_subset=args.per_subset, seed=args.seed,
                   out=out, n_subsets=len(subsets),
                   stats=dict(stats),
                   by_subset={k: dict(v) for k, v in per_subset.items()},
                   clean_hosts=len(ctx_cache),
                   elapsed_s=round(time.time() - t0, 1))
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)

    print("\n=== SUMMARY %s [%.2f,%.2f) %.1fs ===" % (tag, lo, hi, time.time() - t0))
    print("clean hosts (dedup):", len(ctx_cache))
    for k, v in sorted(stats.items()):
        print("  %-28s %d" % (k, v))
    for s in sorted(per_subset):
        print("  %-14s %s" % (s, dict(per_subset[s])))
    print("report   ->", report_path)
    print("manifest ->", manifest_path)
    print("summary  ->", summary_path)
    return 0 if (stats["done"] > 0 and not stats["check_fail"]
                 and not stats["clean_parse_fail"]) else 2


if __name__ == "__main__":
    sys.exit(main())
