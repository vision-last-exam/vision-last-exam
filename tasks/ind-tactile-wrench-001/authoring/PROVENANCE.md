# Provenance & Solvability: `ind-tactile-wrench-001`

## Dataset Provenance
- **Dataset:** TaF-Dataset (`jiamig/taf-dataset`, MIT License; also distributed as `Voxel51/TaF-Tactile-Force`)
- **Source Sequence:** `taf_dataset/gs_mini/gs_mini_obj1` (GelSight Mini vision-based tactile sensor with `9x7` black marker array and tri-color RGB photometric-stereo LEDs)
- **Independent Objective Ground Truth:** Synchronized 30 Hz ATI six-axis industrial Force/Torque transducer (`observation.force_torque`, compressive normal force `F_n = -F_z` in Newtons, tangential shear `F_x, F_y`, and contact torques `T_x, T_y`).
- **Privacy & Sanitization:** Closed internal optical tactile camera (`audit_CAL_00_f15.png`, `audit_CLIP_03_f45.png`); strictly zero human faces possible, zero watermarks, zero audio streams, stripped container metadata.

## Solver-Independent Contact Selection Protocol (`authoring/build_task.py`)
All 7 contact clips (`CAL_01..CAL_02` and `CLIP_01..CLIP_05`) are selected **deterministically and exclusively from the 6-axis ATI ground-truth file `obj1_ft.npy`**, before decoding any video frames or running any visual/calibration solver:
1. **Local peak extraction:** Find all strict local maxima of $F_n = -F_z \ge 3.0\text{ N}$ over `[k - 45, k + 15)` across all 9 episodes, greedy deduplicated with `>= 120`-frame separation.
2. **Pad-interior center-of-pressure filter:** Require $r = \sqrt{T_x^2 + T_y^2} / F_n \le 8.0\text{ mm}$ so the contact sits inside the `18.6 × 14.3 mm` GelSight Mini active elastomer pad rather than levering against the rigid plastic bezel.
3. **Dynamic loading ramp & viscoelastic pre-history isolation:** Require $(F_n[k] - \min F_n[k-45:k]) / F_n[k] \ge 0.25$ (excluding flat sustained holds/creep) and $\max F_n[k-120:k-15] \le 0.85 \, F_n[k]$ (excluding contacts immediately following a larger grasp within the preceding `4.0 s` stress-relaxation window). This yields `54` clean isolated contacts purely from `obj1_ft.npy`.
4. **Full-range endpoint calibration & strictly bounded bimodal unseen test targets:** Deterministically pick the nearest unused isolated peak (`>= 180`-frame separation) to round a priori full-range endpoint calibration targets `[5.0, 26.5] N` (`CAL_01 = 5.12 N`, `CAL_02 = 26.65 N`, strictly bracketing every unseen test clip from below and above so rank clamping cannot score freebies and physical calibration interpolates without extrapolation) and bimodal unseen test targets `[8.5, 16.5, 20.0, 21.5, 24.5] N` (`[8.43, 16.52, 20.23, 21.37, 24.54] N`, `min_gap = 1.15 N`, `+8.09 N` low-to-mid jump, `5! = 120` permutations → `0.83% << 5%` random-guess probability), then permute `CLIP_01..CLIP_05` with fixed seed `np.random.default_rng(42)`.

## A Priori Physical Error-Budget Tolerance Derivation (Solver-Independent)
The verifier thresholds (`MRE <= 10%`, and every clip within `relative_error <= 20% OR abs_error <= 2.00 N`) are grounded in published GelSight Mini force-estimation physics and direct source-dataset measurements:
- **Published benchmarks:** FEATS (Helmut et al., `arXiv:2411.03315`) reports `~0.51–0.52 N` FEA-vs-F/T MAE and `< 0.8 N` normal-force MAE (`< 1.0 N` cross-sensor) for supervised U-Nets; dynamic/unknown-geometry GelSight force regression (Yuan et al., *Sensors* 2017) reports `0.62–1.2 N` RMSE.
- **Direct empirical measurements on `gs_mini_obj1`:** Within-clip loading-vs-unloading viscoelastic hysteresis at matched visual deformation reaches `1.25–2.20 N` at moderate load and `3.63 N` at peak load, and cross-episode low-force dispersion at matched marker compression has `IQR = 1.69 N`.
- Combining elastomer hysteresis (`~9%`), 30 Hz temporal peak-sampling quantization (`~3%`), and endpoint compliance interpolation (`~4.5%`) in quadrature gives `1σ ≈ 10.5%` → `2σ = 20%` per-clip relative bound with a `2.00 N` low-force floor, and expected mean relative error $E[|Z|] = \sqrt{2/\pi}\,\sigma \approx 8.4\% \le 10\%$ (`MRE <= 10%`).

