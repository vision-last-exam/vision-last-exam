# Ground Truth Provenance, Physical Solvability & Frontier Self-Evaluation

## 1. Source Dataset & Independent Physical Ground Truth

- **Dataset**: `Pool Boiling High-Speed Video Datasets and Analysis Toolkit`
- **Canonical Dryad Deposit**: [doi:10.5061/dryad.kh18932mw](https://doi.org/10.5061/dryad.kh18932mw)
- **Hugging Face Mirror**: [UARK-NED3/PoolBoiling-HighSpeedVideo](https://huggingface.co/datasets/UARK-NED3/PoolBoiling-HighSpeedVideo)
- **Primary Peer-Reviewed Article**: Lige Zhang et al., *International Journal of Heat and Mass Transfer* **255**, 127894 (2025), [doi:10.1016/j.ijheatmasstransfer.2025.127894](https://doi.org/10.1016/j.ijheatmasstransfer.2025.127894)
- **License**: **CC0 1.0 Universal (Public Domain Dedication)** (`https://creativecommons.org/publicdomain/zero/1.0/`)

### Two Independent Laboratory Rigs Used
1. **Rig A (`SSi-HFE`, `/workspace/rig_a.mp4`, `600x864`, `16.97 MiB`)**:
   - Facility: Cooling Technologies Research Center (CTRC), Purdue University (Prof. Justin A. Weibel).
   - Setup: Structured silicon heater submerged in saturated dielectric fluid HFE-7100, imaged via Phantom high-speed camera.
   - Clips: 7 steady-state constant-power videos (`6W`, `12W`, `18W`, `24W`, `30W`, `36W`, `42W`), each extracted from the contiguous `0..100 s` playback window (3,000 native high-speed frames, uniformly strided 1-in-20 -> 150 frames per clip).
   - Calibration anchors: `A_CAL_1 = 6.0 W`, `A_CAL_2 = 18.0 W`, `A_CAL_3 = 42.0 W`.
   - Shuffled test clips: `A_TEST_01 = 30.0 W`, `A_TEST_02 = 12.0 W`, `A_TEST_03 = 36.0 W`, `A_TEST_04 = 24.0 W`.
2. **Rig B (`FCu-H2O`, `/workspace/rig_b.mp4`, `832x632`, `6.66 MiB`)**:
   - Facility: Nano Energy and Data-Driven Discovery (NED3) Laboratory, University of Arkansas (Prof. Han Hu).
   - Setup: Copper foam heater submerged in saturated deionized water, imaged via Phantom high-speed camera.
   - Clips: 7 steady-state constant-power videos (`15W`, `30W`, `60W`, `100W`, `150W`, `200W`, and post-CHF film-boiling `220W`), each extracted from the contiguous `100..300 s` playback window (6,000 native high-speed frames, uniformly strided 1-in-40 -> 150 frames per clip).
   - Calibration anchors: `B_CAL_1 = 15.0 W`, `B_CAL_2 = 100.0 W`, `B_CAL_3 = 200.0 W`.
   - Shuffled test clips: `B_TEST_01 = 150.0 W`, `B_TEST_02 = 220.0 W` (post-CHF film boiling), `B_TEST_03 = 30.0 W`, `B_TEST_04 = 60.0 W`.

### Zero Clock-Sync & Zero Exposure-Leak Verification
- **Zero clock-sync risk**: Every source video is a dedicated steady-state constant-power experiment labeled directly by the laboratory DC power supply (`<power>W.mp4`); there is no time-series alignment or trigger offset between camera and power sensor.
- **Zero background illumination shortcut**: Background 95th-percentile luminance (`p95`) is uniform across every single clip within each rig:
  - Rig A (`SSi-HFE`): `p95 = 254.0–255.0` across all 7 clips (`6W..42W`).
  - Rig B (`FCu-H2O`): `p95 = 225.0–226.0` across all 7 clips (`15W..220W`).
- **Privacy & Media Hygiene**: Strictly zero human faces (`strict_zero_face`), zero audio streams (`silent_video`, `audio_removed = true`), stripped container metadata (`-map_metadata -1`), total committed asset size `23.62 MiB <= 30.0 MiB`. See `authoring/audit_frames.png`.

---

## 2. Anti-Shortcut & Physical Solvability Benchmark (Measured on Final Encoded MP4s)

All baselines below calibrate strictly on the 3 provided calibration anchors per rig using piecewise-linear interpolation (zero test leakage) and are evaluated directly on the final committed `rig_a.mp4` and `rig_b.mp4` (`authoring/asset_verification.json`):

| Method | Rig A Rank | Rig A MRE / MaxRE | Rig B Nuc Rank | Rig B MRE / MaxRE | Combined 7-Clip MRE / MaxRE | Verifier Reward |
|---|---:|---:|---:|---:|---:|---:|
| Zero-pixel Monte Carlo (10,000 trials) | — | — | — | — | — | `0 / 10000` (0.00%) |
| `mean_dark` (mean intensity inversion) | False | Non-mono | True | 67.86% / 153.11% | Fails | `0` |
| `vaf` (hole-filled 2D vapor area fraction) | False | 71.21% / 201.32% | True | 68.60% / 154.77% | Fails | `0` |
| `diff_l1` (frame-to-frame L1 motion) | False | Non-mono | False | 39.37% / 111.56% | Fails | `0` |
| `grad` (mean spatial gradient / edges) | False | Non-mono | False | Non-mono | Fails | `0` |
| `Da` (single-mode PC1 amplitude alone) | False | 34.71% / 56.56% | True | 17.63% / 29.83% | Fails | `0` |
| `pc5` (5-mode PCA fluctuation RMS) | False | 20.80% / 38.84% | True | 5.49% / 15.32% | Fails | `0` |
| `ratio_lh` (2D spatial PSD low/high scale) | True | 11.45% / 29.72% | True | 14.46% / 29.32% | Fails | `0` |
| **Principled Physical Solver (`phys_idx = sqrt(ratio_lh * pc5)` + film-boiling detector)** | **True (4/4)** | **6.48% / 9.79%** | **True (4/4)** | **3.22% / 6.99%** | **5.08% / 9.81%** | **`1` (PASS)** |

Why simple metrics fail and `phys_idx` succeeds:
- Between `12 W` and `42 W` on Rig A, 2D vapor area fraction (`vaf`) and frame brightness (`mean_dark`) completely saturate (~`55%` VAF) as dense discrete bubbles coalesce into fewer, larger transparent refractive vapor mushrooms.
- Post-CHF film boiling (`B_TEST_02`, `220 W`) forms a stable Leidenfrost vapor blanket feeding a narrow central vapor jet, causing `mean_dark` (`35.29`), `diff_l1` (`21.55`), and `grad` (`0.95`) to collapse *below* even the lowest `15 W` nucleate anchor (`38.35`, `23.29`, `1.40`), fooling any naive brightness/motion regressor into ranking `220 W` as lowest power.
- Coupling the coalesced spatial length-scale shift (`ratio_lh` = low-k / high-k 2D spatial PSD) with multi-mode vapor fluctuation amplitude (`pc5`) yields a smooth, monotonic physical proxy across both rigs (`MRE = 5.08%`, `MaxRE = 9.81%`, over `2x` inside the `12.0%` MRE / `20.0%` per-clip tolerances).

---

## 3. Isolated Airgapped Frontier Self-Evaluation (`Gemini Neon (High)`)

Full record saved in `authoring/frontier_self_eval_gemini_4_neon_high.json`.

- **Setup**: Clean isolated workspace containing ONLY `instruction.md`, `clip_manifest.csv`, `rig_a.mp4`, and `rig_b.mp4`. Strictly airgapped (`web_search_calls = 0`, `--network none` Docker execution, full Python/NumPy/SciPy/FFmpeg/visual-frame inspection enabled).
- **Runtime**: `47 min 15 s` (`2,835 s`, within the `7,200 s` budget).
- **Official Verifier Result**: **`reward = 0` (`FAIL`)**
  - `rig_a_ascending_order`: **PASS** (`["A_TEST_02", "A_TEST_04", "A_TEST_01", "A_TEST_03"]`)
  - `rig_b_ascending_order`: **PASS** (`["B_TEST_03", "B_TEST_04", "B_TEST_01", "B_TEST_02"]`)
  - `film_boiling_clip`: **PASS** (`"B_TEST_02"`)
  - `heater_power_w` (`MRE = 8.02% <= 12.0%`, **`MaxRE = 43.33% > 20.0%`**):
    - `A_TEST_01`: `28.8 W` vs `30.0 W` (`4.00%`) — PASS
    - `A_TEST_02`: `11.8 W` vs `12.0 W` (`1.67%`) — PASS
    - `A_TEST_03`: `34.0 W` vs `36.0 W` (`5.56%`) — PASS
    - `A_TEST_04`: `24.1 W` vs `24.0 W` (`0.42%`) — PASS
    - `B_TEST_01`: `149.5 W` vs `150.0 W` (`0.33%`) — PASS
    - **`B_TEST_03`: `43.0 W` vs `30.0 W` (`43.33%`) — FAIL**
    - `B_TEST_04`: `60.5 W` vs `60.0 W` (`0.83%`) — PASS

This blind run simultaneously proves (a) **unambiguous physical solvability** (independent blind analysis nailed 6/7 powers within `0.33%–5.56%`, both exact rankings, and post-CHF film-boiling detection) and (b) **genuine frontier-model difficulty** (`Gemini Neon (High)` still scored `reward = 0` after 47 minutes of custom 3D axisymmetric volume and kymograph-PIV fluid modeling due to projection over-counting on the copper-foam nucleate-coalescence onset at `30 W`, where `phys_idx` achieves `29.76 W` / `-0.80%`).
