#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_band.py -- verify that two St-band datasets are "strictly paired, differing only in trigger nets".

Compare graph by graph between a reference set (e.g. DID 269 = [0.75,0.85)) and a target set (e.g. DID 270 = [0.65,0.75)):
  1. file sets correspond one-to-one (identical relative-path sets, infected/benign graphs counted separately);
  2. line counts and line order unchanged;
  3. differing lines can only be Trojan instance lines (instance names prefixed troj/trojan/payload/trig);
  4. Trojan instance-name sequences are verbatim identical (GT label convention depends on them);
  5. non-Trojan lines are byte-for-byte identical;
  6. every target-set graph's trigger-net St lies inside the target band (rechecked against the generator's report).

Usage:
  python3 dataset/stband/verify_band.py \
      --ref data/netlists/DynamicHT_st075_085 \
      --new data/netlists/DynamicHT_st065_075 \
      --report data/netlists/st065_075_report.jsonl --band 0.65:0.75
"""
import argparse
import json
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_PROJ = os.path.dirname(os.path.dirname(_HERE))
sys.path.insert(0, _PROJ)

from dataset.stband.pair_transform import instance_name, is_trojan_line, split_lines  # noqa: E402


def walk_v(root):
    out = {}
    for dirpath, _dn, filenames in os.walk(root):
        for f in filenames:
            if f.endswith(".v"):
                p = os.path.join(dirpath, f)
                out[os.path.relpath(p, root)] = p
    return out


def main():
    ap = argparse.ArgumentParser("trojanScope dataset/stband/verify_band.py")
    ap.add_argument("--ref", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--report", default="")
    ap.add_argument("--band", default="", help="lo:hi; if given, recheck st_in_band in the report")
    ap.add_argument("--max-show", type=int, default=5)
    args = ap.parse_args()

    def abspath(p):
        return p if os.path.isabs(p) else os.path.join(_PROJ, p)

    ref, new = walk_v(abspath(args.ref)), walk_v(abspath(args.new))
    bad = {"missing": [], "extra": [], "lines": [], "non_trojan_diff": [],
           "inst_names": [], "only_trojan": []}
    n_inf = n_ben = 0
    for rel in sorted(set(ref) | set(new)):
        if rel not in new:
            bad["missing"].append(rel)
            continue
        if rel not in ref:
            bad["extra"].append(rel)
            continue
        a = open(ref[rel], "r", errors="ignore").read().splitlines(True)
        b = open(new[rel], "r", errors="ignore").read().splitlines(True)
        trojan_file = "_TjIn" in os.path.basename(rel)
        n_inf += trojan_file
        n_ben += (not trojan_file)
        if len(a) != len(b):
            bad["lines"].append(rel)
            continue
        diffs = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
        if diffs and not all(is_trojan_line(a[i]) for i in diffs):
            bad["only_trojan"].append("%s: %s" % (rel, [i + 1 for i in diffs if not is_trojan_line(a[i])][:5]))
        na = [instance_name(x) for x in a if is_trojan_line(x)]
        nb = [instance_name(x) for x in b if is_trojan_line(x)]
        if na != nb:
            bad["inst_names"].append(rel)

    print("Infected graphs %d / benign graphs %d (intersection of both sets)" % (n_inf, n_ben))
    print("Missing (not in new)   : %d" % len(bad["missing"]))
    print("Extra (not in ref)   : %d" % len(bad["extra"]))
    print("Line-count mismatch       : %d" % len(bad["lines"]))
    print("Non-Trojan lines changed   : %d" % len(bad["only_trojan"]))
    print("Trojan instance names changed   : %d" % len(bad["inst_names"]))
    for k in ("missing", "extra", "lines", "only_trojan", "inst_names"):
        for x in bad[k][:args.max_show]:
            print("   [%s] %s" % (k, x))

    ok = not any(bad.values())

    if args.report and args.band:
        lo, hi = [float(x) for x in args.band.split(":")]
        p = abspath(args.report)
        n = n_oob = n_txt = 0
        sts = []
        with open(p, "r", encoding="utf-8") as fh:
            for ln in fh:
                r = json.loads(ln)
                if r.get("status") != "ok":
                    continue
                n += 1
                tag = r["band"]
                b = r[tag]
                if not b.get("st_in_band"):
                    n_oob += 1
                if b.get("st_min") is not None:
                    sts.append((b["st_min"], b["st_max"]))
                if not (b.get("only_trojan_lines_changed") and b.get("same_line_count")
                        and b.get("trojan_instance_names_kept")):
                    n_txt += 1
        if sts:
            print("report: ok=%d  St out of band=%d  text check failed=%d" % (n, n_oob, n_txt))
            print("        St lower bound min=%.4f upper bound max=%.4f (expected in [%.2f,%.2f))"
                  % (min(s[0] for s in sts), max(s[1] for s in sts), lo, hi))
        ok = ok and not n_oob and not n_txt

    print("\nConclusion: %s" % ("Strict pairing passed" if ok else "Differences found, see above"))
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
