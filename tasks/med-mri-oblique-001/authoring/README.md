# Authoring Notes — `med-mri-oblique-001`

## Positioning & Motivation

- **Domain:** `D02 Clinical Medicine`
- **Capability:** `III. Super-Decoding` (**fills a completely empty `D02 × III` cell** on `main` — 0/122 merged tasks!)
- **Modality:** `multi_image` (`16` labeled 3D-oblique T1w MPRAGE references + `16` shuffled rotated axial FLAIR scans = `32 × 144×144` crisp grayscale PNGs, `329 KiB` assets)
- **Originality:** First 3D multi-planar cross-modal neuroradiological super-decoding task in Vision's Last Exam. Requires simultaneously inverting nonlinear T1w ↔ FLAIR tissue contrast (white matter bright vs gray matter bright; CSF dark in both), bridging real `14°–17°` pitch / `10.5°–13.5°` roll (`±2.5 mm` offset) 3D oblique out-of-plane anatomical shifts across 16 homogeneous healthy young adults, resolving `[0, 360)` Anterior orientation (breaking `180°` AP symmetry), and decoding which quadrant of each oblique T1w section cuts superiorly toward the cranial vertex relative to the axial FLAIR plane.

## Provenance & Anti-Shortcut Hygiene

- **Dataset:** OpenNeuro `ds003592` v1.0.9 (`doi:10.18112/openneuro.ds003592.v1.0.9`, `CC0` public domain).
- **Objective selection (zero solver-based cherry-picking or reverse-filtering):** First 16 healthy young adults from `site=1` (`agegroup=Y`, `flair_slicediff=0`) having both `ses-1_T1w.nii.gz` (`1 mm` isotropic 3D MPRAGE, pre-defaced) and `ses-1_FLAIR.nii.gz` (`0.844 × 0.844 × 3.0 mm` clinical axial FLAIR).
- **Anti-shortcut & anti-resampling-leak controls:**
  1. **Zero age/scanner/pathology shortcut:** All 16 subjects are healthy young adults scanned on the same 3T scanner (`site=1`).
  2. **Zero skull/scalp/face/head-size shortcut:** Strictly inscribed circular intracranial ROI (`radius = 0.92 × LR half-width`, `strict_zero_face`), normalized to uniform diameter `144 × 144` with decoupled independent scale variation (`0.92×–1.08×` on T1w, `0.90×–1.10×` on FLAIR).
  3. **Zero cyclostationary / resampling-lattice leak:** Native/downsampled `144 × 144` grid with strong isotropic pre-filtering (`sigma_3d = 1.45` on T1w, `sigma_fl = 1.45` on FLAIR) plus subtle sensor dither (`sigma = 1.8` gray levels). Verified programmatically inside `authoring/build.py` via whitened cyclostationary spectral power (`t1w_max_z = 6.69`, `t1w_median_z = 5.36`, `flair_max_z = 6.70`, `flair_median_z = 5.32`, matching the i.i.d. uniform white-noise floor `median_z = 5.18`).
  4. **Zero T1w-intensity/CSF shortcut on `superior_quadrant`:** Balanced 4×4 assignment across `"top_left"`, `"top_right"`, `"bottom_left"`, `"bottom_right"`. Direct T1w-only quadrant intensity, CSF-fraction, and gradient heuristics all score near random chance (`2/16`–`7/16`).
  5. **Real 3D non-rigid out-of-plane breakdown of 2D CV:** Because the T1w slice cuts along a 3D oblique plane (`14°–17°` pitch, `10.5°–13.5°` roll, `±2.5 mm` through-plane offset) while the FLAIR slice is a physically separate axial acquisition under unknown 4-DoF similarity transform, all 8 classical CV & medical-registration baselines fail (`id <= 8/16`, `full <= 2/16`, `reward = 0`).
  6. **In-plane vertical coregistration sign fix (`coreg_t1_center`):** Fixed the double-negated vertical phase-shift update (`wc + dx_c * e0 + dy_c * e1`), reducing mean vertical coregistration residual across all 16 OpenNeuro `ds003592` pairs from `0.79 mm` to `0.22 mm` and improving axial gradient correlation on `14 / 16` pairs (mean `0.6513` → `0.6694`) with zero changes to `tests/ground_truth.json`.

## Classical CV & Medical-Registration Baselines

Measured by `authoring/check.py` on the exact final 32 PNG assets (`329 KiB`):

| Method | `patient_id` | `anterior_angle_deg` (`<= 10°`) | `superior_quadrant` | Full 3-Field Match | Reward |
|---|---:|---:|---:|---:|---:|
| NOP (no file) | 0/16 | 0/16 | 0/16 | 0/16 | 0 |
| Blind text-only (`scan_i -> patient_i, 0°, top_left`) | 0/16 | 0/16 | 4/16 | 0/16 | 0 |
| `SIFT + Ratio + Hungarian` | 2/16 | 0/16 | 4/16 | 0/16 | 0 |
| `ORB + Ratio + Hungarian` | 1/16 | 0/16 | 6/16 | 0/16 | 0 |
| `4-DoF 2D-FFT Raw-NCC + Hungarian` | 8/16 | 0/16 | 4/16 | 0/16 | 0 |
| `4-DoF 2D-FFT Inv-NCC + Hungarian` | 3/16 | 6/16 | 3/16 | 0/16 | 0 |
| `3-Scale 4-DoF 2D-FFT DarkCSF + Hungarian` | 3/16 | 5/16 | 7/16 | 2/16 | 0 |
| `5-Scale 4-DoF 2D-FFT MIND (Heinrich MedIA 2012) + Hung` | 2/16 | 11/16 | 3/16 | 0/16 | 0 |
| `5-Scale 4-DoF Soft-Vent + Local-HighPass + Hungarian` | 1/16 | 6/16 | 4/16 | 0/16 | 0 |
| `5-Scale 4-DoF 2D-FFT CFOG + Hungarian` | 6/16 | 14/16 | 2/16 | 1/16 | 0 |
| **Oracle (`solution/solve.sh`)** | **16/16** | **16/16** | **16/16** | **16/16** | **1** |

## Reproduction

```bash
python3 authoring/build.py
python3 authoring/check.py
python3 authoring/test_verifier_regressions.py
```
