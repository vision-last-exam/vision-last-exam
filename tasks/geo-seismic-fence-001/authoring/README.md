# Authoring Notes: `geo-seismic-fence-001`

## Summary
- **Domain:** `D05 Civil & Earth Sciences`
- **Capability:** `III. Super-Decoding`
- **Modality:** `multi_image` (12 fence diagrams + 24 interior horizontal time-slices, `579.0 KiB` lossless stripped 8-bit grayscale PNGs)
- **Random-guess probability:** `1 / P(24, 12) = 7.720e-16` (`1 / 2^12 = 2.441e-4` even with oracle true/decoy pairing)

## Solvability Reason
Decisive visual cues reside in the continuous dipping reflection wavelets, polarity troughs/peaks, and shared corner traces (`N[t,0]=W[t,0]`, etc.) across the four enclosing vertical walls (`N, S, W, E`) around marked target depth `t* = 64` (canvas rows `116` and `312`). Because marine sedimentary strata follow smooth 3D surfaces `t(x, y)` satisfying `dt/dx = p(x, y, t)` and `dt/dy = q(x, y, t)` across the `36`-voxel blind margin, integrating local reflection slopes from interior target coordinates `(x, y, 64)` back to the four walls predicts both the phase-coherent horizontal map pattern and exact lateral intercept positions at `t* = 64`, separating true slices from same-block off-depth decoys shifted by `±20` voxels. An ideal 3D observer recovering the true interior dip tensor uniquely recovers all `12/12` mappings (Hungarian `12/12`, pairwise true-vs-decoy `12/12`, per-block Pearson `r` in `[+0.581, +0.929]`, median `+0.810`), while generic 2D/boundary/spectral heuristics fail (`max 3/12 = 25.0%`) because dipping strata shift horizontally across the missing `36`-voxel rim and same-block decoys defeat depth-agnostic strike or waveform matching.

## Source & License Verification
- **Primary raw survey:** Parihaka-3D (Taranaki Basin, New Zealand), released publicly by New Zealand Petroleum & Minerals (NZP&M) under Crown Copyright open reproduction terms (`https://www.nzpam.govt.nz/copyright/` — free reproduction in any format with attribution; zero ShareAlike/NC/ND).
- **Processed volume redistribution:** HuggingFace `Surojit-Utah/adasemseg-seismic-facies-datasets` (`parihaka_facies_train_images.npy` only, shape `(590, 782, 1006)`, `uint8`, **zero** Chevron-authored facies labels used), redistributed under `CC-BY-4.0` (Saha & Whitaker, IEEE TGRS 2025, `arXiv:2501.16760`, Zenodo DOI `10.5281/zenodo.21764042`).
- **Reproduction:** Download `Parihaka/parihaka_facies_train_images.npy` from `https://huggingface.co/datasets/Surojit-Utah/adasemseg-seismic-facies-datasets` and run:
  ```bash
  python3 authoring/build_task.py --src-npy /path/to/parihaka_facies_train_images.npy
  ```
- **Attribution:** Full verbatim NZP&M Crown Copyright notice, SEG/SEAM lineage note, and AdaSemSeg citation appear in `NOTICE`.

## Pre-Registered Selection Rule (Zero Reverse-Filtering)
From `authoring/build_task.py` (fixed parameters, zero solver-score filtering):
- Depth window: `t in [100, 228)` (`B = 128`, target midpoint `t* = 64`, global depth `t = 164`).
- Non-overlapping grid across `(x, y)` with stride `128` (`4 x 6 = 24` cells).
- Checkerboard parity `(r + c) % 2 == 0` (`12` strictly non-adjacent cubes, `128`-voxel rock separation, zero shared faces).
- Quality filter: raw clipping fraction `(val == 0 or 255) < 0.25` and `std > 10.0`. Keeps **all 12 of 12** blocks (`0` dropped; raw clip range `0.041..0.189`).
- Geometry: 4 outer walls normalized jointly per block (`mean = 128, std = 48`, preserving exact corner equality: `max_corner_trace_error_u8 = 0`). Target interior slice `[36:92, 36:92, 64]` (`G = 36` blind rim on all four sides, `56x56` native `1:1` voxels, zero resampling). Off-depth decoy `[36:92, 36:92, 64 ± 20]` (random sign per block, seed `20261231`).
- Per-block vertical autocorrelation at `dt = 20`: `mean = +0.0021`, `std = 0.4414`, `min = -0.5769`, `max = +0.7806` (individual blocks vary substantially due to dipping marine wavelet ringing, so `t* ± 20` is *not* claimed uniformly orthogonal per block).
- Shuffling: All 24 candidate slices shuffled into `slice_A` .. `slice_X` (`seed = 20261231`); block-to-fence IDs shuffled independently.

