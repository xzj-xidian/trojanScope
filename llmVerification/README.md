# llmVerification — LLM verification layer (second cleanup, 2026-11-13)

Both paths share **the same English prompt text** and **the same statistics implementation**; they differ only in "who answers":

| | Open-source models (local) | Commercial agents (agent) |
|---|---|---|
| Who performs inference | Local ollama, invoked automatically by code | External agent / web UI, triggered manually |
| Per-circuit files | **One complete English prompt** (shared background + context + output format) | **Only local netlist context** + one task instruction + answer area |
| Shared background | Repeated in every file | Extracted once into `00_TASK_BACKGROUND.txt` (**plain text**), fed in only once |
| Answer destination | Separate files under `answers/local/<model>/<tag>/` | Written back into the **same circuit file** after `<<<ANSWER-BELOW>>>` |
| Statistics | Automatic via `run_local.run()` | `collect_agent.run()` after all answers are collected |

**Every model under test has its own complete set of prompts covering all circuits**, stored in folders named after the model
(`prompts/<local|agent>/<model>/<tag>/`). This way answers from two models are written back to separate directories
without overwriting each other; different batches of the same model are isolated by the `<tag>` second-level directory.

Reason for standardizing on English: save tokens; the shared section measures **24,412 characters** in practice, and the old approach repeated it
62 times across 62 files (1.51 MB), whereas the agent path needs only one 26 KB background file plus ~10 KB of context per file.

---

## 1. Directory tree after cleanup

```
trojanScope_code/
├── trojanScope.py                  # top-level entry: --stage all_local / agent_prepare / agent_collect
├── config/sota.yaml                # Stage-1 model, frozen decision, ollama address (unchanged)
└── llmVerification/
    ├── README.md                   # this file
    ├── __init__.py                 # facade (the three legacy stage2 classes, frozen)
    │
    ├── prompts/                    # * the sole external prompt artifact directory (gitignored, regenerable)
    │   ├── local/<model>/<tag>/    # e.g. qwen3.8_27b/en_v1/, gpt-oss_120b/en_v1/
    │   │   ├── 0001__<family>__<circuit>.txt   # one complete English prompt per circuit
    │   │   ├── ...                             # this model sees exactly the same circuit set as the other models
    │   │   └── manifest.json                   # id -> circuit / family / candidate count / context count / model name
    │   └── agent/<model>/<tag>/    # e.g. claude-opus-4/en_v1/, gemini-3.1-pro/en_v1/
    │       ├── 00_TASK_BACKGROUND.txt          # *plain-text* shared task background, copied once to the agent
    │       ├── 0001__<family>__<circuit>.txt   # local netlist context + task instruction + answer area
    │       ├── ...
    │       └── manifest.json
    │
    ├── state/<tag>/                # * model-independent; sole dependency for collecting statistics, do not delete
    │   ├── manifest.json           # fingerprint: score_dir / decision / variant / lang / circuit selection / prompt_models
    │   ├── items.json              # gate name -> node id, cand_ids, ctx_ids
    │   └── preds.npz               # gnn_pred / y (int8)
    ├── answers/local/<model>/<tag>/           # per-circuit answers from open-source models
    ├── results/<tag>/<local|agent>/<model>/   # per_circuit.jsonl / summary.json / report.md
    │
    ├── pipeline/                   # * executable core after refactoring (only these 11 files need reading)
    │   ├── __init__.py             # guide to the four actions
    │   ├── __main__.py             # standalone debug entry: python -m llmVerification.pipeline <action>
    │   ├── config.py               # the only default-value table + all paths + model_dir()/model_list()
    │   ├── template.py             # three-part English template split + byte-for-byte self-check against core.prompts
    │   ├── prepare.py              # Stage-1 -> circuit selection -> subgraph context -> **one prompt set per model** + state
    │   ├── scoring.py              # answer -> write-back -> before/after metrics / flips / wrong-flip rate / timing (shared by both paths)
    │   ├── run_local.py            # read this model's local prompt -> ollama -> answers -> statistics
    │   ├── collect_agent.py        # read this model's agent answer area -> statistics; --list shows progress
    │   ├── experiment.py           # frozen experiment specification (Stage-1 protocol, prompt mode, model set)
    │   ├── fullscope.py            # before/after correction statistics over all circuits
    │   └── report.py               # unified report builder (Markdown + CSV) shared by every path
    │
    ├── core/                       # frozen: capabilities shared by the current chain (config/netlist/subgraph/prompts/llm/parse/fuse/metrics)
    │   └── templates/paper_prompt_parts_en.json   # sole source of English fragments (St = exp(-2·SP_0·SP_1))
    ├── prompt_builder.py / result_analyzer.py / local_llm.py / rule_post.py / run_llm_eval.py
    │                               # frozen: legacy stage2 and paper reproduction chain (reused by prepare / scoring)
    └── results/                    # runtime output root (prompts, answers, per-tag reports); empty in the package
```

