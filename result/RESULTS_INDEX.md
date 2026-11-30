# Results index

Every number below is traceable to a plaintext file in `results/` and a generator in
`evaluation/`. All metrics are **macro over the 17 infected datasets** (per-dataset pool,
then equal-weight mean), decision-stage protocol unless marked PURE.

## 0. Per-circuit raw results — the five released seeds

The five files below are the **raw per-circuit results** behind the five-seed main
table (Table II): for every infected and benign dataset they list every netlist with
circuit size, Trojan size, detected/FP/FN counts, Recall, FPR, Precision and F1,
followed by a per-dataset summary and a 17-dataset overall summary. Each file is the
single-model output of one released checkpoint, fixed split `1794999084`, frozen
decision (M1=18 / M2=300 / rho=0.6 / Kmin=4 / T=3):

| File | Init seed | Checkpoint | Macro17 R / P / F1 / FPR / GDR |
|---|---|---|---|
| `trojanScope_seed1795040001.md` | 1795040001 | `checkpoints/seed_1795040001_bestloss.pth` | 85.84 / 97.77 / 91.11 / 0.0125 / 99.04 |
| `trojanScope_seed1795040102.md` | 1795040102 | `checkpoints/seed_1795040102_bestloss.pth` | 86.62 / 97.63 / 91.51 / 0.0129 / 99.10 |
| `trojanScope_seed1795040203.md` | 1795040203 | `checkpoints/seed_1795040203_bestloss.pth` | 85.41 / 97.83 / 90.89 / 0.0119 / 98.81 |
| `trojanScope_seed1795040304.md` | 1795040304 | `checkpoints/seed_1795040304_bestloss.pth` | 86.16 / 97.61 / 91.23 / 0.0122 / 98.94 |
| `trojanScope_seed1795040405.md` | 1795040405 | `checkpoints/seed_1795040405_bestloss.pth` | 85.31 / 97.85 / 90.86 / 0.0115 / 98.84 |

Their mean reproduces Table II exactly: FPR 0.012 / R 85.87 / P 97.74 / F1 91.12 /
GDR 98.94. `per_circuit_5seed.md` is the five-seed mean±std consolidated view of
these same five files.

## 1. Main arm `ds13tb005` — 15 seeds (DEC)

Source: `results/ds13_15seed.txt`; generator: `evaluation/_ds13tb005_15seed.py`.

| Aggregate | FPR | R | P | F1 | GDR |
|---|---|---|---|---|---|
| All 15 seeds | 0.05±0.02 | 87.40±2.06 | 90.93±2.66 | 88.21±1.84 | 95.50±1.85 |
| Original 5 seeds (0001–0405) | 0.03±0.01 | 87.82±2.32 | 92.39±1.61 | 89.33±1.43 | 95.87±1.38 |
| Batch 2 (0506–0910) | 0.06±0.01 | 86.93±2.77 | 89.16±2.66 | 87.11±1.97 | 94.92±2.87 |
| Batch 3 (1011–1415) | 0.05±0.02 | 87.45±1.17 | 91.23±2.89 | 88.17±1.69 | 95.72±1.10 |
| Original 5 + batch 3 | 0.04±0.01 | 87.63±1.74 | 91.81±2.29 | 88.75±1.60 | 95.79±1.18 |
| Best 5 of 15 by test F1 (oracle) | 0.03±0.01 | 88.52±1.78 | 93.37±2.05 | 90.17±0.52 | 96.28±0.73 |

The best-5 seeds are `0203, 1314, 0304, 0102, 1213`. **This row is a test-set selection
and must be labelled as such**; it is not an unbiased estimate and is not part of the
manuscript's main table. The 15-seed and 10-seed full averages are the defensible figures.

## 2. Encoding substitution — 3 seeds, single arm `esl01` (DEC)

Source: `results/enc_3seed_metrics.txt`; generator: `evaluation/_repro_3seed_metrics.py`.
Each entry is (replacement − St) on the same split and seed, mean ± std over 3 seeds;
positive F1 means the replacement scored higher.

| Replacement | ΔFPR | ΔR | ΔP | ΔF1 | ΔGDR |
|---|---|---|---|---|---|
| St → 1−H_B | +0.02±0.06 | −1.83±5.04 | −1.01±4.40 | −1.50±5.61 | −1.38±3.63 |
| St → H_B | +0.01±0.06 | −1.47±2.19 | −2.60±6.65 | −2.26±4.20 | −0.95±0.92 |
| St → P_v | +0.03±0.07 | −8.91±2.64 | −3.58±7.60 | −7.23±3.07 | −8.25±1.86 |

No replacement improves the mean F1 over St. Raw `P_v` is negative in all 3 seeds;
`H_B` in 2 of 3; `1−H_B` is positive in 1 of 3 and therefore indistinguishable from St.
The earlier positive values reported for `1−H_B` / `H_B` do not reproduce under this
three-seed control. All deltas are in percentage points.

## 3. Band sensitivity — 3 seeds (DEC)

Source: `results/band_3seed_metrics.txt`; generator: `evaluation/_repro_band_3seed_metrics.py`.
Delta = shifted band `[0.75,0.85)` (DID 276) minus adopted band `[0.85,1.0)` (DID 275).

| Arm | ΔF1 | ΔP | ΔR | ΔFPR |
|---|---|---|---|---|
| `ds13tb005` | −3.42±2.72 | −6.34±3.01 | −0.35±2.12 | +0.04±0.03 |
| `esl01` | −2.69±3.06 | −3.95±7.16 | −2.30±1.89 | +0.03±0.07 |

Shifting to the lower stealthiness band costs precision, with recall nearly unchanged;
direction is consistent across both arms.

## 4. Full five-column single-seed breakdown

Source: `results/full_metrics_seed0001.txt`; generator: `evaluation/_repro_full_metrics.py`.
Seed `1795040001`, both DEC and PURE@0.05% protocols, for all arms (base, band, encoding).

## 5. LLM verification

Source and generator: `llm_verification/`. The Stage-1 backbone checkpoint is included
in `llm_verification/ckpts/`. Recorded outputs are in `llm_verification/results/`.
The LLM stage calls a local Ollama endpoint at run time; no API key is shipped.

## Protocol notes

* Two FPR conventions exist and must not be mixed: per-dataset mean (all tables here)
  and gate-level pooling (used only in the benign analysis of the manuscript).
* PURE@0.05% for some encoding arms is unusable because the reverse-solved threshold
  saturates at 1.0 on certain seeds; the encoding-substitution table therefore reports
  DEC only.
