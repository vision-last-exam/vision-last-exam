# Authoring Notes: `geo-seismic-fence-001`

## Summary
- **Domain:** `D05 Civil & Earth Sciences`
- **Capability:** `III. Super-Decoding`
- **Modality:** `multi_image` (12 fence diagrams `288x400` + 24 interior horizontal time-slices `56x56`, `461.6 KiB` lossless stripped 8-bit grayscale PNGs)
- **Random-guess probability:** `1 / P(24, 12) = 7.720e-16` (`1 / 2^12 = 2.441e-4` even with oracle true/decoy pairing)

## Solvability Reason
Decisive visual cues reside in the continuous dipping reflection wavelets, polarity peaks/troughs, and exact shared corner traces (`max_corner_trace_error_u8 = 0`) across the four native `96x128` outer vertical walls (`N, S, W, E`) around marked target depth `t* = 64` (canvas rows `116` and `312`). Unwrapping the four walls into a closed periodic `380x128` perimeter cylinder, solving the sparse closed-loop Relative Geological Time (RGT) linear system from periodic 2D structure-tensor dips `p = dt/ds`, interpolating each closed horizon curve `t(s; tau_k)` across the `20`-voxel blind margin via transfinite Coons surface interpolation (with inverse-distance-weighted horizon amplitudes), and monotonically inverting in depth reconstructs the full interior 3D seismic volume `V_hat(x, y, t)` strictly from the four walls (zero hidden interior data). Correlating all 24 candidates against `V_hat(x, y, t)` at `t* = 64` and off-depths (`|t - 64| >= 10`) under the exact 24-slot joint assignment (`solution/solve.py`) uniquely recovers all **`12/12`** mappings across **7/7** parameter perturbations (`reward = 1`, pairwise `12/12`, per-block `r64(T)` in `[+0.168, +0.891]`, median `+0.725`, minimum true-vs-decoy direct margin `+0.243`, minimum 2x2 joint margin `+0.244`), whereas all **29** non-RGT classical CV/border/spectral/planar-dip/metadata baselines (`max 6/12` pure 2D, `max 9/12` planar-dip) and all **8** open-loop `RK2` dip-field configs (`9/12`–`11/12`) score `reward = 0`. See `authoring/walls_only_audit.md` and `solution/solve.py`.

## Source & License Verification
- **Primary raw survey:** Parihaka-3D (Taranaki Basin, New Zealand), released publicly by New Zealand Petroleum & Minerals (NZP&M) under Crown Copyright open reproduction terms (`https://www.nzpam.govt.nz/copyright/` — free reproduction in any format with attribution; zero ShareAlike/NC/ND).
- **Processed volume redistribution:** HuggingFace `Surojit-Utah/adasemseg-seismic-facies-datasets` (`parihaka_facies_train_images.npy` only, shape `(590, 782, 1006)`, `uint8`, **zero** Chevron-authored facies labels used), redistributed under `CC-BY-4.0` (Saha & Whitaker, IEEE TGRS 2025, `arXiv:2501.16760`, Zenodo DOI `10.5281/zenodo.21764042`).
- **Reproduction:** Download `Parihaka/parihaka_facies_train_images.npy` from `https://huggingface.co/datasets/Surojit-Utah/adasemseg-seismic-facies-datasets` and run:
  ```bash
  python3 authoring/build_task.py --src-npy /path/to/parihaka_facies_train_images.npy
  ```
- **Attribution:** Full verbatim NZP&M Crown Copyright notice, SEG/SEAM lineage note, and AdaSemSeg citation appear in `NOTICE`.

