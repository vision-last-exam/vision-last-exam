# Authoring Notes: `phys-solar-magnetocorona-001`

## 1. Scientific & Benchmark Motivation

Solar magnetic active regions connect two physically distinct atmospheric regimes observed simultaneously by NASA's Solar Dynamics Observatory (SDO):

- **SDO/HMI Photospheric Line-of-Sight Magnetograms (`hmi_01.png`..`hmi_16.png`, `224 x 224` RGB, ~`256 arcsec` nominal diameter, ~`1.25 arcsec/px`):** Maps signed radial photospheric magnetic flux `B_z` at height `z = 0 km` using a diverging polarity palette (**red** = strong `+B_z` positive polarity, **blue** = strong `-B_z` negative polarity, **neutral gray** = weak-field quiet sun `B_z ~ 0`).
- **SDO/AIA `94 A` (`Fe XVIII`, ~`6.3 MK`) Hot Coronal EUV Sub-ROIs (`aia_01.png`..`aia_16.png`, `124 x 124` RGB, ~`128 arcsec` nominal diameter, ~`1.13 arcsec/px`, log-intensity inferno palette):** Suppresses cool `0.6 MK` transition-region photospheric moss and selectively illuminates **hot, elevated coronal plasma loop arcades and sheared sigmoids** arching `15,000–80,000 km` high above the photosphere.

Because hot `6.3 MK` coronal loops bridge **across weak-field neutral gray Polarity Inversion Lines (PILs)** linking opposite-polarity (`red <-> blue`) magnetic footpoints—while intense sunspot umbrae often appear as dark coronal voids and positive vs. negative footpoints emit identical unsigned EUV intensity—naive cross-correlation, potential-field (PFSS) extrapolation, and even oracle-supervised pixel regressors fail. Solving the task requires genuine 3D solar magnetic-topology reasoning: establishing a **strict 1-to-1 bijection** across 16 shuffled `AIA 94 A` sub-ROIs and 16 shuffled `HMI B_z` magnetogram discs while recovering each sub-ROI's **off-center 2D location `[cx, cy]`**, **heliographic chirality (`flip`)**, and **continuous clockwise alignment angle (`angle_deg`)** under unknown independent `+/- 8%` per-image scale jitter.

## 2. Provenance, Licensing & Spatial Non-Overlap

- **Source dataset:** NASA Solar Dynamics Observatory (SDO) Joint Science Operations Center (JSOC), Stanford University / LMSAL (`http://jsoc.stanford.edu/`):
  - `hmi.M_720s` (720-second photospheric line-of-sight magnetograms, segment `magnetogram`)
  - `aia.lev1_euv_12s[? WAVELNTH=94 ?]` (`94 A` Fe XVIII extreme-ultraviolet coronal imagery, segment `image`)
- **License:** **Public Domain** (US Government Work / NASA SDO Open Data; unrestricted scientific and educational redistribution; `strict_zero_face`, `audio_removed = true`).
- **Hardware Ground Truth:** Exact co-temporal spacecraft WCS helioprojective co-registration (`CRPIX1/2`, `CDELT1/2`, `CROTA2`) onto a shared `0.60 arcsec/px` pixel grid—zero human hand-tracing.
- **10-Epoch Solar Cycle 25 Non-Overlapping Pool (`authoring/pool20_manifest.json`):**
  - Sampled across **10 independent Solar Cycle 25 epochs** spaced `>= 43 days` apart (`2023-05-15` through `2025-02-15`, `> 1.5` Carrington solar rotations between consecutive epochs so active regions never recur across dates).
  - All 20 candidate active regions are strictly interior-disk (`r <= 0.68 R_sun`, zero solar-limb curvature), strongly multipolar (`pos_frac >= 2.5%` and `neg_frac >= 2.5%`), rotationally asymmetric (`asym = 0.56–0.99`), and strictly non-overlapping on the same solar disc: minimum same-date center spacing is **`336.0 arcsec`**, versus nominal HMI diameter `256.0 arcsec` and worst-case (`sc_h = 0.92`) diameter `278.3 arcsec` (`>= 57.7 arcsec` zero-overlap clearance).
  - The default task builds **`N = 16`** highest-SNR, cleanest multipolar hot coronal arcades spanning all 10 epochs (`total assets = 1296.0 KiB`). Full 20-AR metadata is preserved in `authoring/pool20_manifest.json`, and `authoring/build.py --num-samples 20` cleanly switches to `N = 20`.

