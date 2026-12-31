# `phys-saturn-ringshadow-001` — Authoring & Verification Notes

## Overview

- **Domain:** `D01 Physical Sciences`
- **Capability:** `III. Super-Decoding`
- **Modality:** `multi_image` (`12` native uncropped `1024x1024` grayscale PNGs, `3.41 MiB` total)
- **Source:** 100% real-world spacecraft captures from **NASA / JPL Cassini Imaging Science Subsystem Wide Angle Camera (ISS WAC)** (`CB2` `750 nm` continuum filter, CISSCAL 4.0beta calibrated `I/F`), retrieved from the **NASA Planetary Data System (PDS) Ring-Moon Systems Node (OPUS)** (`CO-S-ISSNA/ISSWA-2-EDR-V1.0`).
- **License:** **Public Domain** (US Government Work, NASA / JPL-Caltech / Space Science Institute; `17 U.S.C. § 105`).
- **Ground Truth:** Objective spacecraft ephemeris (`RINGGEOsolarringopeningangle1` = planetocentric sub-solar ring-plane elevation $B_{\text{sun}}$ from NASA/JPL NAIF SPICE kernels), strictly distinct across all 12 epochs (`|B_sun|` from `1.173°` to `25.898°`, minimum adjacent gap `1.532°`).

## Pre-Registered Cohort Design & Anti-Shortcut Controls

1. **Zero filter or sensor confounder:** All 12 frames come from the identical camera (`ISSWA`), identical mode (`FULL`, `1024x1024`), identical narrowband continuum filter (`CB2`, `750 nm`), and `MISSING_LINES = 0`.
2. **Zero geometric resampling leak:** Every asset sits on the native 1:1 sensor pixel grid converted via one uniform monotonic `asinh` radiometric stretch (`y = asinh(8.0 * clip(I/F / p99_bright, 0, 1.5)) / asinh(9.2)`).
3. **Covariate decorrelation (no reverse-filtering by solver score):** Twelve seasonal `|B_sun|` bins (`B01`–`B12`) were populated purely from NASA PDS OPUS ephemeris metadata to mix low and high viewing inclinations (`|B_obs| ∈ [0.29°, 37.38°]`), sunlit (`6/12`) and unlit backlit (`6/12`) ring faces, spacecraft ranges (`1.54M–3.93M km`), solar phase angles (`38.7°–118.6°`), northern (`2009–2016`) and southern (`2004–2008`) seasonal hemispheres, and arbitrary native spacecraft roll angles:
   - `|B_obs|` vs `|B_sun|`: Kendall $\tau = +0.242$
   - `phase` vs `|B_sun|`: Kendall $\tau = -0.212$
   - `dist_km` vs `|B_sun|`: Kendall $\tau = +0.303$
   - `lit_face` vs `|B_sun|`: Kendall $\tau = +0.369$
   - `calendar year` vs `|B_sun|`: Kendall $\tau = +0.199$
   - `exposure_s` vs `|B_sun|`: Kendall $\tau = 0.000$
   - `PNG filesize` vs `|B_sun|`: Kendall $\tau = +0.152$
   - `obs_idx` (`seed = 21` derangement) vs `|B_sun|`: Kendall $\tau = -0.030$ (`0/12` exact matches for both ascending and descending ID order)

## Solvability Proof (Independent Blind 3D Physics Oracle)

`authoring/blind_physics_oracle.py` reads ONLY `/workspace/obs_01.png`–`obs_12.png` and universal Saturn / Cassini ISS WAC physical constants (`R_eq = 60,268 km`, `R_pol = 54,364 km`, C/B/Cassini/A ring radii, `IFOV = 59.749 µrad/px`). It performs coarse-to-fine 3D pinhole ray-tracing inversion of `(cx, cy, roll, B_obs, R_eq_px, |B_sun|, delta_lambda)` with closed-form bounded planet/ring reflectance projection across both shadow regimes (multi-band ring shadows on Saturn's oblate globe AND Saturn's oblate shadow cut across the sunlit ring plane):

- **Blind Exact Recovery:** `12 / 12` (`100%`, reward = `1`, Kendall $\tau = +1.0000$, Spearman $\rho = +1.0000`)
- **Angular Accuracy:** MAE $= 0.55^\circ$ across `[1.17°, 25.90°]` (`sc ∈ [0.720, 0.940]` on all 12 images), cleanly resolving every `>= 1.53°` inter-epoch step.

## Classical CV / ML / 0-Media Baseline Ablation

`authoring/classical_cv_baselines.py` executes **29 distinct non-physics attacks** (lexicographic, reverse, 10k Monte Carlo random, PNG filesize, mean/std/p90/area/gap/entropy photometry, Sobel/Canny/DoG/FFT high-frequency & directional anisotropy, PCA aspect ratio `b/a`, bright radius, convex-hull shadow-cut fraction, distance transform, centroid shift, spectral Fiedler ordering under raw NCC, DoG-NCC, CLAHE-NCC, MIND-NCC, NMI, SIFT, ORB, phase correlation, and PCA-1D):

- **All 29 attacks fail:** `0 / 29` solve (`reward = 0`), max exact rank match = `3 / 12`, max $|\tau| = 0.4545$.

## Frontier Model Self-Evaluation

Full forensics for the clean airgapped `GPT-6.3 Astra (xhigh)` Harbor trial (`reward = 0.0`, `AgentTimeoutError` at `5400s`, `web_search_calls = 0`, `91` commands, `175` reasoning blocks, top-ranked intermediate ordering at cmd `#86`: `0/12` exact, $\tau = +0.1515$; max `4/12` across all 20 printed candidates) alongside the clearly separated `12/12` blind 3D physics oracle verification are archived in `authoring/blind_eval.md` and `authoring/astra_xhigh/run_summary.json`.

## Reproducibility & Verification Commands

```bash
# 1. Deterministically rebuild assets, gt.json, solve.sh, and provenance.json from NASA PDS OPUS
python3 tasks/phys-saturn-ringshadow-001/authoring/build_task.py

# 2. Verify all 29 classical CV / ML baselines fail (reward = 0)
python3 tasks/phys-saturn-ringshadow-001/authoring/classical_cv_baselines.py

# 3. Verify 59-case verifier fuzz suite
python3 tasks/phys-saturn-ringshadow-001/authoring/test_verifier_fuzz.py

# 4. Run independent blind 3D ray-tracing physics oracle (12/12 exact match)
python3 tasks/phys-saturn-ringshadow-001/authoring/blind_physics_oracle.py
```
