# Authoring Notes: `bio-clem-organelles-001`

## 1. Scientific & Benchmark Motivation

**Correlative Light and Electron Microscopy (CLEM)** bridges two fundamentally incompatible imaging physics regimes on the exact same vitreously frozen mammalian cell:

- **3D FIB-SEM electron microscopy** (`em_01.png`..`em_16.png`, `224 x 224` grayscale, ~`4.10 um` nominal diameter, ~`20 nm/px`): heavy-metal osmium/uranyl staining reveals *all* cellular ultrastructure indiscriminately—mitochondria (ranging from lighter oval or elongated profiles with visible internal cristae to compact, heavily stained near-black electron-dense bodies), endoplasmic reticulum (ER) sheets/tubules, dark electron-dense endolysosomal/autolysosomal bodies and lipid droplets, glycogen granules, vesicles, and pale vacuoles.
- **Dual-color single-molecule Cryo-PALM fluorescence nanoscopy** (`palm_01.png`..`palm_16.png`, `124 x 124` RGB, ~`2.30 um` nominal diameter, ~`20 nm/px`): genetically encoded fluorophores selectively illuminate outer mitochondrial membrane protein **TOMM20** (**magenta**, R+B channels) and **ER** (**green**, G channel). Because heavily stained mitochondrial profiles and endolysosomal/autolysosomal compartments containing TOMM20-bearing membranes also appear electron-dense in FIB-SEM, large near-black bodies frequently carry strong magenta fluorescence, whereas other dark bodies (such as unlabeled lipid droplets or lysosomes lacking TOMM20), pale vacuoles, and glycogen clusters emit little or no fluorescence despite appearing prominent in FIB-SEM.

To solve the task, a system must jointly establish a **strict 1-to-1 bijection** across 16 shuffled Cryo-PALM sub-ROIs and 16 shuffled pure-cytoplasm FIB-SEM discs while recovering each sub-ROI's **off-center 2D location `[cx, cy]`**, **cryo-grid chirality (`flip`)**, and **continuous clockwise alignment angle (`angle_deg`)** under unknown independent `+/- 8%` per-image scale jitter.

## 2. Provenance, Licensing & Spatial Non-Overlap

- **Source dataset:** HHMI Janelia OpenOrganelle **`jrc_cos7-11`** (Hoffman et al., *Science* 2020, DOI `10.25378/janelia.13123385`), public S3 Zarr `s3://janelia-cosem-datasets/jrc_cos7-11/jrc_cos7-11.zarr/recon-1`.
- **Channels:** `em/fibsem-uint8/s1` (16 nm isotropic FIB-SEM), `lm/mito_palm` & `lm/er_palm` (26 x 52 x 26 nm uint16 Cryo-PALM).
- **License:** **`CC-BY-4.0`** (verified redistributable, `strict_zero_face`, `audio_removed = true`).
- **Hardware Ground Truth:** Exact co-registered 3D multi-modal volume alignment from the OpenOrganelle physical CLEM registration—zero human hand-tracing.
- **Pure-Cytoplasm 20-Site Pool & 16-Site Selection:**
  - Starting from 3D interior distance transforms excluding all extracellular resin, coverslip borders, cell membranes, and nuclear envelopes, we extracted and visually verified **20 strictly non-overlapping pure-cytoplasm sites** (`authoring/pool20_manifest.json`) with minimum 2D `(Z, X)` center-to-center spacing **`5.120 um`** (`5120 nm`).
  - Nominal EM field diameter is `4.10 um` (`r = 2.05 um`); even at worst-case `sc_e = 0.92`, the sampled diameter is `4.46 um < 5.120 um`, guaranteeing **`>= 660 nm` zero-overlap clearance** and zero boundary artifacts across all sites.
  - The default task builds **`N = 16`** highest-morphology-clarity sites (`total assets = 631.5 KiB`). The full 20-site pool metadata is preserved in `authoring/pool20_manifest.json`, and `authoring/build.py --num-samples 20` switches cleanly to `N = 20` without pipeline changes.

## 3. Exact Transform Convention & Anti-Shortcut Hardening