## Solvability & Baseline Summary (`authoring/baseline_results.json`)
- **24 classical CV, border, spectral, texture, keypoint, azimuth, and 0-media baselines:** max Hungarian accuracy **`3/12 (25.0%)`**, all **`reward = 0`** (`raw_NCC_tiled = 0/12`, `Coons2D_flat_NCC = 3/12`, `Laplace_inpaint_NCC = 1/12`, `MIND_raw/CLAHE = 1/12`, `DoG_CLAHE_NCC = 1/12`, `SIFT = 0/12`, `ORB = 1/12`, `Border1D_zero = 1/12`, `Border1D_lin_dip = 1/12`, `Border1D_shift_max = 3/12`, `Strike_azimuth_only = 2/12`, `0media_filesize_L1 = 0/12`).
- **Blind bespoke 3D dip-field diagnostics (2nd-order midpoint `RK2`, NOT generic CV):**
  - `RK2_iso_sg1.0_st3.0`: Hungarian `3/12 (25.0%)`, pairwise `8/12`, `r = +0.294` vs `+0.024`, `reward = 0`
  - `RK2_iso_sg1.5_st5.0`: Hungarian `6/12 (50.0%)`, pairwise `8/12`, `r = +0.460` vs `+0.019`, `reward = 0`
  - `RK2_iso_sg2.0_st7.0`: Hungarian `7/12 (58.3%)`, pairwise `8/12`, `r = +0.520` vs `+0.009`, `reward = 0`
  - `RK2_aniso_sg1.5_10_3`: Hungarian `6/12 (50.0%)`, pairwise `8/12`, `r = +0.440` vs `+0.036`, `reward = 0`
  - `RK2_ENS6_ds`: Hungarian `6/12 (50.0%)`, pairwise `8/12`, `reward = 0`
  - `RK2_ENS3_contrast_±20`: Hungarian `3/12 (25.0%)`, pairwise `11/12`, `reward = 0`
- **Oracle-3D-Interior-Dip upper bound (reads hidden interior 3D dip tensor; solvability proof only):**
  - Hungarian **`12/12`**, pairwise true-vs-decoy **`12/12`**:

| Fence | Grid | Raw Clip | Decoy `dt` | Oracle-3D `r(T)` | Oracle-3D `r(D)` | `ac(T, D)` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `fence_01` | `[0, 2]` | 0.142 | `+20` | `+0.632` | `-0.528` | `-0.438` |
| `fence_02` | `[2, 4]` | 0.092 | `-20` | `+0.663` | `-0.351` | `-0.378` |
| `fence_03` | `[0, 4]` | 0.117 | `+20` | `+0.929` | `-0.073` | `-0.144` |
| `fence_04` | `[2, 0]` | 0.137 | `+20` | `+0.581` | `+0.389` | `+0.386` |
| `fence_05` | `[2, 2]` | 0.108 | `-20` | `+0.829` | `+0.813` | `+0.736` |
| `fence_06` | `[1, 5]` | 0.126 | `-20` | `+0.822` | `-0.047` | `-0.172` |
| `fence_07` | `[1, 3]` | 0.137 | `-20` | `+0.797` | `-0.080` | `-0.018` |
| `fence_08` | `[3, 1]` | 0.121 | `-20` | `+0.870` | `+0.736` | `+0.781` |
| `fence_09` | `[0, 0]` | 0.179 | `-20` | `+0.866` | `-0.119` | `-0.015` |
| `fence_10` | `[3, 5]` | 0.139 | `+20` | `+0.717` | `-0.575` | `-0.462` |
| `fence_11` | `[1, 1]` | 0.189 | `+20` | `+0.868` | `+0.306` | `+0.326` |
| `fence_12` | `[3, 3]` | 0.041 | `-20` | `+0.795` | `-0.730` | `-0.577` |

## Automated Checks
- `validate_tasks.py`: PASS (`0 errors, 0 warnings`)
- `prescreen_media.py`: OK (`36` images, `0.57 MiB`, `example_leak_lines=[]`, `periodic_series=0`)
- `check_verifier_robustness.py --strict-duplicate-keys --strict-extreme-values`: PASS
- `authoring/verifier_fuzz_tests.py`: `60/60` PASS
- `authoring/fft_isotropy_audit.py`: `0` forbidden metadata chunks, `max_corner_trace_error_u8 = 0`, `tick_errors = 0`, median outer FFT peak-to-median `10.61` (zero resampling lattice)
- `exiftool`: zero sensitive metadata tags
- `ruff check --select E4,E7,E9,F,B`: PASS
- `ty check tests/evaluate.py`: PASS
- Harbor Docker `oracle`: **`1.000`** (`0` exceptions, `reward_valid=true`)
- Harbor Docker `nop`: **`0.000`** (`0` exceptions, `reward_valid=true`)

## Frontier Model Self-Evaluation (`authoring/astra_xhigh_eval.json`)
- **Model & Harness:** `GPT-6.3 Astra` (`reasoning_effort=xhigh`, Harbor 1.4 Docker, `codex 0.180.0`, code execution enabled, `authoring/` stripped, airgapped with `web_search_calls=0`).
- **Outcome:** **`3 / 12` (`25.0%`), `reward = 0`** (`valid_submission=true`, `exception_info=null`, `37m 52s`, `128` steps, `13.48M` input / `75.97K` output tokens, `$10.00`).
- **Per-item breakdown:** `exact = 3/12` (`fence_03`, `fence_10`, `fence_12`), `own_off_depth_decoy = 0/12`, `other_block_true = 3/12`, `other_block_decoy = 6/12`.
- **Failure analysis:** Across 128 tool steps, the agent wrote custom Python scripts using additive boundary-constrained interior reconstructions, 2D Fourier spectra, local time-shift models, distribution skewness, and global 1-to-1 assignment, but failed to integrate the curved 3D stratigraphic dip field across the `36`-voxel blind margin cleanly enough to disambiguate the 12 blocks and their `±20` off-depth decoys.
