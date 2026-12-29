# Frontier VLM Blind Evaluation — `med-mitosis-subphase-001`

## Solvability Reason (`TASK_DESIGN.md §3.2`)

Each of the 16 queried targets lies centered inside an unclipped `96 x 96` pixel (`23 x 23 um`) native-resolution `0.24 um/pixel` 40x H&E region (`>= 53 px` from all tile boundaries, `>= 167 px` from neighboring queried targets, plate Laplacian sharpness `>= 237.0`) where the complete chromatin architecture and surrounding mitotic cytoplasm are directly visible without occlusion. An ideal visual observer extracts the target label directly from four mutually exclusive, pathognomonic sub-cellular morphologies: smooth-contoured non-dividing dark mimics (`non_mitotic`, e.g., pyknotic bodies in retraction halos, smooth spindle nuclei, and multilobed neutrophils lacking chromosomal spicules), a single condensed linear equatorial plate with feathery chromatin margins (`metaphase`), two balanced opposing separating daughter chromatid poles separated by a clean interzone (`anaphase_telophase`), or disorganized non-bipolar geometries with `>= 3` radiating arms, hollow ring rosettes, or dispersed chromosome clumps (`atypical`). Because all 16 coordinates come directly from published expert-annotated `LUNG-MITO` polygon ground truth (*Scientific Data*, 2026) and every target passed 100% native-zoom and 6x pixel-level audit to exclude soft-focus, clipped, or bridged-ring borderline cases, the mapping to `/workspace/answer.json` is uniquely determined solely from the provided pixels and rubric.

## Protocol

- **Model & Harness:** `gpt-6.3-astra` via Harbor `codex` agent (`reasoning_effort=xhigh`, `web_search=disabled`, `0` web searches, Dockerized task copy excluding `authoring/`).
- **Execution Validity:** `valid_trial = true`, `exception = null`, `valid_submission = true`, agent runtime `19.89 min` (`1193.38 s`, well within the `90 min` limit).
- **Agent Behavior:** Executed `80` Python/shell commands and generated `60` multi-scale native-resolution, contrast-enhanced, and stain-inspection crops across all 16 queried coordinates before emitting a schema-valid `/workspace/answer.json`.

## Quantitative Result

- **Strict Binary Reward:** `0` (`0 / 1`)
- **Overall Per-Query Accuracy:** `13 / 16` (`81.25%`)
- **Exact Plates (all queries on plate correct):** `4 / 7` (`57.1%`)

| Class | Correct / Total | Accuracy |
| :--- | ---: | ---: |
| `non_mitotic` | 3 / 4 | 75.0% |
| `metaphase` | 3 / 4 | 75.0% |
| `anaphase_telophase` | 3 / 4 | 75.0% |
| `atypical` | 4 / 4 | 100.0% |

### Confusion Matrix (rows = GT, columns = `gpt-6.3-astra` prediction)

| GT \ Pred | `non_mitotic` | `metaphase` | `anaphase_telophase` | `atypical` |
| :--- | ---: | ---: | ---: | ---: |
| `non_mitotic` | 3 | 0 | 0 | 1 |
| `metaphase` | 1 | 3 | 0 | 0 |
| `anaphase_telophase` | 0 | 0 | 3 | 1 |
| `atypical` | 0 | 0 | 0 | 4 |

## Failure Analysis (3 Reproducible Misclassified Targets)

All 3 errors occurred on textbook, unambiguous LUNG-MITO figures (zero schema errors, zero timeouts, zero missing keys) and reproduce errors observed on the exact same source cells during earlier authoring evaluation:

1. **`cell_01` (`plate_01`, `(488, 268)`, GT = `anaphase_telophase` [Anaphase], Pred = `atypical`):** Symmetric parallel separating bipolar anaphase plates with clearly visible pale spindle striations and no chromatin bridges or third pole, over-called as `atypical`.
2. **`cell_06` (`plate_03`, `(256, 619)`, GT = `metaphase` [Metaphase], Pred = `non_mitotic`):** Crisp vertical linear equatorial metaphase plate with feathery chromatin margins inside a pale mitotic cell, under-called as a `non_mitotic` mimic.
3. **`cell_07` (`plate_04`, `(938, 258)`, GT = `non_mitotic` [Negative], Pred = `atypical`):** Classic multilobed (3-4 lobed) segmented neutrophil displaying smooth oval nuclear lobes connected by fine filaments, confused for a multipolar `atypical` mitosis.

## Comparison Against Classical CV / LOPO-ML Baselines

- **Strongest of 26 classical CV / texture / morphometry / LOPO-ML attacks:** `LOPO-Full-AdaBoost` = `62.5%` (`10/16`, `exact_plates = 2/7`, `reward = 0`).
- **Plate/color shortcut baselines:** `LOPO-ColorPlate-LogReg` = `6.2%` (`1/16`, `0/7` exact plates) and `LOPO-ColorPlate-RF` = `0.0%` (`0/16`, `0/7` exact plates), confirming zero stain/slide shortcut.
- **Zero-training rule baselines:** `Rule-CC+Ecc+Halo` = `37.5%` (`6/16`, `reward = 0`), `Rule-AngularFFT` = `25.0%` (`4/16`, `reward = 0`).
- **Random guess pass probability:** `4^-16 = 2.33e-10`.
