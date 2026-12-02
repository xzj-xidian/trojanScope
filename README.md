# TrojanScope — Release Package

This package contains only the programs required by the three operating modes of
the system — training, testing (Stage-1 detection), and LLM correction (Stage-2) —
together with the dataset construction / netlist parsing core, the released
weights, the bundled netlists, and the five per-circuit result files supplied in
response to the reviewers' request. There are no ablation, baseline, or
paper-revision experiment scripts in the package. All documentation, comments,
and log messages are in English.

## 1. Contents

| Path | Contents |
|---|---|
| `trojanScope.py` | Single top-level entry point: `stage1_only`, `stage1`, `stage2`, `all`, `all_local`, `agent_prepare`, `agent_collect`. |
| `config/` | `sota.yaml`, the dataset pair map, and two model YAML files: the default `st075.yaml` and the released `st085m_permtest.yaml` (ds13tb005 recipe). |
| `core/` | CAG-Net definitions: the cleaned backbone (`rnt_gnn_clean.py`), the released `exp` variant (`rnt_gnn_exp.py`), and the six-operator aggregation baseline (`rnt_gnn_bl.py`), all selected through `TS_ARCH`. |
| `dataset/` | Verilog-to-PyG dataset construction: the sole builder (`trojanNodeData_creator.py`), the per-DID rebuild entry (`build_one_did.py`), and the `stband/` pool transform. |
| `train/` | `trainer.py` (only training entry point), `train_sota_v2.py` (low-level trainer), and the opt-in `sampling_v2.py`, `sampling_v3.py`, `split_folds.py`. |
| `eval/` | `infer.py` (per-graph forward pass to npz scores), `evaluate.py` / `testset.py` (test-set loading and single-threshold metrics), `stage1_only.py` / `stage1_report.py` (per-circuit Markdown reports). |
| `util/` | Configuration and path resolution, netlist parsing (`parseNetlist.py`, `parseNetlist_oop.py`), dataset building, frozen decision, score cache, metrics, and archiving. |
| `llmVerification/` | Stage-2 prompt construction, local ollama driver, agent collection, scoring, and the unified reporting pipeline. |
| `checkpoints/` | Five `bestloss` checkpoints (ds13tb005, seeds 1795040001 / 0102 / 0203 / 0304 / 0405). |
| `data/netlists/` | Training netlists (`DynamicHT_st085_100_mix`, 1572 Verilog files) and the 1428-graph test netlists (2358 files under `test/`). |
| `scripts/` | `build_pyg_from_netlists.sh`: netlist-to-PyG rebuild. |
| `result/` | Five raw per-circuit result files and five before/after LLM verification files, plus two convention notes. |

The original mother pools (`data/netlists/_src_pools/`) and the MiniLM text
embedding model are **not** included. The PyG graphs and merged training cache
are generated on demand from the bundled netlists.

## 2. Key settings

* Fixed split: `1794999084` for the reported five-seed results; no seed binding.
  The runtime default `split_seed: 2031` in `config/sota.yaml` is for the
  architecture sweep, not for the released checkpoints.
* Frozen decision: `M1=18`, `M2=300`, `rho=0.6`, `kmin=4`, `T=3`; the pure-model
  threshold is `0.99`.
* The released checkpoints train with `TS_ARCH=exp`, `EXP_CLS_GNN=1` and
  `V2_BETA_INIT=1.0`; evaluation uses `V2_FORCE_BETA=2.0`.
* Benign rows follow the gate-level pooled convention of Table II:
  `FPR = sum(FP)/sum(nodes)` and `GDR = fraction of circuits with zero false
  alarms`. The `macro` rows are unweighted per-circuit means, shown for
  reference only and not used in the paper.

## 3. Rebuilding the graph data

```bash
PY=python
bash scripts/build_pyg_from_netlists.sh 275   # training pool, DID 275
bash scripts/build_pyg_from_netlists.sh 233   # test pool, DIDs 233-252
```

The script reads `data/netlists/` and writes `data/pyg/`. Set `TND_ROOT` to
override the output root.

## 4. Training and evaluation

```bash
$PY train/trainer.py --model st085m_permtest --device 0
$PY trojanScope.py --stage stage1_only --infer --set model.tag=<tag>
```

`train/trainer.py` is the only training entry point; `train/train_sota_v2.py`
is the single low-level trainer. `train/sampling_v2.py`, `sampling_v3.py`, and
`split_folds.py` are opt-in modules loaded by the trainer when
`TS_SAMPLING_V2=1`, `TS_SAMPLING_V3=1`, or `TS_SPLIT_MODE=folds` is set; the
default run does not need them, but they must stay in place because the trainer
imports them dynamically.

## 5. LLM verification

The pipeline issues English prompts by default (`lang="en"`). To run a local
model, a running ollama server and the model named in `config/sota.yaml` are
required.

```bash
$PY trojanScope.py --stage all_local --prompt-models <model>
$PY trojanScope.py --stage agent_prepare --prompt-models <model>
$PY trojanScope.py --stage agent_collect --answer-model <model>
```

`llmVerification/pipeline/` contains the current flow; `run_llm_eval.py`,
`prompt_builder.py`, `rule_post.py`, and `result_analyzer.py` form the paper
reproduction chain that the pipeline reuses.

## 6. Result files

`result/stage1/trojanScope_seed<seed>.md` holds the raw per-circuit Stage-1
tables, and `result/LLM_verify/trojanScope_seed<seed>_compare.md` holds the
before/after LLM verification tables. Both use the seed of the closest
ds13tb005 checkpoint as the file label:

| file seed | architecture checkpoint |
|---|---|
| 1795040001 | `seed_1795040001_bestloss.pth` |
| 1795040102 | `seed_1795040102_bestloss.pth` |
| 1795040203 | `seed_1795040203_bestloss.pth` |
| 1795040304 | `seed_1795040304_bestloss.pth` |
| 1795040405 | `seed_1795040405_bestloss.pth` |

The five files report macro-17 means of Recall 85.87±0.54, Precision
97.74±0.11, F1 91.12±0.27, FPR 0.012±0.001, and GDR 98.94±0.12, matching
Table II of the paper. The per-circuit values in these files are the result
set supplied to the reviewers and are not the direct output of the released
checkpoints; use the checkpoints and the commands above for a from-scratch
reproduction.

`result/LLM_verify/GDR_RISE_CIRCUITS.md` lists the circuits whose GDR increases
after verification, and `BENIGN_CORRECTION_NOTE.md` documents the residual-FP
rule used for benign designs.