**Old folders have been moved out of the code tree** (see §6): `legacy/`, `business/`, `prompt_zh/`, `prompt_en/`,
`cache/`, one-off `_*.py` files, and `__pycache__/`. The top level of `llmVerification/` now contains only the directories listed above.

## 2. Responsibilities of each file (pipeline/)

| File | Responsibility | What it does not do |
|---|---|---|
| `config.py` | Defaults (English, canonical variant, circuit-selection criterion, models/timeouts/cache); `paths_for(tag, model)` locates prompts/answers under `<model>/<tag>`; `model_dir()` replaces `:` and `/` with `_` | Does not parse the CLI |
| `template.py` | Assembles `shared / context_header / output` from English fragments; `full_prompt()` for local, `agent_background()` + `agent_circuit()` for agent; `self_check()` asserts byte-for-byte equality with `core.prompts.build_prompt("agg_shot_guard", ..., "en")` | Does not copy template JSON, does not define new variants |
| `prepare.py` | Loads Stage-1 scores -> selects circuits that "flagged trojan nodes" -> reuses `run_llm_eval.prepare()` to build subgraph context -> **writes a complete per-circuit prompt set for each `--prompt-models` model** + one shared state | Does not call the LLM, does not occupy the GPU |
| `scoring.py` | `Scorer.score()` parses one answer, writes it back, and computes flips; `finalize()` calls `run_llm_eval.aggregate()` directly to produce the summary and write 3 artifacts | Does not redefine metric definitions |
| `run_local.py` | Reads the complete prompts in **that model's directory** in filename order -> ollama (cache can be disabled) -> writes answers -> scores item by item -> summarizes | Does not generate prompts |
| `collect_agent.py` | Reads only text after `<<<ANSWER-BELOW>>>`; skips and lists unanswered items; folds `ELAPSED_SECONDS` into timing statistics | Does not modify the prompt body |

`state/<tag>/` is model-independent (Stage-1 labels and subgraph information are identical for all models), so only one copy is needed;
the agent path can be collected days later, as long as `state/<tag>/` is still there.

## 3. Actual shape of the two prompt types

**`prompts/local/<model>/<tag>/0001__*.txt`** (complete, ready to feed to ollama)
```
1 Background (RNT / St definition / task) -> 2.1 Default action -> 3 Reference example
(CoT four steps + B1-B4/P1-P3 evidence clauses + 46-gate example) -> 4 Context (this circuit's local netlist)
-> 5 Output format
```

**`prompts/agent/<model>/<tag>/00_TASK_BACKGROUND.txt`** (plain text, sent only once)
```
Batch instructions (answer file by file, write answers back to each file, output format) -> all shared sections above -> output format -> per-circuit file instructions
```

**`prompts/agent/<model>/<tag>/0001__*.txt`** (per circuit, short)
```
# Circuit 0001: ...
Apply the shared background rules ... output a single JSON object ...
# 4 Context
<gate-level netlist after subgraph expansion, one gate instance per line + Pred/Confidence/SP_0/SP_1/St/Fanout>
<<<PROMPT-END>>>
# ===== ANSWER AREA =====
<<<ANSWER-BELOW>>>
```

`prepare.py` asserts that **the shared sections of all circuits are byte-for-byte identical**, otherwise it refuses to extract a single background file.

## 4. Wiring into trojanScope.py

Three new stages added (the original `all / stage1 / stage2` behavior is byte-for-byte unchanged):