- **Algebraic Convention (Flip First, Then Rotate Clockwise):**
  1. Optional horizontal mirror of `palm_i` around center `(61.5, 61.5)` if `flip == true`.
  2. Clockwise rotation by `angle_deg` in `[0, 360)`.
  3. Scale by nuisance factor `scale_px` (unknown `+/- 8%` per-image scale jitter, not scored) and translate to `[cx, cy]` inside `em_k`.
- **Why Co-Centered 2D Was Rejected During Design:** Early co-centered 2D `EM <-> Cryo-SIM` trials were cracked at `13/16` by multi-scale inverted-CLAHE `NCC`. Moving to realistic **5-DoF off-center sub-ROI Dual-Color Cryo-PALM** with cryo-grid chirality flip and `+/- 8%` scale jitter eliminated classical cross-correlation shortcuts while preserving crisp single-molecule membrane contours for human visual verification.
- **Spectral, Resampling & RNG Hardening:**
  - Measured raw 2D PSD anisotropy along FIB-SEM milling (`Z`) vs scan (`X`) axes and applied matched Gaussian PSF equalization (`sig_em = (1.25, 1.72)`, `sig_palm = (1.90, 2.02)`) with subtle additive dither (`4.5` gray levels) to eliminate resampling cyclostationary peaks and axis-orientation fingerprints.
  - All additive pixel dither noise in `authoring/build.py` is drawn from a strictly separate, unseeded OS-entropy generator (`dither_rng = np.random.default_rng()`), decoupled from pair shuffling, chirality, and angle generation (which also defaults to unseeded OS entropy with no hardcoded seed), ensuring PNG noise residuals carry zero PRNG state linked to pairings, mirrors, or angles.

## 4. Offline Verification Summary

### 4.1 Classical CV, Whitened Spectral, Gradient & Morphology Red-Team (`authoring/check.py`)

Evaluated directly on the **actual built PNG assets** (`environment/assets/{em,palm}/*.png`, `N = 16`, 136 distinct configurations). Before running cross-modal attacks, the exact same 5-DoF `TM_CCOEFF_NORMED` solver is self-checked on same-modality `EM_subROI <-> EM_full` to guarantee zero convention/sign/scale bugs:

| Attack Family | Configs | `FULL` (`ID+pos+flip+15 deg`) | `ID+pos` (`<=18 px`) | `ID-only` | `oracleID_full` |
|---|---:|---:|---:|---:|---:|
| **0. Mandatory Same-Modality Self-Check (`EM<->EM`)** | 1 | **16/16 (100.0%)** | **16/16** | **16/16** | **16/16** |
| F1. 5-DoF `TM_CCOEFF_NORMED` (12 EM x 4 PALM x 36 ang x 2 flip x 4 scale) | 48 | 1/16 (6.2%) | 1/16 | 4/16 | 2/16 |
| F2. Negated-Polarity 5-DoF `-TM_CCOEFF_NORMED` | 8 | 0/16 (0.0%) | 0/16 | 3/16 | 1/16 |
| F3. Dual-Channel Joint 5-DoF (`EM_mito x mito + 0.7*EM_er x er`) | 12 | 0/16 (0.0%) | 0/16 | 3/16 | 0/16 |
| F4. Keypoint Matchers + Flip + RANSAC (`SIFT`, `SIFT_LoT`, `ORB`) | 24 | 0/16 (0.0%) | 1/16 | 3/16 | 0/16 |
| F5. FFT Whitened Spectral / Gradient-Magnitude 5-DoF | 16 | 0/16 (0.0%) | 1/16 | 3/16 | 1/16 |
| F6A. Top-12 Pose Local Patch `NMI` Re-Ranking | 8 | 1/16 (6.2%) | 1/16 | 2/16 | 1/16 |
| F6B. 5-DoF Gradient-Orientation Cosine Re-Ranking | 4 | 0/16 (0.0%) | 0/16 | 2/16 | 0/16 |
| F6C. 5-DoF Morphological Binary Mask `Dice` Re-Ranking | 4 | 0/16 (0.0%) | 0/16 | 1/16 | 0/16 |
| F7. Global Quantile / Radial 2D FFT PSD Descriptor Hungarian | 12 | 0/16 (0.0%) | 0/16 | 3/16 | 0/16 |
| **Overall Cross-Modal Peak (All 136 Configs)** | **136** | **1/16 (6.2%)** | **1/16 (6.2%)** | **4/16 (25.0%)** | **2/16 (12.5%)** |

