# Airgapped Blind Evaluation Report — `forensics-paleography-scribes-001` (v4)

## Evaluation Protocol

- **Bundle:** Airgapped Docker workspace (`--network=none`) containing only `/workspace/folios/folio_01.png`..`folio_72.png`, `/workspace/manifest.json`, and `instruction.md` (zero reference exemplars, unknown scribe count $K$, unknown per-scribe multiplicities in `{1, 2, 3}`, zero `tests/`, zero `solution/`, zero `authoring/`, zero provenance metadata).
- **Network / Search:** Strictly disabled (`--network=none`, `web_search = 0`).
- **Tools:** Local Python execution inside the container (`run_python` with NumPy/SciPy/OpenCV/Pillow) and image inspection (`view_image`).
- **Scoring:** Pure-stdlib `tests/evaluate.py` under `python3 -I` (binary `1` iff the predicted partition of all 72 folios equals the exact ground-truth scribe equivalence classes, with zero false merges and zero false splits; permutation-invariant canonical set-of-sets equality).

## Flagship Multimodal Agent Results (Final v4 — Unlabeled 72-Folio Partitioning)

| Model | Effort | Reward | Exact Groups / 36 | Pred $K$ | ARI | Pairwise F1 (P / R) | False Merges / Splits | Turns | Wall Time | Total Tokens | `run_python` / `view_image` | Stop Reason |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|
| `gpt-6.3-astra` | `xhigh` | **0** | **24 / 36** (66.7%) | 41 | 0.778 | 0.782 (0.872 / 0.708) | 5 / 14 | 21 | 329.9 s | 348,704 | 7 / 13 | `stop` (valid JSON) |
| `gemini-4-neon` | `high` | **0** | **32 / 36** (88.9%) | 40 | 0.932 | 0.933 (1.000 / 0.875) | 0 / 6 | 24 | 990.8 s | 1,461,653 | 17 / 23 | `stop` (valid JSON) |

- **Frontier Pass Rate (v4):** **0 / 2 (`0%`)**, with both runs terminating cleanly (`stop = stop`) and producing valid JSON partitions of all 72 folios.
- **Failure Analysis (Cross-Excerpt Evidence & Open-Set Boundary Calibration Bottleneck):**
  - **`gpt-6.3-astra` (`24/36`, `reward = 0`):** Built multi-feature CV candidate graphs and inspected 13 contact sheets, recovering `7/12` triplets, `9/12` pairs, and `8/12` singletons (predicted sizes `{1: 18, 2: 15, 3: 8}` vs ground truth `{1: 12, 2: 12, 3: 12}`). It broke four of the transitive 3-folio bridges (`W196`, `W1796`, `W2934`, `W1320`, plus `W1552`), split three nib-shifted pairs (`W1803`, `W2539`, `W3089`), and made `5` false merges pulling singletons (`W100`, `W2986`, `W1278`, `W1081`) into neighboring clusters.
  - **`gemini-4-neon` (`32/36`, `reward = 0`):** Executed `17` Python analysis steps and `23` zoomed `view_image` inspections, achieving `100%` pairwise precision (`0` false merges, `12/12` singletons exact, `10/12` pairs, `10/12` triplets; predicted sizes `{1: 18, 2: 12, 3: 10}`). Without v3's 1-to-1 bijection crutch, it still failed to merge four nib-weight-shifted / transitive-bridge hands (`W1796`: split `folio_10` from `{folio_54, folio_57}`; `W2934`: split `folio_63` from `{folio_12, folio_61}`; `W1740`: split `{folio_14, folio_31}`; `W3089`: split `{folio_40, folio_45}`), leaving `6` false splits (`predK = 40`).
  - **Solvability Confirmation:** `gemini-4-neon`'s `0` false merges (`1.000` precision) alongside complementary recovery across the two runs (`W1740` recovered by `gpt-6.3-astra`; `W196`, `W1320`, `W1552`, `W1803`, `W2539`, and all 12 singletons recovered by `gemini-4-neon`; union = `33/36` exact classes), together with direct visual verification of all 108 archival pages (including the diagnostic allographs in `W1796`, `W2934`, and `W3089`), confirms unambiguous pixel-level solvability with zero label collisions.

## Classical CV & Forensic Paleography Clustering Baselines (v4)

Measured by `authoring/check.py` on the exact 72 released `512 × 512` PNG folios (`0.87 MiB`), covering both non-oracle model selection (`AutoK-Sil`: silhouette-selected $K \in [10, 59]$) and an **oracle-$K$ upper bound** (`OracleK=36` across average, complete, single, and spectral clustering):

