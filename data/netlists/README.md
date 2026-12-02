# data/netlists — Netlist data (the data body of the release package)

The release package **does not include PyG graph data** (`data/pyg` is about 40 GB and
`data/merge` about 8 GB, exceeding code-hosting limits). What is provided here is the **only data
source** — Verilog netlists; the PyG graph datasets are rebuilt from the netlists by the code in
this package, and the rebuilt graph sets match those used in the paper's evaluation (see §4
verification).

```
data/netlists/
├── DynamicHT_st085_100_mix/      Training set DID275, 1572 .v files (St band [0.85,1.0))
└── test/                         Test set (19 evaluation datasets + RS232)
    ├── TRIT-TC/                 C2670 c3540 c5315 c6288 s13207 s1423 s15850 s35932
    ├── TRIT-TS/                 s13207 s1423 s15850 s35932
    ├── Attrition/               s15850 s13207 c6288 c7552
    ├── aes_final_set1/          AES hosts (65 .v files)
    ├── ISCAS_IWLS_dc/           Benign (22 .v files)
    ├── ISCAS_EFPL_dc/           Benign (23 .v files)
    └── RS232/                   RS232&S (12 .v files)
```

The training-set mother pools (`_src_pools/`, used for St reimplantation) are not part of this
package; the training set is provided as already implanted netlists.

## 1. DID -> Dataset -> Netlists

| DID | Dataset (`data/pyg/<name>`) | Netlist directory |
|---|---|---|
| 275 | `DynamicHT_st085_100_mix` (training) | `DynamicHT_st085_100_mix/` |
| 233 | `DynamicHT_TC_c2670` | `test/TRIT-TC/C2670` |
| 234 | `DynamicHT_TC_c3540` | `test/TRIT-TC/c3540` |
| 235 | `DynamicHT_TC_c5315` | `test/TRIT-TC/c5315` |
| 236 | `DynamicHT_TC_c6288` | `test/TRIT-TC/c6288` |
| 237 | `DynamicHT_TC_s13207` | `test/TRIT-TC/s13207` |
| 238 | `DynamicHT_TC_s1423` | `test/TRIT-TC/s1423` |
| 239 | `DynamicHT_TC_s15850` | `test/TRIT-TC/s15850` |
| 240 | `DynamicHT_TC_s35932` | `test/TRIT-TC/s35932` |
| 241 | `DynamicHT_TS_s13207` | `test/TRIT-TS/s13207` |
| 242 | `DynamicHT_TS_s1423` | `test/TRIT-TS/s1423` |
| 243 | `DynamicHT_TS_s15850` | `test/TRIT-TS/s15850` |
| 244 | `DynamicHT_TS_s35932` | `test/TRIT-TS/s35932` |
| 245 | `DynamicHT_RS232` | `test/RS232` |
| 246 | `DynamicHT_Attrition_s15850` | `test/Attrition/s15850` |
| 247 | `DynamicHT_Attrition_s13207` | `test/Attrition/s13207` |
| 248 | `DynamicHT_Attrition_c6288` | `test/Attrition/c6288` |
| 249 | `DynamicHT_Attrition_c7552` | `test/Attrition/c7552` |
| 250 | `DynamicHT_Attrition_aes` | `test/aes_final_set1` |
| 251 | `DynamicHT_ISCAS_IWLS_dc` (benign) | `test/ISCAS_IWLS_dc` |
| 252 | `DynamicHT_EFPL_dc` (benign) | `test/ISCAS_EFPL_dc` |

The paper's 17 infected sets = DID 233-250 excluding 245; the 2 benign sets = 251/252.
`_TEST_NL_SUB` in `dataset/trojanNodeData_creator.py` is exactly this table; when the in-package
directories exist, they are preferred. If the netlists are located elsewhere, simply point
`TND_TEST_NETLIST_ROOT` at that root directory.

## 2. Rebuilding PyG

```bash
export TND_NETLIST_ROOT=$PWD/data/netlists
export TS_LLM_MODEL_DIR=$PWD/data/models/minilm     # gateText text embedding
python3 -c "import torch, torch_geometric, transformers"   # dependency self-check

bash scripts/build_pyg_from_netlists.sh            # All 19 test suites + RS232
bash scripts/build_pyg_from_netlists.sh 275        # Rebuild only the training set (1572 graphs, longest)
bash scripts/build_pyg_from_netlists.sh 233 251    # Rebuild only the specified DIDs
```

Rebuilding a single set is equivalent to the following (which is what the script does internally):

```bash
mkdir -p data/pyg/DynamicHT_TC_c2670/raw data/pyg/DynamicHT_TC_c2670/processed
python dataset/build_one_did.py 233 0
```

After the training set is rebuilt, the training pipeline also generates `data/merge/..._meg`
(the `get_mergeData` merge cache); it is created automatically by the first training command,
so no manual preparation is needed.

## 3. Scale

| Directory | #Files | Size |
|---|---|---|
| `DynamicHT_st085_100_mix/` | 1572 | 310 MB |
| `test/` | 2358 | 988 MB |
| Total | 3930 | 1.3 GB |

## 4. Rebuild verification (measured on the release machine)

| Dataset | Release `data/pyg` | Rebuilt from netlists | Conclusion |
|---|---|---|---|
| `DynamicHT_TC_c2670` | 85,664 graphs / 128,181 edges / 723 positives | 85,664 / 128,181 / 723 | Equal item by item |
| `DynamicHT_ISCAS_IWLS_dc` | 3,013 graphs / 7,189 edges / 0 positives | 3,013 / 7,189 / 0 | Equal item by item |
| `DynamicHT_EFPL_dc` | 87,928 graphs / 229,479 edges / 0 positives | 87,928 / 229,479 / 0 | Equal item by item |

Single-set rebuild time: `ISCAS_IWLS_dc` 6 s, `TC_c2670` 17 s, `EFPL_dc` 101 s (single GPU,
CPU parsing + text embedding). Note: the verification covers graph count, node count, edge count,
and label count; no byte-for-byte comparison was performed; `aes_final_set1` (18 GB scale) and
the training set were not fully rebuilt and compared.

## 5. Data conventions

- Training pool `DynamicHT_st085_100_mix` (DID275): St in [0.85,1.0), 1572 Verilog files.
- The test set has zero overlap with the training parent population; `c7552` can be excluded in
  de-leakage experiments via `TS_EXCLUDE_C7552=1`.
- The 45 benign graphs (IWLS 22 + EFPL 23) are used for equal-FPR calibration, see main text §V.