*(On the full `N = 20` pool stress test with the same 136 configs: `EM<->EM` self-check = `20/20 (100.0%)`, cross-modal peak `FULL = 0/20 (0.0%)`, `ID+pos = 1/20 (5.0%)`, `oracleID_full = 2/20 (10.0%)`.)*

### 4.2 Forensic Spectral Audit (Actual Built PNGs & 5-Seed 100-Image Audit)

| Set | Crop | `HF_cyclo max_z` (mean / max) | White-Noise Ref (mean / max) | `cyclo_ang_err90` (chance `22.5`) | `psd_ang_err90` (chance `22.5`) |
|---|---|---:|---:|---:|---:|
| Built `EM16` PNGs | `136x136` | `5.32 / 6.69` | `4.65 / 5.94` | `21.92 deg` | `27.01 deg` |
| Built `PA16` PNGs | `74x74` | `4.95 / 7.19` | `4.00 / 4.89` | `16.55 deg` | `18.73 deg` |
| 5-Seed `EM100` (`sig_em=(1.25,1.72)`) | `136x136` | — | — | `22.52 deg` | `20.77 deg` |
| 5-Seed `PA100` (`sig_palm=(1.90,2.02)`) | `74x74` | — | — | `20.52 deg` | `21.75 deg` |

### 4.3 Local Harbor, Validator & Verifier Robustness Checks

- `scripts/validate_tasks.py tasks/bio-clem-organelles-001`: **PASSED (0 errors, 0 warnings)**
- `scripts/audit_prompt_examples.py --task bio-clem-organelles-001`: **0 matching examples, 0 periodic series**
- `authoring/test_verifier_regressions.py`: **15/15 PASSED**
- `scripts/check_verifier_robustness.py --strict-nan --strict-duplicate-keys --strict-extreme-values`: **PASSED (11/11)** (both host & isolated Docker `--network=none`)
- `harbor run -p tasks/bio-clem-organelles-001 --agent oracle`: **Reward = `1.0`** (0 exceptions)
- `harbor run -p tasks/bio-clem-organelles-001 --agent nop`: **Reward = `0.0`** (0 exceptions)

### 4.4 Airgapped Frontier Model Blind Evaluation (`authoring/blind_eval.md`)

Evaluated in a strictly airgapped Docker container (`--network=none`, `web_search = 0`, blind workspace only) with Python/OpenCV/SciPy + `view_image` on the final rebuilt assets and corrected `instruction.md`:

- **`gpt-6.3-astra` (`xhigh`):** **`reward = 0`** (`valid = true`, `id_correct = 7/16`, `id+pos = 7/16`, `id+flip = 7/16`, **`joint_correct = 7/16` (43.8%)**, matched `max_pos = 7.90 px` / `max_ang = 7.81 deg`, `21 turns`, `424.0 s`, `475,493` tokens, `13 run_python / 15 view_image`, `stop = stop`).
- **`gemini-4-neon` (`high`):** **`reward = 0`** (`valid = true`, `id_correct = 6/16`, `id+pos = 6/16`, `id+flip = 5/16`, **`joint_correct = 5/16` (31.2%)**, matched `max_pos = 4.01 px` / `max_ang = 2.32 deg`, `24 turns`, `1002.5 s`, `1,287,891` tokens, `18 run_python / 8 view_image`, `stop = max_turns`).
- **Frontier pass rate:** **`0 / 2` (`0%`)**, with **9 distinct Cryo-PALM tiles** independently locked to `1.65–7.90 px` (`0.03–0.16 um`) and `0.19–7.81 deg` across the two runs. See `authoring/blind_eval.md` for full breakdown.