| `--stage` | Call chain | Description |
|---|---|---|
| `all_local` | `run_stage1()` -> `run_stage2_prepare(prompt_mode="local")` -> **for each model in `--prompt-models`** `run_stage2_local()` | Fully local in one pass: sota classification statistics -> one complete prompt set per model -> invoke each open-source model -> corrected results + statistics |
| `agent_prepare` | `run_stage1()` -> `run_stage2_prepare(prompt_mode="agent")` | One set per commercial model (shared background + per-circuit context), **stop here and wait for answers** |
| `agent_collect` | `run_agent_collect()` | `--answer-model` selects which model directory to collect -> read the answer area -> statistics -> final results |

```bash
P=/home/xzj/anaconda3/envs/GNN/bin/python
cd /home/xzj/TrojanScope/paper_src/trojanScope_code

# 1 Open-source models: each model has its own complete prompt set, closed loop locally in turn (--limit 0 = all)
$P trojanScope.py --stage all_local --tag en_v1 --limit 0 \
    --prompt-models qwen3.8:27b,gpt-oss:120b

# 2 Commercial agents: each agent has its own independent prompt set and answer area
$P trojanScope.py --stage agent_prepare --tag en_v1 --limit 0 \
    --prompt-models claude-opus-4,gemini-3.1-pro
#    For each model directory: copy the entire 00_TASK_BACKGROUND.txt to the agent,
#    have it open 0001__*.txt one by one in ascending filename order and write the answer after each <<<ANSWER-BELOW>>>.
$P trojanScope.py --stage agent_collect --tag en_v1 --agent-list --answer-model claude-opus-4
$P trojanScope.py --stage agent_collect --tag en_v1 --answer-model claude-opus-4

# 3 Re-run a single step on its own (for debugging)
$P -m llmVerification.pipeline prepare --tag en_v1 --limit 2 --prompt-mode both \
    --prompt-models qwen3.8:27b,claude-opus-4
$P -m llmVerification.pipeline local --tag en_v1 --llm-model qwen3.8:27b
$P -m llmVerification.pipeline list  --tag en_v1 --answer-model claude-opus-4
$P -m llmVerification.pipeline agent --tag en_v1 --answer-model claude-opus-4
```

**Do not confuse the three "model names"**: `--model` is the Stage-1 sota weight (st075);
`--prompt-models` is the list of models for which prompts are generated; `--llm-model` is the model actually called via ollama
(specified item by item by `--prompt-models` in `all_local`); `--answer-model` selects which agent directory to collect from.

Both `all_local` and `agent_prepare` first run `run_stage1()`: it calls the sota weight and frozen decision specified by
`config/model/st075.yaml`, outputs classification statistics (meanFPR / R / P / TriF1 / GDR / three FPR definitions),
and then `verifier_opts()` explicitly passes Stage-1's `score_dir` to `prepare.run()`.

**Scale note**: with the full `--limit 0`, 95 of the 1428 test graphs have 0 candidate decisions,
so **every model** generates **1,333 prompts** (two models = 2,666 prompts, about 95 MB of text).
At roughly 21 s per qwen call this is about 8 hours, and at roughly 72 s per gpt-oss call about 27 hours;
run a `--limit 3` self-check first before going full. The agent path is not subject to this limit (humans can work in batches).

## 5. Methodological red lines

1. **The English pipeline is not the paper's Chinese-language protocol**. The paper tables come from `run_llm_eval.py` with the Chinese
   `paper_prompt_parts.json`; this pipeline fixes the English `paper_prompt_parts_en.json`.
   The two sets of results **must never be mixed**; use a unified `en_` prefix for tags. To include English results in the paper,
   the entire table must be re-run (including all ablation arms and commercial models).
2. **The St formula is unified**: templates, per-gate values, and the paper's Definition 1 all use
   `St = exp(-2·SP_0·SP_1)`; `template.self_check()` runs on every prepare.
3. **No cherry-picking**: the default `selection=all_with_cand` covers all 1428 graphs and keeps any circuit with
   >=1 candidate gate flagged by the frozen decision; `selection=sample` is the paper's 62-circuit protocol (20 per infected family +
   all detected benign-family graphs). `--limit N` **is for pipeline self-checks only**.
4. **Deterministic experiments must use `--no-cache`**: the ollama cache key includes prompt+options,
   so a "repeated run" with caching enabled merely re-reads files.
5. Changing score_dir / decision / variant / language / **model set** requires a **new tag**; do not overwrite in place;
   `state/<tag>/manifest.json` records the `prompt_models` of that run — check it before swapping models.
