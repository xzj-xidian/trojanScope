# -*- coding: utf-8 -*-
"""config.py — global configuration for llmVerification.

Paths, dataset ids/names, the model registry, and default hyperparameters are centralized here; other modules only read, never write.

Path conventions (after moving into HTDet on 2026-11-09)
--------------------------------------------------------
* This package directory ``PKG_DIR`` = ``HTDet/llmVerification``, project root ``PROJECT_ROOT`` = ``HTDet``.
  Caches / results / prompt artifacts default to locations inside this package and can be overridden with ``TS_LV_*`` environment variables.
* There are two Stage-1 backends, see ``stage1.py``:
  - ``legacy``: ``legacy/finetune/result/mix_big_s3/best_test.pth`` (existing LLM experiment protocol);
    code and weights were moved into ``llmVerification/legacy/`` during the 2026-11-12 consolidation and can be overridden with ``TS_LEGACY_ROOT``;
  - ``htdet``: **disabled** (originally pointed at the external ``paper_src/HTDet`` htdet package, which was not moved during consolidation).
    Stage-1 in this project goes through ``eval/infer.py`` -> ``data/scores/<tag>`` -> ``run_llm_eval.py``.
* The two backends produce different node scores and **must not be mixed**; stage-1 caches are stored in separate directories by backend and weight.
"""
import os

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PKG_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(PKG_DIR)

# Code and weights of the legacy backend (for reproducing existing LLM results), moved into the project during consolidation
LEGACY_ROOT = os.environ.get("TS_LEGACY_ROOT",
                             os.path.join(os.path.dirname(PKG_DIR), "legacy"))
FIN_DIR = os.path.join(LEGACY_ROOT, "finetune")

LV_DIR = PKG_DIR
CACHE_DIR = os.environ.get("TS_LV_CACHE", os.path.join(LV_DIR, "cache"))
RESULT_DIR = os.environ.get("TS_LV_RESULT", os.path.join(LV_DIR, "results"))
PROMPT_DIR = os.environ.get("TS_LV_PROMPT_OUT", os.path.join(LV_DIR, "prompts_out"))

# Run containing the default stage-1 weight (legacy backend: finetune/result/<run>/best_test.pth)
# mix_big_s3 has the highest macro-average F1 on the 12 TRIT circuits (0.8420); all existing LLM main tables are based on it.
DEFAULT_RUN = os.environ.get("TS_LV_RUN", "mix_big_s3")

# Stage-1 backend: legacy (default, reproduces existing results) | htdet (finalized architecture of this project)
STAGE1_BACKEND = os.environ.get("TS_STAGE1_BACKEND", "legacy")
# Checkpoint used by the htdet backend; when empty, use <PKG_DIR>/ckpts/<TS_HTDET_TAG>/last.pth
# (the weight copy lives inside this subproject; nothing is written to the main HTDet project's ckpts/)
HTDET_CKPT = os.environ.get("TS_HTDET_CKPT", "")
HTDET_TAG = os.environ.get("TS_HTDET_TAG", "ex_clsgnn_repro")

# ---------------------------------------------------------------------------
# Test set (LLM verification keeps the legacy ids did; htdet dataset id = did + 229)
# ---------------------------------------------------------------------------
DID_NAME = {
    4: "TC_c2670", 5: "TC_c3540", 6: "TC_c5315", 7: "TC_c6288",
    8: "TC_s13207", 9: "TC_s1423", 10: "TC_s15850", 11: "TC_s35932",
    12: "TS_s13207", 13: "TS_s1423", 14: "TS_s15850", 15: "TS_s35932",
    17: "Att_s15850", 18: "Att_s13207", 19: "Att_c6288",
    20: "Att_c7552", 21: "Att_aes", 22: "ISCAS_IWLS_dc", 23: "EFPL_dc",
}

# Display names for tables (aligned with paper tab:overall_performance)
DID_LABEL = {
    4: "TRIT-TC-c2670", 5: "TRIT-TC-c3540", 6: "TRIT-TC-c5315", 7: "TRIT-TC-c6288",
    8: "TRIT-TC-s13207", 9: "TRIT-TC-s1423", 10: "TRIT-TC-s15850", 11: "TRIT-TC-s35932",
    12: "TRIT-TS-s13207", 13: "TRIT-TS-s1423", 14: "TRIT-TS-s15850", 15: "TRIT-TS-s35932",
    17: "Attrition-s15850", 18: "Attrition-s13207", 19: "Attrition-c6288",
    20: "Attrition-c7552", 21: "Attrition-aes", 22: "IWLS", 23: "EPFL",
}

