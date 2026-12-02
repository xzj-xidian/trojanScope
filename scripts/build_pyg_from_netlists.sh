#!/bin/bash
# Rebuild PyG datasets from the released Verilog netlists (the release package does not
# include data/pyg).
#
#   bash scripts/build_pyg_from_netlists.sh              # All 19 test suites + RS232
#   bash scripts/build_pyg_from_netlists.sh 275          # Rebuild only the training set
#   bash scripts/build_pyg_from_netlists.sh 233 251      # Specified DIDs
#
# Environment: PY (interpreter, default python3), PYG (output root, default data/pyg),
#              TND_NETLIST_ROOT and TS_LLM_MODEL_DIR can be overridden.
# Already-existing datasets are skipped, so the script can be run repeatedly.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
export TND_NETLIST_ROOT=${TND_NETLIST_ROOT:-$ROOT/data/netlists}
export TS_LLM_MODEL_DIR=${TS_LLM_MODEL_DIR:-$ROOT/data/models/minilm}
PYG=${TND_ROOT:-$ROOT/data/pyg}; mkdir -p "$PYG"
PY=${PY:-python3}

name_of() {
  case "$1" in
    233) echo DynamicHT_TC_c2670 ;;
    234) echo DynamicHT_TC_c3540 ;;
    235) echo DynamicHT_TC_c5315 ;;
    236) echo DynamicHT_TC_c6288 ;;
    237) echo DynamicHT_TC_s13207 ;;
    238) echo DynamicHT_TC_s1423 ;;
    239) echo DynamicHT_TC_s15850 ;;
    240) echo DynamicHT_TC_s35932 ;;
    241) echo DynamicHT_TS_s13207 ;;
    242) echo DynamicHT_TS_s1423 ;;
    243) echo DynamicHT_TS_s15850 ;;
    244) echo DynamicHT_TS_s35932 ;;
    245) echo DynamicHT_RS232 ;;
    246) echo DynamicHT_Attrition_s15850 ;;
    247) echo DynamicHT_Attrition_s13207 ;;
    248) echo DynamicHT_Attrition_c6288 ;;
    249) echo DynamicHT_Attrition_c7552 ;;
    250) echo DynamicHT_Attrition_aes ;;
    251) echo DynamicHT_ISCAS_IWLS_dc ;;
    252) echo DynamicHT_EFPL_dc ;;
    275) echo DynamicHT_st085_100_mix ;;
    *) return 1 ;;
  esac
}

DIDS="${*:-233 234 235 236 237 238 239 240 241 242 243 244 245 246 247 248 249 250 251 252}"

ok=0; skip=0
for did in $DIDS; do
  if ! n=$(name_of "$did"); then
    echo "[FAIL] unknown DID: $did"; exit 2
  fi
  if [ -f "$PYG/$n/processed/VerilogDataSet.dataset" ]; then
    echo "[skip] $did $n (already exists)"; skip=$((skip+1)); continue
  fi
  mkdir -p "$PYG/$n/raw" "$PYG/$n/processed"
  echo "=== [build] did=$did $n $(date '+%H:%M:%S')"
  TND_ROOT="$PYG" "$PY" dataset/build_one_did.py "$did" 0
  ok=$((ok+1))
done
echo "=== Done: build=$ok skip=$skip"