## Pre-Registered Selection Rule (`B2_L96_G20_dt28`, Zero Reverse-Filtering)
From `authoring/build_task.py` (fixed parameters, zero solver-score filtering):
- Depth window: `t in [100, 228)` (`B_T = 128`, target midpoint `t* = 64`, global depth `t = 164`).
- Non-overlapping coarse grid across `(x, y)` with stride `S_XY = 128` (`4 x 6 = 24` cells), checkerboard parity `(r + c) % 2 == 0` (`12` strictly non-adjacent cells).
- Centered lateral sub-block inside each `128x128` cell: `B_XY = 96` (`offset = +16` on `x` and `y`; `>= 160`-voxel axial rock separation, `>= 32`-voxel diagonal clearance, zero shared faces or edges).
- Quality filter: raw clipping fraction `(val == 0 or 255) < 0.25` and `std > 10.0`. Keeps **all 12 of 12** blocks (`0` dropped; raw clip range `0.035..0.201`).
- Geometry: 4 outer walls (`96x128` each) normalized jointly per block (`mean = 128, std = 48`, preserving exact corner equality: `max_corner_trace_error_u8 = 0`). Target interior slice `[20:76, 20:76, 64]` (`G = 20` blind rim on all four sides, `56x56` native `1:1` voxels, zero resampling). Off-depth decoy `[20:76, 20:76, 64 ± 28]` (random sign per block, seed `20261231`).
- Per-block vertical autocorrelation at `dt = 28`: `mean = -0.0763`, `std = 0.3129`, `min = -0.4769`, `max = +0.4306`.
- Shuffling: All 24 candidate slices shuffled into `slice_A` .. `slice_X` (`seed = 20261231`); block-to-fence IDs shuffled independently.

## Solvability & Baseline Summary (`authoring/baseline_results.json`, `authoring/walls_only_audit.md`)
- **29 non-RGT baselines (classical 2D CV, border, spectral, texture, keypoint, azimuth, 0-media/metadata, and planar/linear-dip):** ALL **`29/29` score `reward = 0`** (`raw_NCC_tiled = 0/12`, `Coons2D_flat_NCC = 4/12`, `Laplace_inpaint_NCC = 1/12`, `MIND_raw = 3/12`, `DoG_CLAHE_NCC = 2/12`, `Sobel_NCC = 2/12`, `SIFT = 1/12`, `ORB = 1/12`, `SSIM_coons = 2/12`, `Border1D_zero = 5/12`, `Border1D_shift_max12 = 6/12`, `Border1D_lin_dip = 8/12`, `Coons_planar_dip_NCC = 9/12`, `0media_filesize_L1 = 0/12`, `0spatial_entropy_L1 = 0/12`, `0spatial_mean_L1 = 0/12`). In an independent `Joint24` sweep (`t in [16..112]`), `Border1D_lin_dip` caps at `9/12` (1,064 variants), `Coons_planar_dip` caps at `11/12` (1,330 variants, bilinear-dip), and quadratic dip LSQ caps at `11/12` direct / `10/12` `Joint24`.
- **Blind bespoke open-loop 3D `RK2` dip-field configs:** ALL **`8/8` `Direct64` configs** (`9/12`–`11/12`) and all `6/6` `pow_w=2.0` `Joint24` configs (`9/12`–`11/12`) score `reward = 0`; an isolated single `RK2` config (`sg=1.5, st=5.0, pow_w=1.0`, `1/13`) and raw `RK2_ENS4_mean` reached `12/12` under full `Joint24` depth sweeps (`authoring/walls_only_audit.md` §3.3).
- **100% Walls-Only Blind 3D Periodic-RGT + Coons Reference Oracle (`solution/solve.py`, ZERO hidden interior cube, ZERO `gt.json`):** **`12/12` (`reward = 1`) across all `7/7` tested parameter perturbations** (`sg in {1.0, 1.2, 1.5, 2.0}`, `st in {(4,2), (5,2.5), (6,3), (8,4), (5,5)}`, `lam_t in {0.06, 0.08, 0.10, 0.12, 0.18, 0.25}`, `lam_s2 in {0.01, 0.02, 0.03, 0.05, 0.06}`). Default config (`sg=1.5, st=(6,3), lam_t=0.12, lam_s2=0.03`):