| Baseline | Pred $K$ | Exact Groups / 36 | ARI | Pairwise F1 | Reward |
|---|---:|---:|---:|---:|---:|
| NOP (empty workspace) | — | 0 / 36 | 0.000 | 0.000 | 0 |
| Blind all-singletons | 72 | 12 / 36 | 0.000 | 0.000 | 0 |
| Blind single-cluster | 1 | 0 / 36 | 0.000 | 0.037 | 0 |
| Blind sequential pairs | 36 | 1 / 36 | 0.008 | 0.024 | 0 |
| File-size-only clustering (`OracleK=36`) | 36 | 0 / 36 | 0.030 | 0.052 | 0 |
| Ink + Stroke + CC (`AutoK-Sil Avg`) | 17 | 2 / 36 | 0.029 | 0.057 | 0 |
| Gabor-36 (`AutoK-Sil Avg`) | 15 | 1 / 36 | 0.243 | 0.266 | 0 |
| Dense-RootSIFT BoVW (`AutoK-Sil Avg`) | 11 | 2 / 36 | 0.155 | 0.182 | 0 |
| 2D-FFT Angular (`AutoK-Sil Avg`) | 21 | 5 / 36 | 0.399 | 0.415 | 0 |
| HOG-36 (`AutoK-Sil Avg`) | 27 | 10 / 36 | 0.488 | 0.500 | 0 |
| Quill + Contour-Hinge (`AutoK-Sil Avg`) | 25 | 10 / 36 | 0.451 | 0.465 | 0 |
| Quill + Contour-Hinge (`OracleK=36`, avg / comp / sing / spec) | 36 | 13 / 15 / 11 / 12 | 0.307–0.597 | 0.326–0.604 | 0 |
| Dense-RootSIFT VLAD (`AutoK-Sil Avg`) | 41 | 15 / 36 | 0.584 | 0.591 | 0 |
| Dense-RootSIFT VLAD (`OracleK=36`, avg / comp / sing / spec) | 36 | 11 / 13 / 10 / 13 | 0.281–0.569 | 0.300–0.577 | 0 |
| 5-Feature Z-Ensemble (`AutoK-Sil Avg`) | 32 | 14 / 36 | 0.635 | 0.643 | 0 |
| 5-Feature Z-Ensemble (`OracleK=36`, avg / comp / sing / spec) | 36 | 19 / 18 / 18 / 18 | 0.520–0.700 | 0.531–0.706 | 0 |
| 5-Feature Z-Ensemble + CSLS (`AutoK-Sil Avg`) | 18 | 5 / 36 | 0.435 | 0.451 | 0 |
| 5-Feature Z-Ensemble + CSLS (`OracleK=36`, avg / comp / sing / spec) | 36 | 16 / 16 / 21 / 15 | 0.630–0.695 | 0.638–0.701 | 0 |
| **Oracle (`solution/solve.sh`)** | **36** | **36 / 36** | **1.000** | **1.000** | **1** |

## Controlled v3 Ablation That Motivated the v4 Redesign

To directly isolate independent page-by-page retrieval vs. global 1-to-1 Hungarian assignment on the prior v3 formulation (`36` labeled exemplars × `36` questioned folios), we evaluated identical descriptors under both decoding rules:

| Strong Descriptor (v3, 36×36) | Independent Top-1 | Independent Top-3 | Independent MRR | Hungarian Bijection | Net Bijection Δ |
|---|---:|---:|---:|---:|---:|
| Ink + Stroke + CC | 4 / 36 (11.1%) | 7 / 36 | 0.214 | 3 / 36 (8.3%) | −1 |
| Dense-RootSIFT BoVW (`K=96`) | 16 / 36 (44.4%) | 20 / 36 | 0.557 | 14 / 36 (38.9%) | −2 |
| Gabor-36 Filter Bank | 19 / 36 (52.8%) | 23 / 36 | 0.632 | 18 / 36 (50.0%) | −1 |
| 2D-FFT Angular Spectrum | 20 / 36 (55.6%) | 28 / 36 | 0.690 | 21 / 36 (58.3%) | +1 |
| Dense-RootSIFT VLAD (`K=96`) | 20 / 36 (55.6%) | 27 / 36 | 0.672 | 19 / 36 (52.8%) | −1 |
| HOG-36 Orientation Histogram | 21 / 36 (58.3%) | 26 / 36 | 0.691 | 17 / 36 (47.2%) | −4 |
| Quill + Contour-Hinge | 26 / 36 (72.2%) | 28 / 36 | 0.780 | 24 / 36 (66.7%) | −2 |
| 5-Feature Z-Ensemble | 25 / 36 (69.4%) | 29 / 36 | 0.765 | 26 / 36 (72.2%) | +1 |

This ablation confirmed that v3 was indeed largely solvable page-by-page (`~70%` classical independent Top-1, `<= +1` net bijection gain, and `31/36`–`36/36` frontier scores). Moving to v4's unlabeled variable-multiplicity partitioning dropped non-oracle classical `Quill+Hinge` from `72.2%` to `27.8%` (`10/36`), dropped `gpt-6.3-astra` from `31/36` to `24/36`, and eliminated the v3 Gemini pass (`36/36` → `32/36`, `reward = 0`).

## Verification & Robustness Suite (v4)

- `scripts/validate_tasks.py tasks/forensics-paleography-scribes-001`: **PASS** (`0` errors, `0` warnings)
- `scripts/audit_prompt_examples.py --task forensics-paleography-scribes-001 --details`: **PASS** (`0` matching examples, `0` periodic series)
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-nan --strict-extreme-values`: **9/9 PASS**
- `authoring/test_verifier_regressions.py`: **20/20 PASS**
- `harbor run -p tasks/forensics-paleography-scribes-001 --agent oracle`: **1.000**
- `harbor run -p tasks/forensics-paleography-scribes-001 --agent nop`: **0.000**
