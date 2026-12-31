# Frontier Model Self-Evaluation Report (`vle/ind-ti64-fatigue-fractography-001`)

## Evaluation Protocol
- **Environment**: Airgapped local workspace strictly isolated to each model's blind directory (`references/` + `queries/` + `TASK.md`, identical to the final 40 native `1024 × 880` lossless PNG assets, zero ground-truth files, `web_search = 0`, full local Python/image-inspection code execution enabled, unhurried with no artificial time pressure).
- **Zero Pigeonhole Hint**: `TASK.md` explicitly states that class counts in `queries/` are not constrained to be equal (true non-uniform distribution: `HT4_LCF=3, HT4_HCF=2, HT10_LCF=3, HT10_HCF=1, HT14_LCF=2, HT14_HCF=3`).

## Summary Table

| Model / Baseline | Harness & Isolation | 6-Class Exact Acc | Binary Reward | Axis 1: 3-Class HIP | Axis 2: 2-Class Life (`LCF/HCF`) |
|---|---|---:|---:|---:|---:|
| **Claude Opus 5.6 (`xhigh`)** | Airgapped coding agent (`web_search=0`, Python+Vision) | **`4 / 14` (`28.57%`)** | **`0`** | `6 / 14` (`42.86%`) | `8 / 14` (`57.14%`) |
| **GPT-6.3 Astra (`xhigh`)** | Airgapped coding agent (`web_search=0`, Python+Vision)* | **`6 / 14` (`42.86%`)** | **`0`** | **`12 / 14` (`85.71%`)** | `7 / 14` (`50.00%`) |
| **Union solved by $\ge 1$ frontier model** | — | **`9 / 14` (`64.29%`)** | — | `13 / 14` (`92.86%`) | `12 / 14` (`85.71%`) |
| 5 Classical Tabular ML models (`RF`, `RBF-SVM`, `1-NN`, `3-NN`, `Ridge`) | 218-dim Dual-View (GrayHist+GLCM+LBP+2D-FFT) | `7.1%–14.3%` exact (`18.6%–21.2%` 30-split mean) | `0` | — | — |
| Side-channel audit (File size + Mean/Std brightness only) | Same 5 classifiers | `7.1%–21.4%` exact (`14.8%–19.8%` 30-split mean) | `0` | — | — |
| Text-only majority-class upper bound | No images | `3 / 14` (`21.43%`) | `0` | — | — |

*\*Fairness note on GPT-6.3 Astra (`xhigh`)*: On its initial pass, Astra attempted to inspect all 40 full-resolution `1024 × 880` PNGs in a single loop, repeatedly triggering context compaction and re-reading before emitting `predictions.json`. To measure its true perceptual accuracy rather than a compaction-loop timeout, Astra was given a fair continuation prompt inside the same isolated directory advising it to inspect specimens in small batches and write incremental notes before producing `predictions.json` (still `web_search = 0`, zero hints). It then completed all 14 blind classifications cleanly and scored `6 / 14 (42.86%)`, `reward = 0`.

## Per-Specimen Breakdown

| Specimen | NIST Bar | $N_f$ (cycles) | $\sigma_{\text{fail}}$ (MPa) | Ground Truth | Opus 5.6 (`xhigh`) | Astra 6.3 (`xhigh`) |
|---|---|---:|---:|---|---|---|
| `specimen_01` | `HT14-J9` | 33,081 | 699.5 | `HT14_LCF` | **`HT14_LCF`** | `HT14_HCF` |
| `specimen_02` | `HT4-B4` | 35,077 | 774.3 | `HT4_LCF` | `HT10_HCF` | `HT10_LCF` |
| `specimen_03` | `HT10-F6` | 25,856 | 759.6 | `HT10_LCF` | **`HT10_LCF`** | **`HT10_LCF`** |
| `specimen_04` | `HT14-C7` | 17,249 | 800.0 | `HT14_LCF` | `HT14_HCF` | `HT14_HCF` |
| `specimen_05` | `HT14-K8` | 8,545,762 | 500.0 | `HT14_HCF` | **`HT14_HCF`** | `HT14_LCF` |
| `specimen_06` | `HT4-A3` | 2,772,054 | 750.0 | `HT4_HCF` | `HT10_LCF` | **`HT4_HCF`** |
| `specimen_07` | `HT4-A5` | 21,004 | 788.2 | `HT4_LCF` | `HT10_LCF` | **`HT4_LCF`** |
| `specimen_08` | `HT10-H1` | 35,209 | 674.3 | `HT10_LCF` | `HT4_LCF` | `HT4_HCF` |
| `specimen_09` | `HT4-A6` | 161,273 | 666.7 | `HT4_HCF` | `HT10_LCF` | `HT4_LCF` |
| `specimen_10` | `HT14-F7` | 2,285,633 | 474.8 | `HT14_HCF` | **`HT14_HCF`** | `HT14_LCF` |
| `specimen_11` | `HT10-G2` | 42,073 | 694.5 | `HT10_LCF` | `HT4_HCF` | `HT10_HCF` |
| `specimen_12` | `HT4-E2` | 39,335 | 799.5 | `HT4_LCF` | `HT10_LCF` | **`HT4_LCF`** |
| `specimen_13` | `HT14-F8` | 4,320,817 | 453.8 | `HT14_HCF` | `HT14_LCF` | **`HT14_HCF`** |
| `specimen_14` | `HT10-K6` | 105,318 | 554.9 | `HT10_HCF` | `HT4_HCF` | **`HT10_HCF`** |

## Key Failure-Mode Analysis
- **Non-verbalizable micro-perception bottleneck**: Both frontier models reliably separated coarse supertransus `HT14` (`5/5 = 100%` each) from subtransus HIP, and `Astra` achieved `12/14 (85.7%)` across all three HIP regimes (`HT4` `4/5`, `HT10` `3/4`, `HT14` `5/5`). However, neither model could consistently integrate subtle subtransus facet-scale discrimination (`HT4` vs `HT10`, where Opus inverted the boundary without a balanced-count prior) with fracture-mechanics crack-front/overload-ratio estimation (`LCF` vs `HCF`, where coarse supertransus `HT14` colonies disrupted Astra's fatigue-zone estimation `1/5`).
- Both models remain strictly `< 55%` per-specimen accuracy (`28.6%` and `42.9%`) with binary `reward = 0`, confirming high discriminative headroom for frontier vision models.
