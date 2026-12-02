# -*- coding: utf-8 -*-
"""eval/testset.py — DID mapping and loading for the fixed test set (verbatim migrated from the original eval/evaluate.py).

* NAME_OLD / NAME_NEW are exactly the same as the original implementation (new_id + 229 = old_id);
* get_ds is only a thin wrapper around the project's dataset/trojanNodeData_creator.gateNetlistDataset,
  with the data root determined by TND_ROOT (default <project>/data/pyg), no longer depending on an
  external workspace.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

NAME_OLD = {233: "TC_c2670", 234: "TC_c3540", 235: "TC_c5315", 236: "TC_c6288",
            237: "TC_s13207", 238: "TC_s1423", 239: "TC_s15850", 240: "TC_s35932",
            241: "TS_s13207", 242: "TS_s1423", 243: "TS_s15850", 244: "TS_s35932",
            245: "RS232", 246: "Att_s15850", 247: "Att_s13207", 248: "Att_c6288",
            249: "Att_c7552", 250: "Att_aes", 251: "ISCAS_IWLS_dc", 252: "EFPL_dc"}
NAME_NEW = {4: "TC_c2670", 5: "TC_c3540", 6: "TC_c5315", 7: "TC_c6288",
            8: "TC_s13207", 9: "TC_s1423", 10: "TC_s15850", 11: "TC_s35932",
            12: "TS_s13207", 13: "TS_s1423", 14: "TS_s15850", 15: "TS_s35932",
            16: "RS232", 17: "Att_s15850", 18: "Att_s13207", 19: "Att_c6288",
            20: "Att_c7552", 21: "Att_aes", 22: "ISCAS_IWLS_dc", 23: "EFPL_dc"}

# Old LLM numbering 4-15, 17-23 (internally mapped to DIDs 233-252, 1428 graphs in total)
TEST_DIDS = list(range(4, 16)) + [17, 18, 19, 20, 21] + [22, 23]

# Optional: skip the AES suite (DID 21 = Att_aes, 65 graphs / 10.5M rows / 18G).
# Only enabled for the text-ablation round; unset by default => all 20 suites, verbatim
# consistent with the original protocol.
if os.environ.get("TS_SKIP_AES", "").strip() == "1":
    TEST_DIDS = [d for d in TEST_DIDS if d != 21]

# ---- R1-2/R2-2/R3-c text ablation: map 233-252 to test sets rebuilt with the same parser
#      according to TS_TEXT_MODE (eval/infer.py's env_dump injects TS_TEXT_MODE;
#      unset by default = original dataset) ----
_TX_DID_BASE = {"topo": 360, "perm": 300, "noid": 320, "idonly": 340}


def _tx_old_id(old_id):
    tm = os.environ.get("TS_TEXT_MODE", "").strip().lower()
    base = _TX_DID_BASE.get(tm)
    if base and 233 <= old_id <= 252:
        return base + (old_id - 233)
    return old_id


def get_ds(loader, did):
    """New numbering 4-23 and old numbering 233-252 point to the same batch of DynamicHT_*
    directories; load uniformly by old ID using the single builder (new_id + 229 = old_id)."""
    from dataset import trojanNodeData_creator as tnd
    old_id = _tx_old_id(did + 229 if loader == "new" else did)
    ds = tnd.gateNetlistDataset(old_id)
    if isinstance(ds, tuple):
        ds = ds[0]
    return ds
