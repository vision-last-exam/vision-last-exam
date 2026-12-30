# Airgapped Frontier Self-Evaluation & Adversarial Baseline Report (`med-liver-4dct-001`)

## 1. Harbor Docker Environment Verification

- **Oracle (`harbor run -p tasks/med-liver-4dct-001 -a oracle -e docker`):** `reward = 1.0`, `exceptions = 0` (`13 s`).
- **Nop (`harbor run -p tasks/med-liver-4dct-001 -a nop -e docker`):** `reward = 0.0`, `exceptions = 0` (`11 s`).
- **Verifier Robustness (`scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-extreme-values`):** `10/10` PASS.
- **Adversarial Fuzz Suite (`authoring/fuzz_verifier.py`):** `55/55` PASS.
- **Validator & Media Audit (`scripts/validate_tasks.py`, `scripts/prescreen_media.py`, `exiftool`):** `0` errors, `0` warnings, `0` example leaks, `0` periodic series, `16` lossless PNGs (`0.87 MiB`), zero EXIF/text metadata chunks.

## 2. Airgapped Frontier Model Evaluation (`GPT-6.3 Astra`, `xhigh` reasoning)

- **Setup:** Isolated Harbor Docker container (`codex` harness, `model = gpt-6.3-astra`, `reasoning_effort = xhigh`, `disable_web_search = true`, `authoring/` completely excluded from the container filesystem, `0` web searches, `0` network commands).
- **Completion & Validity:** Completed cleanly in **`77m 15s`** agent wall time (`78m 37s` total Harbor job; `exception = null`; `valid_submission = true`; `79` shell executions, `101` `view_image` calls, `56,616` output tokens including `32,798` reasoning output tokens).
- **Aggregate Score:** **`reward = 0`** | **Exact Cases Passed: `1/4` (`25.0%`)**
  - **`phase_order` (4-phase chronology):** `3/4` exact cases (`75.0%`), `14/16` individual phase slots (`87.5%`)
  - **`lesion_lobe` (SO(2) rotation-inverted anatomical lobe):** `2/4` exact (`50.0%`)

### Per-Case Breakdown

| Case | Source | Target `phase_order` (NC / ART / PV / DEL) | Astra `phase_order` | Phase Slots | Target Lobe | Astra Lobe | Pass |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| `case_01` | P67 | `C / A / D / B` | `C / A / D / B` | 4/4 | `right` | `right` | **PASS** |
| `case_02` | P23 | `A / C / B / D` | `A / C / B / D` | 4/4 | `left` | `right` (miss) | **FAIL** |
| `case_03` | P66 | `D / B / C / A` | `D / B / C / A` | 4/4 | `left` | `right` (miss) | **FAIL** |
| `case_04` | P58 | `B / D / A / C` | `A / D / B / C` | 2/4 | `right` | `right` | **FAIL** |

### Root-Cause Failure Diagnosis

With full Python/OpenCV/NumPy/SciPy execution (`align_sift.py`, `alignboth.py`, `analyze_align.py`, quantile normalization, cross-phase residual heatmaps, and `101` visual inspections), `GPT-6.3 Astra (xhigh)` empirically demonstrated both genuine solvability (`case_01` passed cleanly; `phase_order` solved `4/4` on `case_01`, `case_02`, and `case_03`) and two irreducible super-decoding failure modes:
1. **Couinaud Anatomical Hepatic Lobe Inversion (`2/4`):** Despite decoding `phase_order = 4/4` on both left-lobe studies (`case_02` P23 and `case_03` P66), Astra misclassified BOTH Couinaud Segment IVa/II medial left-lobe tumors as `"right"` lobe (collapsing to `"right"` across all 4 cases). Because Segment IVa lesions sit anterior-medially and slightly to the patient's anatomical right of the vertebral midline, correctly distinguishing `"left"` vs. `"right"` requires anchoring Cantlie's line from the IVC, middle/left hepatic veins, umbilical fissure, and cardiac border inside the rotated 3D CT anatomy rather than relying on vertebral-midline or liver-bulk heuristics.
2. **Wide-Window 4D Hemodynamic Chronology (`3/4` cases, `14/16` slots):** On `case_04 (P58)` (a kidney-free hepatic-dome study under wide soft-tissue window randomization `WW = 348–449 HU`), Astra correctly identified `arterial` (`D`) and `delayed` (`C`) but swapped `non_contrast` (`B`) and `portal_venous` (`A`), failing to distinguish unenhanced cardiac/aortic baseline attenuation from portal-venous vascular/parenchymal enhancement.

## 3. Zero-Image, Classical CV, Entropy-Hybrid, 3D Registration & Tabular LOPO-ML Baselines (`0/27` Pass)

All 27 attacks in `authoring/classical_cv_baselines.py` (saved in `authoring/baseline_report.json`) achieved **`reward = 0`**:

| Attack Family | Attacks Tested | Max Exact Cases | Phase Slot Range | Max Lobe | Reward |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Zero-image / prior / PNG filesize / 10k MC | 5 | `0/4` (`0/10,000` MC) | `18.8%–25.0%` | `2/4` | `0` |
| Global stats, Shannon entropy, contrast, Laplacian/Sobel, FFT | 9 | `0/4` | `25.0%–43.8%` | `3/4` | `0` |
| Domain CV (spine-aorta, bone-excl p99.5, entropy+p99.5 hybrid, blind 3D reg) | 4 | `0/4` | `25.0%–43.8%` | `3/4` | `0` |
| Oracle-phase ablations (upright DoG, 3D reg, constant right/left) | 4 | `3/4` (with oracle phases) | `100%` (oracle) | `3/4` | `0` |
| Supervised LOPO Tabular ML over all 22 features (RF, LogReg, SVM, KNN, GBDT) | 5 | `0/4` | `18.8%–31.2%` | `3/4` | `0` |

*Artifacts archived under `authoring/astra_xhigh/`: `answer.json`, `report.json`, `run_summary.json`.*