## Solvability, Cross-Architecture Parity, Multi-Setting LK Shortcut Audit & Frontier Verification
See `authoring/verify_calibration_solver.py` and `authoring/calibration_solver_report.json`.

Using **only `/workspace/input.mp4` and the three calibration anchors (`CAL_00 = 0.00 N`, `CAL_01 = 5.12 N`, `CAL_02 = 26.65 N`)** (zero access to `tests/gt.json`):
1. **Zero-leakage pure 2-parameter Hertzian power-law solver (`F_n = K * eps_comp^alpha`, zero blend weights):** Extracting the 3-frame median-filtered shear-invariant perimeter-to-interior marker compression ratio $\varepsilon_{\text{comp}}$ (`60/60` valid 7×9 marker grids on every clip, `-sws_flags bitexact+accurate_rnd`) and uniquely solving `F_n = K * eps_comp^alpha` (`alpha = 0.78258, K = 266.7562`) from `CAL_01` and `CAL_02` (naturally anchored at `CAL_00 = (0, 0)`) achieves:
   - **Exact `5/5` ascending order** (`CLIP_05 < CLIP_04 < CLIP_02 < CLIP_03 < CLIP_01`),
   - **`MRE = 5.40%`** (`<= 10%`), with **all `5/5` clips passing `<= 20%` relative error alone (`1.27% – 14.51%`, four of five clips within `1.27% – 5.85%`, zero reliance on the `2.00 N` floor)**, **`reward = 1`**,
   - **Verified on real `linux/arm64` (`aarch64`) Docker container:** 100% bit-for-bit identical output (`reward = 1`, `5/5` exact order, `MRE = 5.40%`, `alpha = 0.78258, K = 266.7562`).
2. **Exact 100-setting Lucas-Kanade optical-flow average-rank baseline & rank-shortcut audit (ALL FAIL `reward = 0`):**
   - **Exact 100-setting LK average-rank `np.interp`** (`STEPS=(20,32,40,48,60)`, `WINDOWS=(25,31,35,41,51)`, `PERCENTILES=(80,85,90,95)`): fails **BOTH** MRE (`11.98% > 10%`) **AND** per-clip (`CLIP_02 = 15.13 vs 20.23 N`, `-25.2%` / `-5.10 N`) → `reward = 0`.
   - **All 6 interpolation variants on those exact LK average ranks also fail (`reward = 0`):** `lin_extrap` (`11.98%`, `CLIP_02` fails), `sqrt` (`15.62%`, `CLIP_05` fails), `ols_lin` (`13.43%`, `CLIP_02` fails), `ols_quad` (`CLIP_02` fails), `pow_rank` (`10.16%`, `CLIP_02` fails), and `pchip` (`CLIP_02` fails).
   - **All 21 integer joint-rank & standalone rank-only shortcuts + all 400 swept power-law exponents (`p in [0.05, 8.0]`):** all `reward = 0`.
3. **Fresh airgapped frontier evaluation on the final endpoint-bounded task:** `Gemini Neon (High)` (`30 min`, Python/OpenCV/SciPy/FFmpeg code execution enabled, `web_search = 0`, isolated workspace containing only `input.mp4` and `instruction.md`) **failed BOTH ranking AND magnitude calibration (`order_exact_match = false` — swapped `CLIP_02` and `CLIP_04`; `MRE = 34.32% > 10.00%`; `4/5` clips failed: `CLIP_05 = 4.38 vs 8.43 N` [`-48.07%`], `CLIP_02 = 10.96 vs 20.23 N` [`-45.81%`], `CLIP_03 = 12.20 vs 21.37 N` [`-42.92%`], `CLIP_04 = 11.19 vs 16.52 N` [`-32.28%`]) → `reward = 0`**.
