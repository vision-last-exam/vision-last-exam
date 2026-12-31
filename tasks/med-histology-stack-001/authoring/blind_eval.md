# Blind Evaluation & Verification Report: `med-histology-stack-001`

## Design Summary

- **Task schema:** 3-section cross-stain serial histopathology sub-field matching and `O(2)` pose decoding on real human prostate cryosections from the CC0-1.0 MIIT test dataset (Wess et al., *GigaScience* 2025, `10.1093/gigascience/giaf035`, `10.5281/zenodo.14931377`).
- **Assets (`41` lossless RGB PNGs, `7,461,136` bytes / `7.12 MiB`, uniform `1.25 um/px`):**
  - `ref/ref_01.png`–`ref_05.png` (`384x384 px`, `480x480 um`, Sec 6 magenta-pink HES, `z = 0 um`).
  - `mid/mid_01.png`–`mid_18.png` (`256x256 px`, `320x320 um`, Sec 8 golden-saffron HES variant, `z = +20 um`): 5 true off-center targets + 13 matched-pair distractors (`Pt-71`, `Pt-15`, `Pt-120`, `Pt-61`, `Pt-34`, `Pt-114`, `Pt-90`, `Pt-35`, `Pt-84`, `Pt-108`, `D-1450-730`, `D-2050-1810`, `D-610-2050`).
  - `ihc/ihc_01.png`–`ihc_18.png` (`256x256 px`, `320x320 um`, Sec 10 hematoxylin-counterstained IHC, `z = +40 um`): 5 true off-center targets + 13 matched-pair distractors from the **same** 13 withheld regions (every decoy samples full matched `30–50 um` / `45–90 um` synthetic `mid`–`ihc` offsets with `100.0%` tissue-mask containment and `0.00%` overlap).
- **Target regions (zero folds, bubbles, tears, or slits; all 15 target PNGs are SHA-256 identical to the prior 29-PNG revision):**
  - `ref_01`: `Pt-98` (`16` MIIT neighbors inside `r = 750 px`).
  - `ref_02`: `Pt-39` (`30` MIIT neighbors).
  - `ref_03`: `Pt-54` (`39` MIIT neighbors).
  - `ref_04`: `R-2340-2100` (`Sec 6` interior glandular anchor `(2340, 2100)`, `18` MIIT neighbors).
  - `ref_05`: `R-810-630` (`Sec 6` interior glandular anchor `(810, 630)`, `21` MIIT neighbors).
