# Airgapped Blind Evaluation Report — `phys-solar-magnetocorona-001`

## Evaluation Protocol

- **Bundle:** Airgapped Docker workspace (`--network=none`) containing only `/workspace/hmi/hmi_01.png`..`hmi_16.png`, `/workspace/aia/aia_01.png`..`aia_16.png`, `/workspace/manifest.json`, and `instruction.md` (zero `tests/`, zero `solution/`, zero `authoring/`, zero provenance metadata).
- **Network / Search:** Strictly disabled (`--network=none`, `web_search = 0`).
- **Tools:** Local Python execution (`run_python` inside container with `numpy`, `opencv-python-headless`, `scipy`, `pillow`) and visual inspection (`view_image`).
- **Scoring:** Pure-stdlib `tests/evaluate.py` under `python3 -I` (binary `1` iff all 16 AIA `94 A` hot coronal sub-ROIs form a strict 1-to-1 bijection onto `hmi_01`..`hmi_16` with exact `flip` boolean, Euclidean center error `<= 18.0 px` (`<= 22.5 arcsec`, inclusive), and circular alignment angle error `<= 15.0 deg` (inclusive)).

## Flagship Multimodal Agent Results (`N = 16`, 5-DoF SDO/AIA `94 A` ↔ SDO/HMI `B_z`)

| Model | Effort | Reward | Valid Bijection | `hmi_id` | `id + pos` (`<=18 px`) | `id + flip` | Full 4-Field Joint Match | `max_pos / max_ang` (matched) | Turns | Wall Time | Total Tokens | `run_python` / `view_image` | Stop Reason |
|---|---|---:|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---|
| `gpt-6.3-astra` | `xhigh` | **0** | `true` | 4 / 16 | 2 / 16 | 2 / 16 | **2 / 16** (12.5%) | `2.58 px` / `2.35 deg` | 22 | 515.6 s | 607,849 | 16 / 11 | `stop` |
| `gemini-4-neon` | `high` | **0** | `true` | 0 / 16 | 0 / 16 | 0 / 16 | **0 / 16** (0.0%) | — | 24 | 820.4 s | 1,123,733 | 20 / 10 | `max_turns` |

- **Frontier Pass Rate:** **0 / 2 (`0%`)**, with **both** frontier multimodal agents producing 100% schema-valid 1-to-1 bijections and deeply suppressed joint accuracy (`12.5%` and `0.0%`).
- **Solvability & Zero-Shortcut Confirmation:**
  - **`gpt-6.3-astra (xhigh)` (`reward = 0`, `2/16` joint):** Probed for 2D spectral and resampling artifacts (`aspec.png`, `hspec.png`, `aspec2.png`, `hspec2.png`, `adiff.png`, `hdiff.png`) and found zero exploitable leakage. It then implemented potential magnetic-field (PFSS) extrapolation, coronal-loop orientation tensors (`ao.png`, `ho.png`), and multiscale bandpass matching (`bp.png`) across rotations, mirror states, and scales. It locked **2 / 16** tiles to tight physical precision (`aia_06`: `2.583 px / 0.634 deg`, exact chirality; `aia_07`: `0.642 px / 2.352 deg`, exact chirality), matched 2 additional HMI IDs with large pose errors (`aia_02`: `33.858 px`, wrong chirality; `aia_14`: `24.672 px`, wrong chirality), and mismatched the remaining 12 active regions.
  - **`gemini-4-neon (high)` (`reward = 0`, `0/16` joint):** Executed 20 Python analysis/extrapolation scripts and 10 visual inspections, synthesizing horizontal potential-field (`montage_syn_bh.png`) and field-line proxy maps (`montage_syn_fl.png`) with iterative overlay checks (`v2_check_part1/2.png`, `v3u_part1/2.png`), reaching `max_turns` with a schema-valid 1-to-1 bijection (`valid = true`) and `0 / 16` matches.
  - The two tight registrations achieved by `gpt-6.3-astra` (`0.64 px / 2.35 deg` and `2.58 px / 0.63 deg`, both far inside the `18.0 px / 15.0 deg` tolerances) confirm unambiguous Flip-First-Then-CW-Rotate convention and physical solvability while demonstrating that combining PFSS extrapolation, orientation tensors, and multiscale classical search fails on `87.5–100%` of active regions.

## Classical CV, PFSS, Full-Circle Bandpass & Oracle Virtual-Corona Red-Team (`authoring/check.py`)

Evaluated directly on the exact built PNG assets (`environment/assets/{hmi,aia}/*.png`, `N = 16`, **164** distinct configurations), preceded by a mandatory same-modality `HMI_subROI <-> HMI_full` self-check using the exact transform convention from `instruction.md`:

