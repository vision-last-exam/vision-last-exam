# Airgapped Blind Evaluation Report — `bio-clem-organelles-001`

## Evaluation Protocol

- **Bundle:** Airgapped Docker workspace (`--network=none`) containing only `/workspace/em/em_01.png`..`em_16.png`, `/workspace/palm/palm_01.png`..`palm_16.png`, `/workspace/manifest.json`, and `instruction.md` (zero `tests/`, zero `solution/`, zero `authoring/`, zero provenance metadata).
- **Network / Search:** Strictly disabled (`--network=none`, `web_search = 0`).
- **Tools:** Local Python execution (`run_python` inside container with `opencv`, `numpy`, `scipy`, `pillow`) and image inspection (`view_image`).
- **Scoring:** Pure-stdlib `tests/evaluate.py` under `python3 -I` (binary `1` iff all 16 Cryo-PALM sub-ROIs form a strict 1-to-1 bijection onto `em_01`..`em_16` with exact `flip` boolean, Euclidean center error `<= 18.0 px` (`<= 0.36 um`, inclusive), and circular alignment angle error `<= 15.0 deg` (inclusive)).

## Flagship Multimodal Agent Results (Final Spectral-Equalized `N = 16`, 5-DoF Dual-Color Cryo-PALM ↔ FIB-SEM)

| Model | Effort | Reward | Valid Bijection | `em_id` | `id + pos` (`<=18 px`) | `id + flip` | Full 4-Field Joint Match | `max_pos / max_ang` (matched) | Turns | Wall Time | Total Tokens | `run_python` / `view_image` | Stop Reason |
|---|---|---:|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---|
| `gpt-6.3-astra` | `xhigh` | **0** | `true` | 9 / 16 | 6 / 16 | 8 / 16 | **5 / 16** (31.2%) | `8.27 px` / `6.45 deg` | 25 | 717.7 s | 745,153 | 15 / 18 | `stop` |
| `gemini-4-neon` | `high` | **0** | `true` | 3 / 16 | 3 / 16 | 2 / 16 | **2 / 16** (12.5%) | `5.16 px` / `1.54 deg` | 24 | 1191.6 s | 1,261,455 | 20 / 11 | `max_turns` |

- **Frontier Pass Rate:** **0 / 2 (`0%`)**, with **both** models producing 100% schema-valid 1-to-1 bijections and genuinely low per-item 5-DoF joint accuracy (`31.2%` and `12.5%`).
- **Solvability & Zero-Shortcut Confirmation:**
  - **`gpt-6.3-astra (xhigh)` (`reward = 0`, `5/16` joint):** During turns 4–16, the agent explicitly probed for spectral/resampling shortcuts via radial-normalized 2D log-FFT power-spectrum visualizations (`efft.png`, `pfft.png`, `esm.png`, `psm.png`) and multi-feature EM/fluorescence correlation; finding zero exploitable forensic leakage, it switched in turns 18–24 to coordinate-grid overlays (`grid0.png`, `grid1.png`) and visual mitochondrial contour tracing. It locked **5 / 16** tiles to tight physical precision (`palm_05`: `4.48 px / 0.02 deg`; `palm_06`: `5.00 px / 3.75 deg`; `palm_13`: `8.27 px / 1.82 deg`; `palm_14`: `2.64 px / 6.45 deg`; `palm_16`: `4.97 px / 0.76 deg`), while missing 11 tiles (7 wrong EM IDs, 3 large pose/angle errors up to `84.3 deg`, and 1 chirality flip error on `palm_07`).
  - **`gemini-4-neon (high)` (`reward = 0`, `2/16` joint):** Executed 20 Python registration/analysis scripts and 11 visual inspections across 24 turns before hitting `max_turns` with a valid bijection on disk. It solved **2 / 16** tiles to sub-`6 px` / sub-`2 deg` precision (`palm_12`: `1.49 px / 0.34 deg` — a tile Astra missed — and `palm_16`: `5.16 px / 1.54 deg`), localized `palm_04` to `6.03 px` with inverted chirality (`flip_ok = false`), and mismatched 13 EM discs.
  - Across both models, **6 distinct Cryo-PALM sub-ROIs** (`palm_05`, `palm_06`, `palm_12`, `palm_13`, `palm_14`, `palm_16`) were independently registered within `1.49–8.27 px` (`0.03–0.17 um`) and `0.02–6.45 deg`, proving unambiguous Flip-First-Then-CW-Rotate convention and genuine cross-modal visual solvability far inside the `18.0 px` / `15.0 deg` tolerances.

## Classical CV, Whitened Spectral, Gradient & Morphology Red-Team (`authoring/check.py`)

