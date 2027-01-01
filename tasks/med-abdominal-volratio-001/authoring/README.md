# Authoring & Verification Notes — `med-abdominal-volratio-001`

## 1. Scientific Motivation & Superhuman Visual Bottleneck (`D02 Clinical Medicine` × `III. Super-Decoding`)

Recovering and strictly ranking the 3D **Spleen-to-Total-Kidney Volume Ratio**
$$R = \frac{V_{\text{spleen}}}{V_{\text{left kidney}} + V_{\text{right kidney}}}$$
across 16 independent clinical abdominal CT patient stacks (`256` axial slices spanning both non-contrast and contrast-enhanced phases) exceeds human visual capacity even for board-certified abdominal radiologists:
- A `10–15%` 3D volumetric ratio difference corresponds to only a **`~3–5%` linear 2D diameter difference** ($\sqrt[3]{1.10} - 1 \approx 3.2\%$) modulated by irregular 3D organ curvature, renal hila, and cranial–caudal elongation across 16 slices.
- Even an **oracle** given exact radiologist masks on each patient's single peak-area slice (`R_peak`) suffers multiple strict rank inversions, and active-slice-count ratios are non-monotonic across the ranking — proving that true multi-slice 3D Cavalieri volumetric integration is required across all 16 patients (`1 / 16! = 4.78 × 10^-14` random baseline).
- Because $R$ is an intra-scan dimensionless ratio of two organ volumes computed over a constant-stride axial stack, physical voxel spacing $(\Delta x, \Delta y, k\Delta z)$ cancels identically — zero sidecar metadata files are required or provided.

## 2. Dataset Provenance & Objective Selection (Zero Reverse-Filtering)

- **Source**: Official validation split (`valid/`) of **AMOS22** (*Ji et al., NeurIPS 2022 Datasets & Benchmarks Track*, `CC-BY-4.0`, mirror `MedOtter/amos22-ct-dataset`), providing consensus radiologist-annotated 3D multi-organ abdominal CT masks.
- **Objective curation criteria** (strictly anatomical/clinical; zero model-error or script-error reverse-filtering):
  1. Native `512×512` clinical abdominal CT volumes containing complete, non-truncated spleen, right kidney, and left kidney with zero gross renal cysts or large splenic infarcts.
  2. Natural clinical phase diversity: **9 non-contrast** and **7 contrast-enhanced** abdominal CT scans, rendered uniformly with the standard clinical abdominal soft-tissue window (`W = 400 HU, L = 40 HU`) in canonical radiological orientation (anterior = top, posterior = bottom, patient right = viewer left, patient left = viewer right), ordered superior-to-inferior with empty first and last boundary slices (`slice_01.jpg`, `slice_16.jpg`).
  3. Constant-stride 16-slice Cavalieri discretization error strictly **`<= 0.96%`** across all 16 patients (`0.08%–0.96%`), yielding **100% identical** strict ordering between full-resolution 3D radiologist GT and the 16-slice Cavalieri stack, with consecutive relative gaps of **`+9.3%` to `+30.7%`** (`> 9×` the worst-case discretization error).
- Full per-case volumetric tables and pixel-accurate radiologist GT contour overlays for every single slice are committed in `authoring/evidence.md`, `authoring/provenance.json`, and `authoring/annotated_gt_overlays/`.

## 3. Anti-Shortcut Classical CV Sweep (`authoring/cv_sweep.py`)

- **42 wide-parameter classical CV baselines tested** (global intensity/percentiles/soft-tissue/edge statistics, anatomical spleen-vs-bilateral-paraspinal ROI intensity-band & Otsu thresholding ratios, and right-vs-left / superior-vs-inferior / per-slice largest connected-component ratios across both ascending and descending interpretations).
- **Result**: **`0 / 42` passed (`reward = 0`)**; best classical config achieved **`kendall_tau = +0.5000`** with only **`2 / 16`** exact position matches (`hemisphere_cc_ratio:right_vs_left_115_230_asc`). Full per-config log archived in `authoring/cv_sweep_results.json`.

## 4. Strict Blind Airgapped Frontier Model Self-Evaluation (`authoring/blind_eval/`)

- **Setup**: Isolated workspace containing only `instruction.md` and `case_01/`..`case_16/` (`256` grayscale JPEGs; zero access to repository, ground truth, provenance, or web search; Python + OpenCV/SciPy/PIL code execution enabled).
- **Solver approach**: Independent frontier Gemini evaluator inspected 4×4 contact sheets and 2×–4× contrast-stretched zooms across all 256 slices, built a hybrid per-slice polygonal ROI + Gaussian-smoothed intensity-threshold + connected-component + edge-corrected Cavalieri segmentation pipeline, and verified ranking stability across 3 estimators.
- **Outcome**: **`10 / 16` exact position matches (`62.5%`), `kendall_tau = +0.9000`, strict `reward = 0`** — proving high genuine visual solvability (`114/120` concordant pairs) while exposing authentic 3D soft-tissue segmentation failures on clinically realistic abdominal CT (notably under-segmenting the superior splenic dome against stomach/liver seam on non-contrast `case_06` by `-36%`, under-segmenting the ascites-surrounded spleen on `case_16` by `-29%`, and mis-estimating early-arterial renal medullary pyramids on `case_08`). Archived verbatim in `authoring/blind_eval/answer.json` and `authoring/blind_eval/report.json`.

## 5. Automated Validation Checklist

- `scripts/validate_tasks.py tasks/med-abdominal-volratio-001`: **PASSED (`0 warnings`)**.
- `scripts/prescreen_media.py tasks/med-abdominal-volratio-001`: **OK** (`256 images, 5.85 MiB`, 0 videos, 0 audio, 0 prompt leaks, EXIF-stripped, `strict_zero_face`).
- `scripts/check_verifier_robustness.py`: **ALL probes PASS**.
- Docker `nop` agent: **`reward = 0`**; Docker `oracle` (`solution/solve.sh`): **`reward = 1` (`16/16`, `kendall_tau = 1.0`)**.