## 3. Exact Transform Convention & Anti-Shortcut Design

- **Algebraic Convention (Flip First, Then Rotate Clockwise):**
  1. Optional horizontal mirror of `aia_i` around `(61.5, 61.5)` if `flip == true`.
  2. Clockwise rotation by `angle_deg` in `[0, 360)`.
  3. Scale by nuisance factor `scale_px` (unknown independent `+/- 8%` per-image scale jitter, not scored) and translate to `[cx, cy]` inside `hmi_k`.
- **Why `AIA 94 A` (`6.3 MK`, `0.50` diameter ratio) Was Selected Over `AIA 171 A` (`0.6 MK`):**
  - During red-team development, cooler `AIA 171 A` (`0.6 MK`) retained strong transition-region moss plastered directly onto photospheric `|B_z|` plage (`LOO 17-feature Virtual-Corona r = 0.584`), enabling fine full-circle bandpass NCC (`8/16`) and an oracle-supervised virtual-corona regressor (`10/16`, `oracle = 13/16`).
  - Switching to **`AIA 94 A` (`Fe XVIII, ~6.3 MK`)** at an exact `0.50` diameter ratio (`128 arcsec` sub-ROI inside `256 arcsec` HMI disc) physically decouples elevated hot coronal arches from photospheric moss while keeping razor-sharp high-SNR loop structure (avoiding `335 A` sensitivity degradation haze), driving all 158 unsupervised classical/PFSS attacks down to peak `2/16 (12.5%)` and even a god-mode 2-fold oracle-supervised 17-feature virtual-corona+PFSS regressor down to `2/16 (12.5%)`.
- **Spectral & Resampling Hardening:** Applied matched isotropic anti-aliasing blur (`sig_hmi = 1.75`, `sig_aia = 1.85`) prior to `2.08x` cubic resampling plus subtle additive scalar dither (`3.5` levels) to eliminate resampling cyclostationary peaks and 2D FFT orientation fingerprints.

## 4. Offline Verification Summary

### 4.1 Classical CV, PFSS Extrapolation, Full-Circle Bandpass & Oracle Virtual-Corona Red-Team (`authoring/check.py`)

Evaluated directly on the **actual built PNG assets** (`environment/assets/{hmi,aia}/*.png`, `N = 16`, **164** distinct configurations). Preceded by a mandatory same-modality `HMI_subROI <-> HMI_full` self-check using the exact transform convention from `instruction.md`:

| Attack Family | Configs | `FULL` (`ID+pos+flip+15 deg`) | `ID+pos` (`<=18 px`) | `ID-only` | `oracleID_full` |
|---|---:|---:|---:|---:|---:|
| **0. Mandatory Same-Modality Self-Check (`HMI<->HMI`)** | 1 | **16/16 (100.0%)** | **16/16** | **16/16** | **16/16** |
| F1. 5-DoF `TM_CCOEFF_NORMED` (17 HMI/PFSS x 4 AIA x 36 ang x 2 flip x 4 scale) | 68 | 1/16 (6.2%) | 1/16 | 3/16 | 2/16 |
| F2. Negated-Polarity 5-DoF `-TM_CCOEFF_NORMED` (`-umbra`, `-|B|`, `-PFSS`) | 10 | 0/16 (0.0%) | 0/16 | 4/16 | 1/16 |
| F3. Full-Circle Masked Bandpass + Power-Compression (`3 deg x 7 scale`, raw & row/col Z) | 12 | 2/16 (12.5%) | 3/16 | 5/16 | 3/16 |
| F4. Keypoint Matchers + Flip + RANSAC (`SIFT`, `SIFT_LoT`, `ORB`) | 24 | 0/16 (0.0%) | 0/16 | 6/16 | 0/16 |
| F5. FFT Whitened Spectral / Gradient-Magnitude 5-DoF | 16 | 1/16 (6.2%) | 1/16 | 3/16 | 2/16 |
| F6A. Top-12 Pose Local Patch `NMI` Re-Ranking | 8 | 1/16 (6.2%) | 1/16 | 2/16 | 1/16 |
| F6B. 5-DoF Gradient-Orientation Cosine Re-Ranking | 4 | 0/16 (0.0%) | 0/16 | 3/16 | 0/16 |
| F6C. 5-DoF Morphological Binary Mask `Dice` Re-Ranking | 4 | 1/16 (6.2%) | 1/16 | 5/16 | 1/16 |
| F7. Global Quantile / Radial 2D FFT PSD Descriptor Hungarian | 12 | 0/16 (0.0%) | 0/16 | 4/16 | 0/16 |
| **Overall Unsupervised Peak (All 158 Configs)** | **158** | **2/16 (12.5%)** | **3/16 (18.8%)** | **6/16 (37.5%)** | **3/16 (18.8%)** |
| **F8. God-Mode 2-Fold Oracle-Supervised 17-Feature Virtual-Corona+PFSS Regressor** | **6** | **2/16 (12.5%)** | **2/16 (12.5%)** | **4/16 (25.0%)** | **2/16 (12.5%)** |

