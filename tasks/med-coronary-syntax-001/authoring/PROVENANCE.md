# Provenance, Unbiased Sampling & Anti-Shortcut Audit (`med-coronary-syntax-001`)

## 1. Upstream Dataset & License Attribution

This task is built exclusively from one real multi-center clinical coronary angiography dataset distributed under **CC-BY-4.0** (full attribution in `NOTICE`):

- **CARDIAG: A Multi-Center Dataset and Benchmark for SYNTAX Segmentation of Coronary Angiograms** — Lau, D. B., Szyjut, J., Malinowski, H., Brzeski, A., Dziubich, T., Targoński, R., Figatowski, T., & Zielińska, N. M. (WACV 2027 / `arXiv:2607.22139`), Zenodo record [`10.5281/zenodo.19958730`](https://doi.org/10.5281/zenodo.19958730), **CC-BY-4.0**. Provides 645 multi-center clinical X-ray coronary cine angiograms with contiguous cine frames (`other_keyframes/`), calibrated DICOM C-arm projection metadata (`primary_angle`, `secondary_angle`, `SID`, `SOD`, `imager_pixel_spacing`), multi-expert AHA/SYNTAX segment masks (`01`–`16c`), catheter masks, stenosis masks, and explicit **expert uncertainty masks** (`uncertainty.png`). Even the strongest supervised deep segmentation model reported in the CARDIAG benchmark (ConvNeXt V2 + DeepLab V3+) reaches only macro $F_1 = 0.456$ across SYNTAX segments.

## 2. Pre-Registered, Baseline-Blind Cohort & Probe Selection Protocol

To guarantee zero selection bias and zero train-split contamination, both angiograms and probe coordinates were selected deterministically on objective archive, DICOM, and geometric visibility criteria **before** evaluating any classical CV baseline or frontier model (full auditable screening log archived in `authoring/selection_manifest.json`):

### 2.1 Case Selection
Starting strictly from CARDIAG's official held-out **`test_split.txt`** (`148` scans; zero overlap with `train_split.txt` / `val_split.txt` or released pretrained weights), we screened cases strictly in `test_split.txt` order against five objective criteria:
1. Contiguous grayscale cine fluoroscopy sequence (`0..N-1`) at `512x512` with `35 <= N <= 65` frames (`2.40–3.87 s` at `15 fps`) and exact keyframe alignment (`r > 0.99` between `img.png` and `other_keyframes/<keyframe_idx>.png`);
2. Complete calibrated DICOM C-arm metadata (`primary_angle`, `secondary_angle`, `imager_pixel_spacing`);
3. Complete arterial tree coverage:
   - **LCA eligible**: contains `05` (LM), `06`+`07` (LAD), at least one diagonal (`09`/`10`), `11`+`13` (LCx), and at least one obtuse marginal (`12a`/`14`);
   - **RCA eligible**: contains `01`+`02`+`03` (RCA main trunk), `04` (PDA), and at least one posterolateral branch (`16`/`16a`/`16b`);
4. **Objective geometric visibility floor:** Every required branch class contains `>= 5` local-centerline candidate pixels satisfying `uncertainty.png == 0`, cross-class clearance `>= 12.0 px`, exact point-vs-median(`12–22 px` annulus) contrast `>= 16.0` gray levels, temporal DSA darkening `>= 18.0` vs. the 95th-percentile pre-contrast frame, and `2D EDT >= 1.6 px` (`>= 65th` percentile local EDT for main epicardial trunks `LAD`, `LCX`, `RCA_main`). This rule automatically disqualifies foreshortened/low-contrast acquisitions (`447`, `411`, `402`, `005`, `323`, `245`, `135`);
5. **Global unique-patient deduplication** (`1` clip per unique `patient_id` across the entire 10-clip cohort) plus **1 documented clinical QC exclusion** (`case 366`, excluded after frame-by-frame wash-in inspection confirmed an upstream CARDIAG `12a` mask error mislabeling a LAD diagonal branch as `OM`).

From the passing pool, we selected the **first 6 unique-patient LCA cases** (`042`, `469`, `171`, `297`, `590`, `597`) and the **first 4 unique-patient RCA cases** (`342`, `122`, `570`, `335`) in `test_split.txt` order, then deterministically shuffled clip ordering (`clip_01`..`clip_10`, fixed seed `20260722`).

### 2.2 Video Encoding & Sanitization
Each contiguous cine run (`other_keyframes/0.png`..`<N-1>.png`) was encoded at native `512x512` grayscale and `15 fps` via `ffmpeg` (`libx264`, `crf = 11`, `preset = slow`, `yuv420p`, `-an`, `-map_metadata -1`, `-movflags +faststart`). All DICOM patient UIDs, study IDs, and clinical site hashes were stripped; only non-identifying optical projection geometry (`primary_angle_deg`, `secondary_angle_deg`, `imager_pixel_spacing_mm`, `sid_mm`, `sod_mm`) is retained in `queries.json`. All 10 MP4s have `0` audio streams, `0` identifying EXIF/container tags (`exiftool` + `ffprobe` verified), and `47.1–48.9 dB` PSNR (`17.19 MiB <= 30 MiB` total).

### 2.3 Exact Bifurcation-Delimited Taxonomy & Probe Selection
To eliminate subjective proximal/mid/distal length-cut boundary ambiguity, the 25 CARDIAG SYNTAX masks are grouped strictly along **anatomical bifurcation boundaries** into **7 mutually exclusive AHA/SYNTAX branch classes**:
- `LAD` (`06, 07, 08`), `DIAG` (`09, 09a, 10, 10a`), `LCX` (`11, 13`), `OM` (`12a, 12b, 14, 14a, 14b`), `RCA_main` (`01, 02, 03`), `PDA` (`04, 15`), `PLB` (`16, 16a, 16b, 16c`).
- Short ostial `LM` (`05`), trifurcation `Ramus` (`12`), `catheter`, and all `uncertainty > 0` pixels are excluded from query candidates.

For each clip, `5` interior vessel probes (`50` total) were sampled directly against the **decoded MP4 `query_frame`** (deterministic seed `20260722`):
- **Strict expert consensus & boundary clearance:** `uncertainty == 0`, strictly inside a single branch class (`2D EDT >= 1.6 px`, local 9×9 centerline peak; main epicardial trunks `LAD`, `LCX`, `RCA_main` restricted to `>= 65th` percentile local EDT so probes sit squarely on primary epicardial lumens rather than minor absorbed atrial/RV twigs), and **`>= 12.0 px`** Euclidean clearance (`12.0–33.4 px`) from every other branch class / uncertainty / catheter pixel across all 50/50 probes.
- **Crisp decoded visibility:** Exact point-vs-median(`12–22 px` annulus) contrast `median(annulus) - I(x, y) >= 16.0` gray levels on the decoded keyframe (`16.0–31.0` clip minima) and temporal DSA darkening `>= 18.0` gray levels vs. the 95th-percentile pre-contrast frame.
- **No parity / pigeonhole shortcut:** Variable per-clip class multiplicities (`0–3` probes per class per clip; global counts `LAD=12, DIAG=5, LCX=6, OM=7, RCA_main=9, PDA=4, PLB=7`), `>= 40 px` mutual probe separation, shuffled probe IDs `P01..P05` (`scripts/audit_prompt_examples.py`: `periodic_series = 0`, `example_leak_lines = []`), random-guess pass chance `7^-50 ≈ 5.6e-43` (even with oracle LCA/RCA side knowledge, `4^-30 * 3^-20 ≈ 2.5e-28`).

## 3. Per-Clip Physical & Acquisition Summary

| Clip | Source ID | Tree | Frames (`15 fps`) | Query Frame | C-Arm `(Primary, Secondary)` deg | MP4 Size (MiB) | PSNR (dB) | Min Clearance to Other Class (px) | Min Median-Annulus Contrast |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `clip_01` | `342` | RCA | 36 (2.40 s) | 17 | `(+8.0°, +25.6°)` LAO Cranial | 1.45 | 48.1 | 24.0 | 16.0 |
| `clip_02` | `469` | LCA | 58 (3.87 s) | 16 | `(-2.8°, +23.4°)` AP Cranial | 2.00 | 48.9 | 13.0 | 16.0 |
| `clip_03` | `335` | RCA | 39 (2.60 s) | 17 | `(+26.9°, +6.4°)` LAO Cranial | 1.50 | 47.9 | 21.0 | 29.0 |
| `clip_04` | `042` | LCA | 41 (2.73 s) | 16 | `(-1.4°, -39.8°)` AP Caudal | 2.22 | 47.1 | 16.4 | 24.0 |
| `clip_05` | `570` | RCA | 42 (2.80 s) | 20 | `(+31.8°, -6.5°)` LAO Caudal | 1.69 | 47.3 | 12.0 | 25.0 |
| `clip_06` | `297` | LCA | 47 (3.13 s) | 25 | `(-38.7°, -16.5°)` RAO Caudal | 1.56 | 47.9 | 14.2 | 21.0 |
| `clip_07` | `597` | LCA | 37 (2.47 s) | 21 | `(+4.9°, -36.8°)` AP Caudal | 1.85 | 47.6 | 12.4 | 21.0 |
| `clip_08` | `171` | LCA | 39 (2.60 s) | 18 | `(-33.9°, -22.4°)` RAO Caudal | 1.59 | 47.4 | 12.4 | 31.0 |
| `clip_09` | `122` | RCA | 37 (2.47 s) | 20 | `(+30.8°, +0.4°)` LAO | 1.43 | 47.6 | 12.0 | 17.0 |
| `clip_10` | `590` | LCA | 48 (3.20 s) | 18 | `(+2.7°, -42.8°)` AP Caudal | 1.89 | 48.1 | 33.4 | 19.0 |

## 4. Classical 2D Cine CV, 3D C-Arm Projection & LOPO ML Anti-Shortcut Verification

Reproducible script: `authoring/run_classical_baselines.py` (results in `authoring/classical_baselines.json`), run strictly on the shipped decoded MP4s and graded via `tests/evaluate.py`:

| Baseline | Correct Probes | Accuracy | Perfect Clips | Reward |
| :--- | :---: | :---: | :---: | :---: |
| Blind majority (`LAD`) | 12 / 50 | 24.0% | 0 / 10 | `0` |
| Rule-based DSA + Bolus Arrival + C-Arm Geometry | 8 / 50 | 16.0% | 0 / 10 | `0` |
| Rule-based 2D Frangi + Forward-Momentum Hierarchy | 9 / 50 | 18.0% | 0 / 10 | `0` |
| Rule-based 3D DICOM C-Arm Projection (Blind Side) | 9 / 50 | 18.0% | 0 / 10 | `0` |
| Rule-based 3D DICOM C-Arm Projection (Oracle Side) | 19 / 50 | 38.0% | 0 / 10 | `0` |
| Rule-based Oracle-Side Geometry + Caliber | 19 / 50 | 38.0% | 0 / 10 | `0` |
| LOPO LogReg `(xy, z-xy, C-arm)` | 26 / 50 | 52.0% | 1 / 10 | `0` |
| LOPO Random Forest `(xy, z-xy, C-arm)` | 26 / 50 | 52.0% | 1 / 10 | `0` |
| LOPO ExtraTrees `(xy, z-xy, C-arm)` | 27 / 50 | 54.0% | 0 / 10 | `0` |
| LOPO GBDT `(xy, z-xy, C-arm)` | 26 / 50 | 52.0% | 2 / 10 | `0` |
| LOPO MLP `(xy, z-xy, C-arm)` | 25 / 50 | 50.0% | 1 / 10 | `0` |
| LOPO LogReg `(All 28D Cine DSA+Frangi+Bolus+Momentum+C-arm)` | 18 / 50 | 36.0% | 1 / 10 | `0` |
| LOPO RF `(All 28D Cine CV features)` | 20 / 50 | 40.0% | 1 / 10 | `0` |
| LOPO ExtraTrees `(All 28D Cine CV features)` | 19 / 50 | 38.0% | 0 / 10 | `0` |
| LOPO GBDT `(All 28D Cine CV features)` | 14 / 50 | 28.0% | 0 / 10 | `0` |
| LOPO MLP `(All 28D Cine CV features)` | 18 / 50 | 36.0% | 0 / 10 | `0` |
| Oracle-Side LOPO RF `(All 28D Cine CV features)` | 20 / 50 | 40.0% | 0 / 10 | `0` |
| Oracle-Side LOPO GBDT `(All 28D Cine CV features)` | 17 / 50 | 34.0% | 0 / 10 | `0` |

## 5. Privacy & Face Policy

All ten clips are de-identified X-ray fluoroscopy projections of the heart and epicardial coronary vasculature (`face_policy = "strict_zero_face"`). Zero faces, zero patient overlays, and zero identifying metadata exist anywhere in the assets.
