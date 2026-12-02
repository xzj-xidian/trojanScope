# -*- coding: utf-8 -*-
"""Random-version dataset construction for a single DID (for parallel calls).

Usage: python build_one_did.py <did> <exclude_c7552 0|1>
Environment: TND_ROOT / TS_NODE_ORDER=random / TS_EMBED_BATCH=1 / TS_LLM_DEVICE
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

did = int(sys.argv[1])
excl = sys.argv[2] if len(sys.argv) > 2 else "0"
os.environ["TS_EXCLUDE_C7552"] = excl

import transformers  # noqa: E402

_am = transformers.AutoModel.from_pretrained
_at = transformers.AutoTokenizer.from_pretrained
_mc, _tc = {}, {}


def _key(a, k):
    return (a, tuple(sorted((kk, str(vv)) for kk, vv in k.items())))


def _cam(*a, **k):
    key = _key(a, k)
    if key not in _mc:
        _mc[key] = _am(*a, **k)
    return _mc[key]


def _cat(*a, **k):
    key = _key(a, k)
    if key not in _tc:
        _tc[key] = _at(*a, **k)
    return _tc[key]


transformers.AutoModel.from_pretrained = _cam
transformers.AutoTokenizer.from_pretrained = _cat

from dataset import trojanNodeData_creator as tnd  # noqa: E402

name = tnd.new_dataPath.get(did, "?")
t0 = time.time()
try:
    ds = tnd.gateNetlistDataset(did)
    n = len(ds)
    pos = sum(int(d.y.sum()) for d in ds)
    print("[DONE] did=%d %-28s excl=%s #graphs=%4d #positives=%6d %.1fs"
          % (did, name, excl, n, pos, time.time() - t0), flush=True)
except Exception as e:
    import traceback
    traceback.print_exc()
    print("[FAIL] did=%d %s: %s" % (did, name, e), flush=True)
    sys.exit(1)
