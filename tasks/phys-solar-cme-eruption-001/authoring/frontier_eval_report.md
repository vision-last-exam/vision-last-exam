# Frontier Model Offline Blind Evaluation Report (`phys-solar-cme-eruption-001`)

## Core Summary Table (`web_search = 0`, Full Code Execution, 100% Airgapped)
| Evaluator | Effort / Harness | Reward (Exact) | 5-Class Acc | BalAcc | Cohen $\kappa$ | Axis 1 (`Erupt/Conf`) | Axis 2a (`Quad\|TrueEr`) | Axis 2b (`Quad\|TP_Er`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **All 17 Classical + ML Baselines** | Offline Python | **0** | **0.0%–26.7%** | 0.0%–28.3% | — | — | 0.0%–27.3% | — |
| **Claude Opus 5.6** | `xhigh`, airgapped agent + Python | **0** | **7/15 (46.67%)** | **45.00%** | **+0.310** | 9/15 (60.0%) | 4/11 (36.4%) | **4/6 (66.7%)** |
| **GPT-6.3 Astra** | `xhigh`, airgapped agent + Python | **0** | **9/15 (60.00%)** | **60.00%** | **+0.486** | 9/15 (60.0%) | 7/11 (63.6%) | **7/7 (100.0%)** |
| **Dual-Flagship Complementary Union** | Opus $\cup$ Astra | — | **11/15 (73.33%)** | — | — | — | — | — |

## Per-Case Dual-Flagship Predictions & Complementary Union
| Case | GT | Claude Opus 5.6 (`xhigh`) | GPT-6.3 Astra (`xhigh`) | Outcome |
|---|---|---|---|---|
| `case_01` | `eruptive_NE` | `confined` | `confined` | Both miss |
| `case_02` | `eruptive_NE` | `eruptive_NE` | `eruptive_NE` | Both hit |
| `case_03` | `eruptive_NW` | `confined` | `confined` | Both miss |
| `case_04` | `eruptive_SW` | `eruptive_SW` | `confined` | Opus only |
| `case_05` | `eruptive_NW` | `eruptive_NE` | `eruptive_NW` | Astra only |
| `case_06` | `confined` | `eruptive_SE` | `eruptive_SE` | Both miss (failed eruption AR 12241) |
| `case_07` | `eruptive_SE` | `eruptive_SW` | `eruptive_SE` | Astra only |
| `case_08` | `confined` | `confined` | `confined` | Both hit |
| `case_09` | `eruptive_SE` | `confined` | `eruptive_SE` | Astra only |
| `case_10` | `eruptive_SW` | `eruptive_SW` | `eruptive_SW` | Both hit |
| `case_11` | `confined` | `confined` | `eruptive_SE` | Opus only |
| `case_12` | `confined` | `confined` | `confined` | Both hit |
| `case_13` | `eruptive_SW` | `confined` | `eruptive_SW` | Astra only |
| `case_14` | `eruptive_NW` | `eruptive_NW` | `eruptive_NW` | Both hit |
| `case_15` | `eruptive_SE` | `confined` | `confined` | Both miss |

## Key Failure Analysis & §3.1 Confirmation
1. **Unambiguous §3.1 physical solvability (not noise)**: Whenever GPT-6.3 Astra identified an eruption, it inverted the independent outer-corona `SOHO/LASCO` CME launch quadrant with **`7/7 (100.0%)`** accuracy (`p = 0.006%` vs. 1-in-4 chance); Claude Opus 5.6 achieved `4/6 (66.7%)` with only adjacent-quadrant slips and zero opposite-quadrant errors. Together their complementary union reaches **`11/15 (73.3%)`** across 90 byte-identical PNGs verified by SHA-256.
2. **Authentic frontier bottleneck**: Both flagships wrote multi-stage exposure-normalized base/running difference and radial-ring dimming Python scripts yet stalled at `9/15 (60.0%)` on the eruptive-vs.-confined axis (`reward = 0`). Both were fooled by the classic failed eruption `case_06` (`AR 12241`, misclassified as `eruptive_SE`) and over-relied on outer-ring (`r > 150 px`) dimming pixel thresholds, missing subtle early loop-arcade openings (`case_01`, `case_03`, `case_15`).