| Fence | Grid | Raw Clip | Decoy `dt` | Walls-Only `r64(T)` | Walls-Only `r64(D)` | Best Other `r64(O)` | `mDir` | `mJ2` | `ac(T, D)` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `fence_01` | `[0, 2]` | 0.147 | `+28` | `+0.513` | `-0.507` | `+0.442` | `+1.020` | `+1.119` | `-0.242` |
| `fence_02` | `[2, 4]` | 0.088 | `-28` | `+0.608` | `+0.365` | `+0.583` | `+0.243` | `+0.244` | `+0.157` |
| `fence_03` | `[0, 4]` | 0.114 | `+28` | `+0.729` | `-0.510` | `+0.537` | `+1.239` | `+1.349` | `-0.477` |
| `fence_04` | `[2, 0]` | 0.130 | `+28` | `+0.168` | `-0.325` | `+0.408` | `+0.493` | `+0.576` | `+0.296` |
| `fence_05` | `[2, 2]` | 0.108 | `-28` | `+0.717` | `-0.746` | `+0.444` | `+1.463` | `+1.672` | `-0.395` |
| `fence_06` | `[1, 5]` | 0.122 | `-28` | `+0.827` | `+0.488` | `+0.454` | `+0.339` | `+0.430` | `+0.151` |
| `fence_07` | `[1, 3]` | 0.121 | `-28` | `+0.891` | `+0.397` | `+0.406` | `+0.495` | `+0.420` | `+0.336` |
| `fence_08` | `[3, 1]` | 0.137 | `-28` | `+0.791` | `-0.427` | `+0.166` | `+1.218` | `+1.281` | `-0.330` |
| `fence_09` | `[0, 0]` | 0.183 | `-28` | `+0.829` | `-0.452` | `+0.537` | `+1.281` | `+1.491` | `-0.404` |
| `fence_10` | `[3, 5]` | 0.136 | `+28` | `+0.703` | `+0.291` | `+0.290` | `+0.411` | `+0.473` | `+0.431` |
| `fence_11` | `[1, 1]` | 0.201 | `+28` | `+0.879` | `-0.000` | `+0.467` | `+0.880` | `+1.081` | `-0.233` |
| `fence_12` | `[3, 3]` | 0.035 | `-28` | `+0.721` | `-0.088` | `+0.379` | `+0.809` | `+0.815` | `-0.206` |

## Automated Checks
- `validate_tasks.py`: PASS (`0 errors, 0 warnings`)
- `prescreen_media.py`: OK (`36` images, `0.45 MiB`, `example_leak_lines=[]`, `periodic_series=0`)
- `check_verifier_robustness.py --strict-duplicate-keys --strict-extreme-values`: `9/9` PASS
- `authoring/verifier_fuzz_tests.py`: `60/60` PASS
- `authoring/fft_isotropy_audit.py`: `0` non-core PNG chunks (strictly `{IHDR, IDAT, IEND}`), `max_corner_trace_error_u8 = 0`, `tick_errors = 0`, median outer FFT peak-to-median `11.81`
- `exiftool`: zero non-core metadata tags across all 36 PNGs
- `ruff check --select E4,E7,E9,F,B`: PASS
- `ty check` (`tests/evaluate.py`, `solution/solve.py`): PASS
- Harbor Docker `oracle` (executing walls-only `solution/solve.py` on `/workspace/*.png`): **`1.000`** (`0` exceptions, `30s`)
- Harbor Docker `nop`: **`0.000`** (`0` exceptions, `11s`)

## Frontier Model Self-Evaluation (`authoring/astra_xhigh_eval.json`)
- **Model & Harness:** `GPT-6.3 Astra` (`reasoning_effort=xhigh`, Harbor 1.4 Docker, `codex` CLI, code execution enabled, `authoring/` and `solution/` excluded, airgapped with `web_search_calls=0`).
- **Outcome (rebuilt `B2_L96_G20_dt28`):** **`9 / 12` (`75.0%`), `reward = 0`** (`valid_submission=true`, `exception_info=null`, `51m 21s`, `95` shell commands, `18.47M` input / `80.65K` output tokens, `$12.29`).
- **Per-item breakdown:** `exact = 9/12` (`fence_01`, `fence_03`, `fence_04`, `fence_05`, `fence_06`, `fence_07`, `fence_09`, `fence_11`, `fence_12`), `own_off_depth_decoy = 1/12`, `other_block_true = 1/12`, `other_block_decoy = 1/12` (missed `fence_02`, `fence_08`, `fence_10`).
- **Failure analysis:** Across 95 shell commands, the agent wrote Python scripts testing Coons patches, `spsolve` boundary interpolation, differential-evolution transport/edge-slope models, Fourier/autocorrelation profiles, skewness/kurtosis, patch correlation, and Hungarian ensembles, yet failed to solve the closed-loop 3D RGT stratigraphic horizon field and joint target/off-depth assignment, missing `fence_02`, `fence_08`, and `fence_10` (all three cleanly solved by walls-only `solution/solve.py` with `mJ2` `+0.244`, `+1.281`, `+0.473`).