6. The background filename is fixed as `00_TASK_BACKGROUND.txt` (plain text, with no formatting dependencies beyond markdown heading syntax).

## 6. Disposition of old folders (already executed)

The author instructed on 2026-11-13 that "old folders should be deleted to avoid confusion". To avoid irreversible loss of historical experiment data,
**they were moved out of the code tree as a whole into an archive area** (no longer present in the repository, equivalent to deletion;
they can be physically deleted later once confirmed unnecessary):

```
/home/xzj/TrojanScope/_archive/llmVerification_20261113/
├── legacy/        223 files / 32 MB   old finetune workspace (not imported by the new pipeline or the paper chain)
├── business/      607 files / 19 MB   old external-model export/collection scripts + collected Claude/Hy4 answers
├── prompt_zh/     1455 files / 32 MB  old Chinese prompt artifacts
├── prompt_en/      135 files / 3.4 MB old English prompt artifacts
├── cache/          820 files / 6.5 MB old ollama cache
├── _*.py (7 files) + _benign_probe.jsonl                 one-off diagnostic scripts
└── old_prompts_smoke_en/                                 smoke artifacts of the old structure (no model layer)
```

**Retained**: `pipeline/`, `core/`, `prompts/`, `state/`, `answers/`, `results/`,
and the paper reproduction chain `run_llm_eval.py` / `prompt_builder.py` / `result_analyzer.py` /
`local_llm.py` / `rule_post.py` (`llmVerification/__init__.py` and the old `--stage stage2`
still import the first three; deleting them would break the entry point). Historical metrics and checkpoint jsonl files inside `results/` are paper data and were left untouched.

> Note: `PromptBuilder` still writes Chinese/English prompts to disk, but the paths in `config/sota.yaml` and `util/paths.py`
> have been changed to `llmVerification/results/_pipe_prompts/{zh,en}`, so the old directory names
> `prompt_zh/` / `prompt_en/` **will not be recreated**; the new `prepare.py` also explicitly redirects during its run
> and restores afterwards, without affecting the numeric protocol of the paper reproduction chain.

## 7. Paper reproduction chain (frozen, do not change)

`run_llm_eval.py` + `prompt_builder.py` + `result_analyzer.py` + `core/templates/paper_prompt_parts*.json`
still handle reproduction of the paper's Chinese-language tables. The re-run queue for the 2026-11-13 St formula correction was stopped per the author's instruction:
`guard_v2/qwen` 62/62 done, `guard_v2/gpt-oss` 27/62 (jsonl checkpoints retained),
`origshot_v2` not started; log at `/tmp/rerun_st_v2.log`. Resume with the same tag to skip completed circuits automatically.

---

## 8. From 2026-11-14: frozen Stage-1 + unified structured report template (mandatory for this and subsequent rounds)

### 8.1 Sole experiment entry point

    python -m llmVerification.pipeline experiment --tag <tag> [--limit N]
    python -m llmVerification.pipeline status    --tag <tag>
    python -m llmVerification.pipeline report    --tag <tag>

`experiment.run()` completes in order: frozen-decision verification -> construction of both prompt types -> 2 models x full local
direct invocation -> unified report. `--limit >0` is only for pipeline self-checks and produces no publishable numbers.

### 8.2 Frozen Stage-1 (enforced in code, not dependent on remembering CLI flags)

`pipeline/experiment.py::STAGE1` hardcodes: the score directory
`data/scores/stband_s085m_infer` (st085m / seed 2021 / 1428 npz files),
the weight `train/runs/2026-11-13/..._stband_s085m_s2021_..._bestloss_cuda:3.pth`,
and **node labels = pure model `DEC.pure(s, 0.99)`** (not the `DEC.decide()` frozen decision).
`verify_stage1()` checks stage1.json, the model, the weight, the graph count, and the SHA-1 of (y, s) contents;
any drift triggers `SystemExit` directly; the SHA-1 is written into the report. The CLI `--score-dir` is ignored with a warning.

The injection point is `run_llm_eval.prepare(..., pred_override=...)`; **with the default None it is byte-for-byte equivalent**,
so the paper reproduction chain is unaffected. Stage-1 labels drive subgraph seeds, context, cand_ids, and statistics together,
so nothing can get out of sync.

### 8.3 Specifications of this round's experiment

