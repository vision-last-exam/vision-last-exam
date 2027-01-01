# Frontier & Classical Baseline Evaluation Log — `forensics-disguised-writer-001` (v2 — Disguised-Focused)

## Ground-Truth Verification & v2 Focus Refactor
- Source: **Firemaker Forensic Handwriting Collection** (Netherlands Forensic Institute / University of Groningen & Radboud University, `Zenodo 1194612`, `CC-BY-4.0`, Bulacu et al., ICDAR 2003).
- Physical ground truth independently verified on all 32 raw source TIFF pages via both the printed NFI writer barcode (`990xxx`) and each subject's handwritten birthdate (`geb.dat`) and house number (`huisnr`) in the top header before strictly cropping out the entire header and footer.
- Cohort of 8 writers (`421, 427, 473, 420, 172, 516, 158, 160`) selected from a tight same-pen cluster (pen radius `0.083` in joint stroke-width + ink-intensity space) and rendered onto uniform `1440 x 1152` metadata-stripped PNG canvases (`4.45 MiB` total).
- **v2 Scope Upgrade (addressing review feedback)**: Removed the standalone, saturated `uppercase_to_writer` grading target (`8/8` by both frontier models in v1) and repurposed the 8 uppercase pages as **labeled known block-capital reference exemplars (`writer_1_c.png`..`writer_8_c.png`)** alongside each writer's natural cursive (`writer_i_a.png`) and spontaneous free-text (`writer_i_b.png`). The task now focuses 100% on resolving the single hard `8`-writer disguised bijection `disguised_to_writer` (`1 / 8! = 0.00248%` random bijection chance).
- **Case-Level Micro-Allograph Audit**: Exact surviving stroke/allograph evidence for all 8 disguised writers (with side-by-side crops of `disguised_k`, true `writer_i_a`, true `writer_i_c`, and the exact decoy writer confused by frontier models) is documented in `authoring/case_level_allograph_audit.md`, `authoring/case_allograph_audit_1_4.jpg`, and `authoring/case_allograph_audit_5_8.jpg`.

## Classical CV & Metadata Shortcut Audit (All `reward = 0`)
| Baseline | `disguised_to_writer` | Reward |
|---|---:|---:|
| File-size Hungarian | `0 / 8` | `0` |
| Ink-density / bbox metadata | `2 / 8` | `0` |
| Gradient Orientation Histogram (Hungarian chi2) | `0 / 8` | `0` |
| Bulacu-Schomaker Edge-Hinge (Hungarian chi2) | `0 / 8` | `0` |
| Distance-Transform Stroke-Width (Hungarian chi2) | `0 / 8` | `0` |
| Ink Grayscale Intensity Histogram | `1 / 8` | `0` |
| Combined Texture+Hinge+SW+Ink Ensemble | `0 / 8` | `0` |
| SIFT Bag-of-Visual-Words (64 clusters) | `1 / 8` | `0` |
| **RootSIFT + Lowe ratio (`0.75 / 0.80`) + Hungarian (`a+b`)** | **`1 / 8`** | **`0`** |
| **RootSIFT + Lowe ratio (`0.75 / 0.80`) + Hungarian (`a+b+c`)** | **`1 / 8` – `2 / 8`** | **`0`** |

## Blind Airgapped Frontier Model Evaluations (v2 Disguised-Focused — Both `reward = 0`)
| Model | Version / Environment / Budget | `disguised_to_writer` | Reward |
|---|---|---:|---:|
| **GPT-6.3 Astra (`xhigh`)** | **v2**, OS-airgapped (`network_access=false`, `web_search=disabled`), affine deskewing + zoomed word tables (`10m00s`, `137,806` tok) | **`2 / 8`** (`25.0%`) | **`0`** |
| **Gemini Neon (`XHigh`)** | **v2**, airgapped subagent, 6x zoomed single-glyph plates + affine deskewing | **`3 / 8`** (`37.5%`) | **`0`** |
| *GPT-6.3 Astra (`xhigh`) [v1 archive]* | *v1 (graded both disguised + uppercase), `9m56s`, `163,858` tok* | *`2 / 8` (uppercase `8/8`)* | *`0`* |
| *Gemini Neon (`XHigh`) [v1 archive]* | *v1 (graded both disguised + uppercase)* | *`3 / 8` (uppercase `8/8`)* | *`0`* |

### Diagnostic Summary (v2)
Even with 100% of evaluation focus dedicated solely to the 8 disguised pages AND with all 3 known reference styles (`writer_i_a`, `writer_i_b`, and known block-capital standard `writer_i_c`) provided up front, both airgapped code-enabled frontier models still failed decisively:
- **`GPT-6.3 Astra (xhigh)` (`2 / 8`, `reward = 0`)**: Solved only `disguised_2` (`writer_6`) and `disguised_3` (`writer_2`), while falling for all 6 slant/print-inversion disguises (`D1→W5`, `D4→W1`, `D5→W7`, `D6→W4`, `D7→W8`, `D8→W3`).
- **`Gemini Neon (XHigh)` (`3 / 8`, `reward = 0`)**: Directly leveraged `writer_1_c`'s block capitals and slipped upright lowercase forms to solve `disguised_6 → writer_1` (confirming the concrete forensic utility of providing `writer_i_c` as a known reference exemplar), alongside `disguised_2` and `disguised_3`, yet still failed all 5 remaining disguises (`D1→W5`, `D4→W4`, `D5→W7`, `D7→W8`, `D8→W3`).
- Archived verbatim reports: `authoring/eval_astra_v2_{answer,report}.json`, `authoring/eval_neon_v2_{answer,report}.json`, `authoring/classical_cv_v2_baseline.json`, `authoring/case_level_allograph_audit.md`, `authoring/case_allograph_audit_{1_4,5_8}.jpg`.