### 4.2 Forensic Spectral Audit (Actual Built PNGs & 5-Seed 80-Image Audit)

| Set | Crop | `HF_cyclo max_z` (mean / max) | White-Noise Ref (mean / max) | `cyclo_ang_err90` (chance `22.5 deg`) | `psd_ang_err90` (chance `22.5 deg`) |
|---|---|---:|---:|---:|---:|
| Built `HMI16` PNGs | `136x136` | `5.08 / 7.53` | `4.65 / 5.94` | `24.35 deg` | `30.46 deg` |
| Built `AIA16` PNGs | `74x74` | `4.31 / 5.32` | `4.00 / 4.89` | `21.30 deg` | `20.49 deg` |
| 5-Seed `HMI80` (`sig_hmi=1.75`) | `136x136` | `5.11 / 8.75` | `4.65 / 5.94` | `21.47 deg` | `21.68 deg` |
| 5-Seed `AIA80` (`sig_aia=1.85`) | `74x74` | `4.31 / 6.51` | `4.00 / 4.89` | `21.62 deg` | `20.81 deg` |

### 4.3 Local Harbor, Validator & Verifier Robustness Checks

- `scripts/validate_tasks.py tasks/phys-solar-magnetocorona-001`: **PASSED (0 errors, 0 warnings)**
- `scripts/audit_prompt_examples.py --task phys-solar-magnetocorona-001`: **0 matching examples, 0 periodic series**
- `authoring/test_verifier_regressions.py`: **15/15 PASSED**
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-extreme-values`: **11/11 PASSED**
- `harbor run -p tasks/phys-solar-magnetocorona-001 --agent oracle`: **Reward = `1.0`** (`0` exceptions)
- `harbor run -p tasks/phys-solar-magnetocorona-001 --agent nop`: **Reward = `0.0`** (`0` exceptions)

### 4.4 Airgapped Frontier Model Blind Evaluation (`authoring/blind_eval.md`)

Evaluated inside an airgapped Docker container (`--network=none`, `web_search = 0`, workspace assets only) with Python/OpenCV/SciPy + `view_image`:

- **`gpt-6.3-astra` (`xhigh`):** **`reward = 0`** (`valid = true`, `id_correct = 4/16`, `id+pos = 2/16`, `id+flip = 2/16`, **`joint_correct = 2/16` (12.5%)**, matched `max_pos = 2.583 px` / `max_ang = 2.352 deg`, `22 turns`, `515.6 s`, `607,849` tokens, `16 run_python / 11 view_image`, `stop = stop`). Explicitly audited 2D spectral/resampling signatures (finding zero exploitable signal) and combined PFSS magnetic-field extrapolation, coronal loop orientation tensors, and multiscale bandpass matching.
- **`gemini-4-neon` (`high`):** **`reward = 0`** (`valid = true`, `id_correct = 0/16`, **`joint_correct = 0/16` (0.0%)**, `24 turns`, `820.4 s`, `1,123,733` tokens, `20 run_python / 10 view_image`, `stop = max_turns`). Synthesized potential horizontal magnetic-field and field-line proxy maps with multi-pass visual verification.
- **Frontier pass rate:** **`0 / 2` (`0%`)**, with 2 tiles (`aia_06` and `aia_07`) independently registered to `0.64–2.58 px` and `0.63–2.35 deg` precision. See `authoring/blind_eval.md` for full breakdown.