| Attack Family | Configs | `FULL` (`ID+pos+flip+15 deg`) | `ID+pos` (`<=18 px`) | `ID-only` | `oracleID_full` | Reward |
|---|---:|---:|---:|---:|---:|---:|
| **0. Mandatory Same-Modality Self-Check (`HMI<->HMI`)** | 1 | **16 / 16 (100.0%)** | **16 / 16** | **16 / 16** | **16 / 16** | — |
| NOP (empty workspace) | 1 | 0 / 16 | 0 / 16 | 0 / 16 | 0 / 16 | 0 |
| F1. 5-DoF `TM_CCOEFF_NORMED` (17 HMI/PFSS x 4 AIA x 36 ang x 2 flip x 4 scale) | 68 | 1 / 16 (6.2%) | 1 / 16 | 3 / 16 | 2 / 16 | 0 |
| F2. Negated-Polarity 5-DoF `-TM_CCOEFF_NORMED` (`-umbra`, `-|B|`, `-PFSS`) | 10 | 0 / 16 (0.0%) | 0 / 16 | 4 / 16 | 1 / 16 | 0 |
| F3. Full-Circle Masked Bandpass + Power-Compression (`3 deg x 7 scale`, raw & row/col Z) | 12 | 2 / 16 (12.5%) | 3 / 16 | 5 / 16 | 3 / 16 | 0 |
| F4. Keypoint Matchers + Flip + RANSAC (`SIFT`, `SIFT_LoT`, `ORB`) | 24 | 0 / 16 (0.0%) | 0 / 16 | 6 / 16 | 0 / 16 | 0 |
| F5. FFT Whitened Spectral / Gradient-Magnitude 5-DoF | 16 | 1 / 16 (6.2%) | 1 / 16 | 3 / 16 | 2 / 16 | 0 |
| F6A. Top-12 Pose Local Patch `NMI` Re-Ranking | 8 | 1 / 16 (6.2%) | 1 / 16 | 2 / 16 | 1 / 16 | 0 |
| F6B. 5-DoF Gradient-Orientation Cosine Re-Ranking | 4 | 0 / 16 (0.0%) | 0 / 16 | 3 / 16 | 0 / 16 | 0 |
| F6C. 5-DoF Morphological Binary Mask `Dice` Re-Ranking | 4 | 1 / 16 (6.2%) | 1 / 16 | 5 / 16 | 1 / 16 | 0 |
| F7. Global Quantile / Radial 2D FFT PSD Descriptor Hungarian | 12 | 0 / 16 (0.0%) | 0 / 16 | 4 / 16 | 0 / 16 | 0 |
| **Overall Unsupervised Peak (All 158 Configs)** | **158** | **2 / 16 (12.5%)** | **3 / 16 (18.8%)** | **6 / 16 (37.5%)** | **3 / 16 (18.8%)** | **0** |
| **F8. God-Mode 2-Fold Oracle-Supervised 17-Feature Virtual-Corona+PFSS Regressor** | **6** | **2 / 16 (12.5%)** | **2 / 16 (12.5%)** | **4 / 16 (25.0%)** | **2 / 16 (12.5%)** | **0** |
| **Oracle (`solution/solve.sh`)** | 1 | **16 / 16 (100.0%)** | **16 / 16** | **16 / 16** | **16 / 16** | **1** |

## Forensic Spectral & Resampling Audit

| Set | Crop | `HF_cyclo max_z` (mean / max) | White-Noise Ref (mean / max) | `cyclo_ang_err90` (chance `22.5 deg`) | `psd_ang_err90` (chance `22.5 deg`) |
|---|---|---:|---:|---:|---:|
| Built `HMI16` PNGs | `136x136` | `5.08 / 7.53` | `4.65 / 5.94` | `24.35 deg` | `30.46 deg` |
| Built `AIA16` PNGs | `74x74` | `4.31 / 5.32` | `4.00 / 4.89` | `21.30 deg` | `20.49 deg` |
| 5-Seed `HMI80` (`sig_hmi=1.75`) | `136x136` | `5.11 / 8.75` | `4.65 / 5.94` | `21.47 deg` | `21.68 deg` |
| 5-Seed `AIA80` (`sig_aia=1.85`) | `74x74` | `4.31 / 6.51` | `4.00 / 4.89` | `21.62 deg` | `20.81 deg` |

## Verification & Robustness Suite

- `scripts/validate_tasks.py tasks/phys-solar-magnetocorona-001`: **PASSED** (`0` errors, `0` warnings)
- `scripts/audit_prompt_examples.py --task phys-solar-magnetocorona-001`: **PASSED** (`0` matches, `0` periodic series)
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-extreme-values`: **PASSED** (`11/11`)
- `authoring/test_verifier_regressions.py`: **PASSED** (`15/15`)
- `harbor run -p tasks/phys-solar-magnetocorona-001 --agent oracle`: **Reward = `1.0`** (`0` exceptions)
- `harbor run -p tasks/phys-solar-magnetocorona-001 --agent nop`: **Reward = `0.0`** (`0` exceptions)