Evaluated directly on the exact built PNG assets (`environment/assets/{em,palm}/*.png`, `N = 16`, **136** distinct cross-modal configurations), preceded by a mandatory same-modality `EM_subROI <-> EM_full` self-check using the exact transform convention from `instruction.md`:

| Attack Family | Configs | `FULL` (`ID+pos+flip+15 deg`) | `ID+pos` (`<=18 px`) | `ID-only` | `oracleID_full` | Reward |
|---|---:|---:|---:|---:|---:|---:|
| **0. Mandatory Same-Modality Self-Check (`EM<->EM`)** | 1 | **16 / 16 (100.0%)** | **16 / 16** | **16 / 16** | **16 / 16** | — |
| NOP (empty workspace) | 1 | 0 / 16 | 0 / 16 | 0 / 16 | 0 / 16 | 0 |
| F1. 5-DoF `TM_CCOEFF_NORMED` (12 EM x 4 PALM x 36 ang x 2 flip x 4 scale) | 48 | 1 / 16 (6.2%) | 1 / 16 | 3 / 16 | 2 / 16 | 0 |
| F2. Negated-Polarity 5-DoF `-TM_CCOEFF_NORMED` | 8 | 1 / 16 (6.2%) | 1 / 16 | 2 / 16 | 2 / 16 | 0 |
| F3. Dual-Channel Joint 5-DoF (`EM_mito x mito + 0.7*EM_er x er`) | 12 | 0 / 16 (0.0%) | 1 / 16 | 3 / 16 | 1 / 16 | 0 |
| F4. Keypoint Matchers + Flip + RANSAC (`SIFT`, `SIFT_LoT`, `ORB`) | 24 | 0 / 16 (0.0%) | 1 / 16 | 3 / 16 | 1 / 16 | 0 |
| F5. FFT Whitened Spectral / Gradient-Magnitude 5-DoF | 16 | 0 / 16 (0.0%) | 1 / 16 | 2 / 16 | 1 / 16 | 0 |
| F6A. Top-12 Pose Local Patch `NMI` Re-Ranking | 8 | 0 / 16 (0.0%) | 1 / 16 | 4 / 16 | 0 / 16 | 0 |
| F6B. 5-DoF Gradient-Orientation Cosine Re-Ranking | 4 | 0 / 16 (0.0%) | 0 / 16 | 1 / 16 | 2 / 16 | 0 |
| F6C. 5-DoF Morphological Binary Mask `Dice` Re-Ranking | 4 | 0 / 16 (0.0%) | 0 / 16 | 2 / 16 | 1 / 16 | 0 |
| F7. Global Quantile / Radial 2D FFT PSD Descriptor Hungarian | 12 | 0 / 16 (0.0%) | 0 / 16 | 4 / 16 | 0 / 16 | 0 |
| **Overall Cross-Modal Peak (All 136 Configs)** | **136** | **1 / 16 (6.2%)** | **1 / 16 (6.2%)** | **4 / 16 (25.0%)** | **2 / 16 (12.5%)** | **0** |
| **Oracle (`solution/solve.sh`)** | 1 | **16 / 16 (100.0%)** | **16 / 16** | **16 / 16** | **16 / 16** | **1** |

## Forensic Spectral & Resampling Audit

| Set | Crop | `HF_cyclo max_z` (mean / max) | White-Noise Ref (mean / max) | `cyclo_ang_err90` (chance `22.5 deg`) | `psd_ang_err90` (chance `22.5 deg`) |
|---|---|---:|---:|---:|---:|
| Built `EM16` PNGs | `136x136` | `5.19 / 5.88` | `4.65 / 5.94` | `24.05 deg` | `25.08 deg` |
| Built `PA16` PNGs | `74x74` | `4.90 / 6.20` | `4.00 / 4.89` | `26.52 deg` | `26.06 deg` |
| 5-Seed `EM100` (`sig_em=(1.25,1.72)`) | `136x136` | — | — | `22.52 deg` | `20.77 deg` |
| 5-Seed `PA100` (`sig_palm=(1.90,2.02)`) | `74x74` | — | — | `20.52 deg` | `21.75 deg` |

## Verification & Robustness Suite

- `scripts/validate_tasks.py tasks/bio-clem-organelles-001`: **PASSED** (`0` errors, `0` warnings)
- `scripts/audit_prompt_examples.py --task bio-clem-organelles-001`: **PASSED** (`0` matches, `0` periodic series)
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-extreme-values`: **PASSED** (`11/11`, host & Docker `--network=none`)
- `authoring/test_verifier_regressions.py`: **PASSED** (`15/15`)
- `harbor run -p tasks/bio-clem-organelles-001 --agent oracle`: **Reward = `1.0`**
- `harbor run -p tasks/bio-clem-organelles-001 --agent nop`: **Reward = `0.0`**