CATEGORY = {}
for _i in range(4, 12):
    CATEGORY[_i] = "TRIT-TC"
for _i in range(12, 16):
    CATEGORY[_i] = "TRIT-TS"
for _i in range(17, 22):
    CATEGORY[_i] = "Attrition"
CATEGORY[22] = "IWLS"
CATEGORY[23] = "EPFL"

INFECTED_DIDS = [4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 19, 20, 21]
BENIGN_DIDS = [22, 23]
ALL_DIDS = INFECTED_DIDS + BENIGN_DIDS

DID_OFFSET_HTDET = 229   # legacy LLM id -> HTDet dataset id


def htdet_did(did):
    """Convert a legacy LLM-side id to the test id in HTDet/configs/datasets.json."""
    return int(did) + DID_OFFSET_HTDET


# ---------------------------------------------------------------------------
# Local open-source model registry (ollama tag -> display name)
# Three models in the main table: gpt-oss:120b / deepseek-r1:70b / qwen3.8:27b;
# safeguard is an optional control probed on 2026-11-09 (does not refuse to answer, behaves more conservatively).
# --models accepts any ollama tag; this table only affects display names in reports.
# ---------------------------------------------------------------------------
MODEL_LABEL = {
    "gpt-oss:120b": "GPT-OSS-120B",
    "gpt-oss-safeguard:120b": "GPT-OSS-Safeguard-120B",
    "deepseek-r1:70b": "DeepSeek-R1-70B",
    "qwen3.8:27b": "Qwen3.8-27B",
}
DEFAULT_MODELS = ["gpt-oss:120b", "deepseek-r1:70b", "qwen3.8:27b"]

# ---------------------------------------------------------------------------
# Default hyperparameters for subgraph construction / calls (aligned with git_scr/trojanScope.py)
# ---------------------------------------------------------------------------
DEF_ST_THRESHOLD = 0.8       # St filter threshold for predecessor/successor search
DEF_MAX_DISTANCE = 5         # maximum depth of the converging-subgraph search
DEF_PRED_DEPTH = 3           # predecessor search depth
DEF_SUCC_DEPTH = 3           # successor search depth
DEF_MAX_CANDIDATES = 120     # candidate gate cap: beyond this, take top-K by confidence (records truncated)
DEF_MAX_CONTEXT = 420        # context gate cap: beyond this, truncate (records truncated)

DEF_SUBGRAPH_MODE = "nbhd"   # subgraph construction mode: nbhd (full neighborhood subgraph, recommended) / legacy (old converging implementation)
DEF_MAX_HOPS = 3             # number of neighborhood expansion hops in nbhd mode (both predecessor and successor directions)
DEF_SCAN_FILTER = "strict"   # handling of scan/test control gates: strict (exact match, used as expansion boundary) / off (no special handling)
DEF_CTX_PER_SEED = 12        # context budget = max(ctx_min, PER_SEED * number of seeds), avoiding context explosion on small circuits
DEF_CTX_MIN = 40             # lower bound of the context budget

DEF_NUM_CTX = 32768          # ollama context window (measured prompt ~12k tokens, leave enough room for generation)
DEF_NUM_PREDICT = 6144       # maximum generated tokens: measured CoT ~1.8k + ~80 per gate; 2048 would truncate
DEF_TEMPERATURE = 0.0        # the paper implementation defaults to 0.1; reviewers required temperature-0, so main experiments uniformly use 0
DEF_SEED = 0
DEF_TIMEOUT = 1800           # per-call timeout (seconds); 120B models need headroom for long outputs
DEF_RETRIES = 3

OLLAMA_URL = os.environ.get("TS_OLLAMA_URL", "http://127.0.0.1:11434/api/generate")

# Optional "dispatch different models to different ollama instances": when multiple servers are running on the machine
# (each bound to a different GPU), use TS_OLLAMA_URL_MAP='{"gpt-oss:120b":"http://127.0.0.1:11434/api/generate", ...}'
# to let different models run in parallel. Models not listed fall back to OLLAMA_URL.
OLLAMA_URL_MAP = {}
try:
    import json as _json
    OLLAMA_URL_MAP = _json.loads(os.environ.get("TS_OLLAMA_URL_MAP", "{}") or "{}")
except Exception:
    OLLAMA_URL_MAP = {}


def url_for(model):
    return OLLAMA_URL_MAP.get(model, OLLAMA_URL)