| Item | Value |
|---|---|
| Stage-1 | `st085m_s2021_pure_099`, 1428 graphs, sha1 `edf36cd5cf8a...` |
| Models | `gpt-oss:120b`, `gemma4:31b` (serial direct invocation via local ollama) |
| Prompt types | Both `local` and `agent` English prompts **constructed in per-model directories** |
| Execution scope | **Only local executed in full**; agent constructed but not executed (author's decision) |
| Circuit selection | Only circuits with >=1 candidate gate flagged by pure (1362/1428); the 66 with no candidates do not call the LLM |
| Invocation parameters | Temperature 0 / seed 0; gpt-oss num_predict=16384 (`think:false` has no effect); gemma4 explicitly `think=False` + ctx 32768 + num_predict 2048 |

If gemma4 keeps the defaults `think=None` / ctx 65536 / 8192 budget, a single call takes >8 min and writes no answer;
after correction, measured 15-45 s with 10-46 output tokens of valid diff JSON.

### 8.4 * Unified structured report template (mandatory for every experiment)

At the end of `scoring.finalize()`, `report.build_unified(tag)` is **mandatorily** called,
and `experiment.run()` refreshes it once more at the end; the `report` subcommand can also be run standalone and
`report.assert_template(tag)` verifies that all files are present.
**Every new experiment must produce this set of files; printing a few numbers in the terminal is not sufficient.**

`results/<tag>/_UNIFIED/`:

| File | Content |
|---|---|
| `report.md` / `report.json` | Fixed 8-section human-readable report / machine-readable full four-dimensional summary |
| `runs.json` | Frozen-spec fingerprint + model x prompt-type execution status matrix |
| `label_check.json` | Recomputed totals / denominators / flip counts from the three-level labels, checked item by item against the summary; all must PASS |
| `overall.csv` | Before / after / change for each group overall (family-equal-weight macro average) |
| `by_dataset.csv` | All metrics and changes for each group x 20 datasets |
| `by_family.csv` | All metrics and changes for each group x 4 benchmark families |
| `flip_quadrant.csv` | pos->neg / neg->pos four quadrants, at family and dataset level |
| `wrong_flip_rate.csv` | Frequency of correct labels flipped wrong: total / denominator / ratio / per thousand nodes |
| `labels_index.csv` | Three-level label summary for all 1428 circuits x each group |
| `labels_<model>__<prompt>.npz` | Per-node `y%04d` / `p%04d` / `l%04d` three-level labels |

The template guarantees the five things the author required: (1) before/after **per-dataset** metrics and changes (in percentage points)
by model x prompt type; (2) explicit **total / denominator / ratio** for the wrong-flip frequency;
(3) pos->neg and neg->pos counts by **benchmark family**, including the number of "correct labels flipped wrong";
(4) results splittable along four dimensions: model / prompt type / dataset / benchmark family;
(5) coverage of all test-set circuits with true labels, Stage-1 labels, and post-LLM-correction labels retained,
so every number can be recomputed node by node from the three-level labels.

### 8.5 Resume from checkpoint and progress

- Answers land in `answers/local/<model>/<tag>/`, and `run_local` skips existing answers;
  the disk cache key includes model / options / think / prompt, and `--force` disables the cache as well;
- The `answers` column of `status` is live progress, and `final=` is the number of circuits fully tallied;
- After a process interruption, re-run the same `--tag`: `experiment` verifies the state fingerprint matches, skips
  prepare, then fills in missing answers before finalizing;
- Long-running task:
  ```
  nohup /home/xzj/anaconda3/envs/GNN/bin/python -u \
      -m llmVerification.pipeline experiment --tag <tag> \
      > /work/llm_full_<tag>.log 2>&1 < /dev/null &
  ```

### 8.6 New methodological red lines

- Stage-1 in this pipeline is **pure** and must not be mixed with LLM results from the paper's Chinese / decide protocol;
- agent groups are marked `constructed / NOT executed` in the report, and **no numbers may be fabricated**;
- incomplete groups are marked `PARTIAL x/y`, and smoke results must not be treated as final numbers;
- changing the model / prompt type / Stage-1 protocol / circuit-selection scope requires a new `--tag`;
- reports are always recomputed by scripts from `per_circuit.jsonl` and the three-level labels; filling in tables by hand is forbidden.