- **Selection policy:** Target and distractor regions were selected strictly for tissue cleanliness, zero artifacts/folds/slits/borders, pairwise disjointness, and `§3.1` anatomical non-symmetry/chirality uniqueness (no reference-solver reverse-filtering). Sub-crop offsets enforce `asym >= 0.45` and a unified 6-channel `§3.1` cross-section chirality guard (`opp_wins <= 2/6`, mean NCC margin `>= +0.015` at `sigma = 1.5`) so off-center cropping preserves asymmetric glandular branches.
- **Geometric guarantees (`authoring/selection_manifest.json`, `authoring/registration_audit.json`):**
  - `100.0%` tissue-mask containment across all 41 crops; `0.00%` polygon pixel overlap within every section (`Sec 6`, `Sec 8`, `Sec 10`).
  - Synthetic off-center shift `30–50 um` radially; max total per-axis offset including MIIT LOO residual `60.58 um` (`48.46 px` in `ref_XX`, strictly inside the `80 um` half-margin and prompt bound `<= 78 um / <= 62 px`).
  - Synthetic `mid`–`ihc` separation `45–90 um` (max `80.62 um`; max `81.65 um` incl. LOO residual).
  - Global rigid fits vs whole-slide 8x image registration: `Sec 8->6 = -2.28 deg` (`0.22 deg` diff), `Sec 10->6 = -29.53 deg` (`0.53 deg` diff). Validated angular error bound `2.21 deg` -> `+-25.0 deg` tolerance gives **`11.29x` safety margin** (`R-2340-2100`'s `229.05 px` nearest-neighbor LOO reflects peripheral elastic expansion on `Pt-79`/`Pt-80` in `Sec 10`, `shear = 1.1964`, while independent image registration confirms `S8 dtheta = -1.0 deg, NCC = 0.672` and `S10 dtheta = +6.5 deg, NCC = 0.477`).
  - Random-guess pass probability: **`2.467e-24`** (`P(18, 5) * 2^5 * 7.2^5` per level, squared).
  - Uniform `1.25x` `INTER_AREA` downsampling + `sigma=0.45` Gaussian pre-blur suppresses resampling lattice peaks (`max_popescu_farid_offaxis_z = 11.47`; oracle-ID `mod90` mean error `15.74 deg` vs `11.25 deg` uniform random). All 41 PNGs contain strictly `{IHDR, IDAT, IEND}` chunks with `0` non-filesystem metadata tags (`exiftool`).
- **Zero-image / RGB distribution check on the 18-tile pools (5 true vs 13 decoy):**
  - `mid`: `bytes sym_AUC = 0.846` (raw `0.154`), `entropy sym_AUC = 0.862` (raw `0.138`), `R = 0.646`, `G = 0.754`, `B = 0.877` (bright white lumens in true acinar glands vs denser stroma in decoys; `ByteSize-RankMatch` and `Entropy-RankMatch` still score `full_stack = 0/5`, `reward = 0`).
  - `ihc`: `bytes sym_AUC = 0.585` (raw `0.585`), `entropy sym_AUC = 0.538` (raw `0.538`), `R = 0.646` (raw `0.354`), `G = 0.631` (raw `0.369`), `B = 0.662` (raw `0.662`).

## 36-Setting Mirror-Disambiguation Audit (`authoring/mirror_uniqueness_audit.py`)

Directly addresses the PR #557 rejection criterion (`>= 27/36` opposite-mirror wins on 3/5 fields) and uses scale-normalized conditional `ihc | (ref + mid)` holding `ref` and `mid` at ground truth while flipping `ihc` alone. Grid: **6 channels** (`GrayInv`, `LAB-L`, `LumenSoft`, `InvRed`, `RuifH-InvR`, `GradMag`) × **3 untruncated `(0,0)`-kernel Gaussian scales** (`0.5, 1.5, 3.0`) × **2 metrics** (`MaskedNCC` inscribed-disk 72-angle full-slide + `NMI24` percentile-robust 72-angle `step=2` no-wrap sliding disk). Also reports alternate `RuifH-BmR` IHC grid and `noGrad_30` subsets:

| Field (Region) | `mid_ref` (`NCC+NMI`, `noGrad`, mean) | `ihc_ref` (`NCC+NMI`, `noGrad`, mean) | `ihc_ref` alt `RuifH-BmR` (mean) | `ihc<-mid` (18 NCC) | `ihc \| (r+m)` (18 z-norm) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `ref_01` (`Pt-98`) | `8/36` (`3+5`, `2/30`, `+0.0528`) | `9/36` (`2+7`, `6/30`, `+0.0362`) | `9/36` (`+0.0340`) | `12/18` (`-0.0329`) | `6/18` (`+0.404z`) |
| `ref_02` (`Pt-39`) | `6/36` (`4+2`, `2/30`, `+0.0159`) | `16/36` (`3+13`, `10/30`, `+0.0146`) | `17/36` (`+0.0127`) | `18/18` (`-0.0252`) | `1/18` (`+0.453z`) |
| `ref_03` (`Pt-54`) | `4/36` (`1+3`, `0/30`, `+0.0647`) | `11/36` (`6+5`, `5/30`, `+0.0308`) | `12/36` (`+0.0289`) | `15/18` (`-0.0131`) | `4/18` (`+0.666z`) |
| `ref_04` (`R-2340-2100`) | `15/36` (`4+11`, `10/30`, `+0.0267`) | `12/36` (`5+7`, `6/30`, `+0.0118`) | `14/36` (`+0.0126`) | `18/18` (`-0.0682`) | `10/18` (`-0.146z`) |
| `ref_05` (`R-810-630`) | `4/36` (`2+2`, `0/30`, `+0.0269`) | `6/36` (`3+3`, `0/30`, `+0.0125`) | `6/36` (`+0.0103`) | `7/18` (`+0.0044`) | `4/18` (`+0.159z`) |
| **Mean / Max** | **`7.4/36` (max `15/36`)** | **`10.8/36` (max `16/36`)** | **`11.6/36` (max `17/36`)** | **`14.0/18`** | **`5.0/18` (max `10/18`)** |

- **`0 / 5` fields `>= 18/36`** across `mid_ref` (all 5 strictly positive mean margin `+0.0159` to `+0.0647`), `ihc_ref` (max `16/36`, all 5 strictly positive `+0.0118` to `+0.0362`), and `ihc_ref_alt_bmr` (max `17/36`, all 5 strictly positive `+0.0103` to `+0.0340`).
- `NCC_noGrad_15` true-orientation win rate: **`97.3%` (`73/75`)** on `mid_ref`, **`93.3%` (`70/75`)** on both `ihc_ref` and `ihc_ref_alt_bmr`.
- Note on `ref_04` `ihc | (r+m) = 10/18 (-0.146z)`: stems from unconstrained `40%` corner overlap on equal-size `mid`/`ihc` tiles; exact GT-shifted `mid<->ihc` correlation remains strongly positive (`+0.384` to `+0.466`), and `ref_04` `ihc_ref` passes directly at `12/36` (`2/15` `NCC_noGrad`).

## Reproducible Classical CV, Hybrid, Ensemble, ML & FFT Red-Team Suite (`authoring/classical_cv_baselines.py`)

Round-2 blind review broke the prior 12-tile pool (`29` PNGs) via `21` unweighted Borda percentile-rank 17-channel ensemble variants (`All17`, `NoLocalZ16`, `IntStain10` at `sza=120`). Expanding matched-pair distractors from `7` to `13` (`18` tiles/pool, `41` PNGs) and incorporating exact `step=1` batched 2D FFT overlap-NCC + full 576-variant `borda_17ch_ensemble` (`{Gray1.5Mid, LAB1.5Mid} × {sig=1.0, 1.5, 2.0} × {All17, NoLocalZ16, IntStain10, Core8} × {Rank, PerRefRank, Z, PerRefZ} × {wm=0.0..0.5}`) yields **`0 / 801` `reward=1` solves**:

| Attack Family | Count | Best `mid` (p/j) | Best `ihc` (p/j) | Best `full_stack` | Solved (`reward=1`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Zero-image (order, byte-size, entropy, rand-2000) | 5 | `2/0` | `0/0` | `0/5` | `0` |
| Keypoint (`SIFT`, `RootSIFT`, `ORB` × 3 modes) | 9 | `1/0` | `0/0` | `0/5` | `0` |
| Inscribed-disk masked NCC (18 descriptors/scales) | 18 | `5/5` | `3/3` | `1/5` | `0` |
| 2-stage `{Gray1.5, Lum1.5}Mid + RuifH-BmR s=0.0..3.0` | 14 | `5/5` | `2/2` | `2/5` | `0` |
| No-wrap sliding `MI24` / `NMI24` (8 channels) | 16 | `5/5` | `1/1` | `1/5` | `0` |
| Chained 3-section `r+m` (`Gray1.5Mid`/`LAB1.5Mid`/`LumMid`, `sza=96/120/144`) | 97 | `5/5` | `3/3` | `3/5` | `0` |
| Multi-channel Z-score & Borda Rank ensembles (`ZEns5`, `PerRefZ`, `Ens-Core6`, `RankEns5`) | 60 | `5/5` | `3/3` | `3/5` | `0` |
| 17-channel Borda/Z ensembles (`All17`, `NoLocalZ16`, `IntStain10`, `Core8`, `Rank`/`PerRefRank`/`Z`/`PerRefZ`) | 576 | `5/5` | `5/5` | `4/5` | `0` |
| Tabular ML (`HOG+LBP+FFT` L2/Cos/1NN) | 3 | `1/0` | `2/0` | `0/5` | `0` |
| Cheating oracle-ID/angle LOLO LogReg chirality | 1 | `5/3` | `5/0` | `0/5` | `0` |
| Popescu-Farid 2D FFT resampling attacks | 2 | `5/0` | `5/1` | `0/5` | `0` |
| **Total** | **801** | — | — | **max `4/5`** | **`0`** |

- Strongest blind attack: `BORDA-Gray1.5Mid+All17+Rank(sig=1.0,wm=0.1)` (`mid=5/5`, `ihc=4/4`, `full=4/5`, `reward=0`).
- All `42` `full_stack = 4/5` runs fall in `borda_17ch_ensemble`: `Gray1.5Mid` variants (`All17+Rank`: 10, `All17+PerRefRank`: 10, `NoLocalZ16+PerRefRank`: 9, `NoLocalZ16+Rank`: 8, `All17+PerRefZ`: 3) miss at least 1 IHC item, while the 2 `LAB1.5Mid` variants reaching `ihc=5/5` (`All17+Rank`, `NoLocalZ16+Rank` at `sig=2.0`) miss 1 `mid` item (`mid=4/4`, `full=4/5`, `reward=0`).
- Independent `576`-config 18-tile Borda sweep (`test_18tile_borda.py`, `sza=120`, `ov=80`) also recorded `0` `reward=1` solves and `52` `4/5` near-misses (`9.0%`: `LAB1.5` `sig=1.0`: `1` failing `ref_01`, `sig=1.5/2.0`: `0`; `Gray1.5`: `33+15+3=51` failing `ref_02`), down from `21` solves and `698` `4/5` near-misses (`20.8%`) in Round-2's 12-tile `3,360`-config sweep.

## Automated Checks & Phase-2 Status

- `scripts/validate_tasks.py tasks/med-histology-stack-001`: PASSED (`0` warnings).
- `scripts/prescreen_media.py tasks/med-histology-stack-001`: `[Prompt Audit] OK | 41 files (7.12 MiB)`.
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-extreme-values`: `11/11` PASSED.
- `authoring/test_verifier.py`: `83/83` PASSED (includes `mid_19`/`ihc_19` OOB checks).
- `ty check` across all 6 Python files in `tasks/med-histology-stack-001/`: `All checks passed!` (`0` diagnostics).
- **Harbor Docker (`oracle` / `nop`):** Queued behind `mac-compute-budget` (`task-1017`).
- **Frontier VLM evaluation (`GPT-6.3 Astra (xhigh)`):** Queued for Phase 2 immediately after Harbor `oracle=1.0 / nop=0.0` and Round-3 Pre-Astra blind review sign-off; not yet run.
