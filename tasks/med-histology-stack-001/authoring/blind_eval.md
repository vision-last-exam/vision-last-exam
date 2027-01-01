# Blind Evaluation & Verification Report: `med-histology-stack-001`

## Design Summary

- **Task schema:** 3-section cross-stain serial histopathology sub-field matching and `O(2)` pose decoding on real human prostate cryosections from the CC0-1.0 MIIT test dataset (Wess et al., *GigaScience* 2025, `10.1093/gigascience/giaf035`, `10.5281/zenodo.14931377`).
- **Assets (`45` lossless RGB PNGs, `6,036,009` bytes / `5.76 MiB`, uniform `1.25 um/px`, `29.3%` sub-FOV area ratio):**
  - `ref/ref_01.png`–`ref_05.png` (`384x384 px`, `480x480 um`, Sec 6 magenta-pink HES, `z = 0 um`).
  - `mid/mid_01.png`–`mid_20.png` (`208x208 px`, `260x260 um`, Sec 8 golden-saffron HES variant, `z = +20 um`): 5 true off-center targets + 15 bright-lumen-balanced matched-pair distractors (`Pt-71`, `Pt-120`, `Pt-34`, `Pt-114`, `Pt-90`, `Pt-35`, `Pt-84`, `Pt-108`, `D-610-2050`, `D-2120-380`, `D-360-1100`, `D-1240-1980`, `D-680-1580`, `D-1720-380`, `D-1160-1500`).
  - `ihc/ihc_01.png`–`ihc_20.png` (`208x208 px`, `260x260 um`, Sec 10 hematoxylin-counterstained IHC, `z = +40 um`): 5 true off-center targets + 15 matched-pair distractors from the **same** 15 withheld regions (every decoy samples full matched `40–80 um` / `60–135 um` synthetic `mid`–`ihc` offsets with `100.0%` tissue-mask containment and `0.00%` overlap; zero fallback).
- **Structural upgrade from prior `320 um` / `18`-tile revision (`8c692e9`):** Round-3 blind review broke the `320x320 um` (`44.4%` area ratio) 18-tile pool across `25` classical-CV pipelines (`98.3%` of `4/5` near-misses hinged solely on `ref_02`, and `mid` brightness skew enabled top-11 prefiltering). Tightening sub-fields to `260x260 um` (`208x208 px`, `29.3%` area ratio), expanding synthetic offsets (`40–80 um`, `mid`–`ihc` separation `60–135 um`), fixing `cross_sec_chirality_ok`'s proportional pixel scale (`64 -> 52 px` across `6` channels × `3` scales), and replacing 4 dark stroma decoys (`Pt-61`, `D-1450-730`, `Pt-15`, `D-2050-1810`) with 6 clean bright-lumen interior glandular decoys closed all 6 Round-3 break families (`0 / 5,492` in `redteam_v7_45_fast.py`, `0 / 1,401` in `classical_cv_results.json`) while **improving** `§3.1` mirror-uniqueness win rates.
- **Target regions (zero folds, bubbles, tears, or slits):**
  - `ref_01`: `Pt-98` (`16` MIIT neighbors inside `r = 750 px`).
  - `ref_02`: `Pt-39` (`30` MIIT neighbors).
  - `ref_03`: `Pt-54` (`39` MIIT neighbors).
  - `ref_04`: `R-2340-2100` (`Sec 6` interior glandular anchor `(2340, 2100)`, `18` MIIT neighbors).
  - `ref_05`: `R-810-630` (`Sec 6` interior glandular anchor `(810, 630)`, `21` MIIT neighbors).
- **Selection policy:** Target and distractor regions were selected strictly for tissue cleanliness, zero artifacts/folds/slits/borders, lumen-density balance, pairwise disjointness, and `§3.1` anatomical non-symmetry/chirality uniqueness (no reference-solver reverse-filtering). Sub-crop offsets enforce `asym >= 0.45` and an 18-setting proportional-scale `§3.1` cross-section chirality guard (`6` channels × `3` scales `sigma ∈ {0.5, 1.5, 3.0}`, `opp_wins <= 4/18`, mean NCC margin `>= +0.020`).
- **Geometric guarantees (`authoring/selection_manifest.json`, `authoring/registration_audit.json`):**
  - `100.0%` tissue-mask containment across all 45 crops; `0.00%` polygon pixel overlap within every section (`Sec 6`, `Sec 8`, `Sec 10`).
  - Synthetic off-center shift `40–80 um` radially; max total per-axis offset including MIIT LOO residual `78.79 um` (`63.03 px` in `ref_XX`, strictly inside the `110 um` half-margin and prompt bound `<= 108 um / <= 86 px`).
  - Synthetic `mid`–`ihc` separation `60–135 um` (max `90.00 um`; max `90.00 um` incl. LOO residual).
  - Global rigid fits vs whole-slide 8x image registration: `Sec 8->6 = -2.28 deg` (`0.22 deg` diff), `Sec 10->6 = -29.53 deg` (`0.53 deg` diff). Validated angular error bound `2.21 deg` -> `+-25.0 deg` tolerance gives **`11.29x` safety margin** (`R-2340-2100`'s `229.05 px` nearest-neighbor LOO reflects peripheral elastic expansion on `Pt-79`/`Pt-80` in `Sec 10`, `shear = 1.1964`).
  - Random-guess pass probability: **`7.536e-25`** (`P(20, 5) * 2^5 * 7.2^5` per level, squared).
  - Uniform `1.25x` `INTER_AREA` downsampling + `sigma=0.45` Gaussian pre-blur suppresses resampling lattice peaks (`max_popescu_farid_offaxis_z = 9.61`; oracle-ID `mod90` mean error `12.48 deg` vs `11.25 deg` uniform random). All 45 PNGs contain strictly `{IHDR, IDAT, IEND}` chunks with `0` non-filesystem metadata tags (`exiftool`).
- **Zero-image / RGB distribution check on the 20-tile pools (5 true vs 15 decoy):**
  - `mid`: `bytes sym_AUC = 0.800`, `entropy sym_AUC = 0.653`, `R = 0.600`, `G = 0.787`, `B = 0.800` (true `mid` `B_mean` ranks `[1, 3, 4, 7, 15]` of `20`; `ByteSize-RankMatch` and `Entropy-RankMatch` score `0/5`).
  - `ihc`: `bytes sym_AUC = 0.760`, `entropy sym_AUC = 0.733`, `R = 0.693`, `G = 0.747`, `B = 0.747` (true `ihc` `B_mean` ranks `[1, 2, 4, 9, 18]` of `20`).

## 36-Setting Mirror-Disambiguation Audit (`authoring/mirror_uniqueness_audit.py`)

Directly addresses the PR #557 rejection criterion (`>= 27/36` opposite-mirror wins on 3/5 fields) at exact proportional sub-FOV resolution (`65x65` vs `120x120` MaskedNCC, `52x52` vs `96x96` NMI24; `208/384 = 0.54167`). Grid: **6 channels** (`GrayInv`, `LAB-L`, `LumenSoft`, `InvRed`, `RuifH-InvR`, `GradMag`) × **3 untruncated `(0,0)`-kernel Gaussian scales** (`0.5, 1.5, 3.0`) × **2 metrics** (`MaskedNCC` inscribed-disk 72-angle full-slide + `NMI24` percentile-robust 72-angle `step=2` no-wrap sliding disk). Also reports alternate `RuifH-BmR` IHC grid and scale-normalized conditional `ihc | (ref + mid)`:

| Field (Region) | `mid_ref` (`NCC+NMI`, `noGrad`, mean) | `ihc_ref` (`NCC+NMI`, `noGrad`, mean) | `ihc_ref` alt `RuifH-BmR` (mean) | `ihc<-mid` (18 NCC) | `ihc \| (r+m)` (18 z-norm) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `ref_01` (`Pt-98`) | `14/36` (`3+11`, `8/30`, `+0.0422`) | `9/36` (`4+5`, `5/30`, `+0.0172`) | `9/36` (`+0.0173`) | `12/18` (`-0.0349`) | `7/18` (`+0.097z`) |
| `ref_02` (`Pt-39`) | `5/36` (`2+3`, `1/30`, `+0.0199`) | `8/36` (`3+5`, `2/30`, `+0.0310`) | `9/36` (`+0.0299`) | `6/18` (`+0.0037`) | `3/18` (`+0.381z`) |
| `ref_03` (`Pt-54`) | `9/36` (`3+6`, `3/30`, `+0.0551`) | `9/36` (`0+9`, `6/30`, `+0.0365`) | `10/36` (`+0.0302`) | `5/18` (`+0.0069`) | `3/18` (`+1.360z`) |
| `ref_04` (`R-2340-2100`) | `17/36` (`3+14`, `11/30`, `+0.0282`) | `15/36` (`3+12`, `9/30`, `+0.0159`) | `15/36` (`+0.0155`) | `7/18` (`-0.0017`) | `10/18` (`-0.013z`) |
| `ref_05` (`R-810-630`) | `12/36` (`3+9`, `7/30`, `+0.0175`) | `6/36` (`3+3`, `0/30`, `+0.0215`) | `6/36` (`+0.0197`) | `3/18` (`+0.1027`) | `3/18` (`+0.916z`) |
| **Mean / Max** | **`11.4/36` (max `17/36`)** | **`9.4/36` (max `15/36`)** | **`9.8/36` (max `15/36`)** | **`6.6/18`** | **`5.2/18` (max `10/18`)** |

- **`0 / 5` fields `>= 18/36`** across `mid_ref` (all 5 strictly positive mean margin `+0.0175` to `+0.0551`), `ihc_ref` (**max `15/36`**, all 5 strictly positive `+0.0159` to `+0.0365`), and `ihc_ref_alt_bmr` (**max `15/36`**, all 5 strictly positive `+0.0155` to `+0.0302`).
- `NCC_noGrad_15` true-orientation win rate: **`98.7%` (`74/75`)** on `mid_ref`, **`96.0%` (`72/75`)** on `ihc_ref`, and **`94.7%` (`71/75`)** on `ihc_ref_alt_bmr`.
- `ihc | (r+m)` improved markedly (`ref_04` moved from `-0.146z` to `-0.013z`; `ihc<-mid` mean dropped from `14.0/18` to `6.6/18`).

## Reproducible Classical CV, Hybrid, Ensemble, ML & FFT Red-Team Suite (`authoring/classical_cv_baselines.py`)

All **1,401** reproducible attacks in `authoring/classical_cv_results.json` use batched-FFT exact inscribed-disk masked NCC (`ch=1`), untruncated `cv2.GaussianBlur(..., (0, 0), sigma)` kernels, rectangular `5x20` Hungarian assignment, Stage-1 solvers `{Gray1.5Mid, LAB1.5Mid, All17Mid-Z, All17Mid-Rank, LumMid}`, `MultiScale5 (0.90..1.10x)` (`All17` × `Rank`/`PerRefRank`/`Z`/`PerRefZ`), and `wm ∈ {0.0..0.7}`:

| Attack Family | Count | Best `mid` (p/j) | Best `ihc` (p/j) | Best `full_stack` | Solved (`reward=1`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Zero-image (order, byte-size, entropy, rand-2000) | 5 | `1/0` | `3/0` | `0/5` | `0` |
| Keypoint (`SIFT`, `RootSIFT`, `ORB` × 3 modes) | 9 | `1/0` | `2/0` | `0/5` | `0` |
| Inscribed-disk masked NCC (18 descriptors/scales) | 18 | `4/4` | `4/4` | `1/5` | `0` |
| 2-stage `{Gray1.5, Lum1.5}Mid + RuifH-BmR s=0.0..3.0` | 14 | `4/4` | `4/4` | `3/5` | `0` |
| No-wrap sliding `MI24` / `NMI24` (8 channels) | 16 | `3/3` | `1/1` | `1/5` | `0` |
| Chained 3-section `r+m` (`Gray1.5Mid`/`LAB1.5Mid`/`LumMid`, `sza=96/120/144`) | 97 | `4/4` | `5/5` | `4/5` | `0` |
| Multi-channel Z-score & Borda Rank ensembles (`ZEns5`, `PerRefZ`, `Ens-Core6`, `RankEns5`) | 60 | `4/4` | `5/5` | `4/5` | `0` |
| 17-channel Borda/Z ensembles (`{Gray, LAB, All17-Z, All17-Rank}Mid` + `MS5`, `All17`/`NoLocalZ16`/`IntStain10`/`Core8`) | 1,176 | `4/4` | `5/5` | `4/5` | `0` |
| Tabular ML (`HOG+LBP+FFT` L2/Cos/1NN) | 3 | `1/0` | `2/0` | `0/5` | `0` |
| Cheating oracle-ID/angle LOLO LogReg chirality | 1 | `5/2` | `5/0` | `0/5` | `0` |
| Popescu-Farid 2D FFT resampling attacks | 2 | `5/0` | `5/0` | `0/5` | `0` |
| **Total** | **1,401** | — | — | **max `4/5`** | **`0`** |

- Strongest blind attack: `FUSED-Gray1.5Mid+RuifH-InvR-s1.5(sza=120,wm=0.3)` (`mid=4/4`, `ihc=5/5`, `full=4/5`, `reward=0`). Every `MS5-Gray1.5Mid+All17` variant capped at `full <= 3/5` (`reward = 0`).
- Extended external Round-3-killer suite (`redteam_v7_45_fast.py`, **5,492** evaluations including `All17Mid-{Z,Rank}`, `MultiScale5 (0.90..1.10x)` on both Stage-1 and Stage-2, `ov={64, 104}`, `sza={108, 120}`, `PSRWeightedRank`, `PerRefPow4Rank`, and blind `PrefMid[B, K=8..14]` / `PrefIhc[B, K=8..14]` prefilter exploits) recorded **`0 / 5,492` `reward=1` solves** and only **`4` `4/5` near-misses (`0.07%`)**, with Stage-1 `mid` solvers missing `ref_04` (`Gray1.5Mid`/`LAB1.5Mid`/`All17Mid-Z`: `4/4`, `Lumen1.5Mid`: `4/3`, `All17Mid-Rank`: `3/3`, `MS5-Gray1.5Mid`: `3/5`) and every `4/5` pure 1-stage `IHC` (`wm=0`) ensemble missing `ref_05`.

## Automated Checks & Phase-2 Status

- `scripts/validate_tasks.py tasks/med-histology-stack-001`: PASSED (`0` warnings).
- `scripts/prescreen_media.py tasks/med-histology-stack-001`: `[Prompt Audit] OK | 45 files (5.76 MiB)`.
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-extreme-values`: `11/11` PASSED.
- `authoring/test_verifier.py`: `83/83` PASSED (includes `mid_21`/`ihc_21` OOB checks).
- `ty check --python /Volumes/SSD/tmp/vle_task5/venv/bin/python tasks/med-histology-stack-001/`: `All checks passed!` (`0` diagnostics).
- PNG chunks: `45/45` strictly `{IHDR, IDAT, IEND}`; `exiftool`: `0` non-filesystem metadata tags.
- **Harbor Docker (`oracle` / `nop`):** PASSED — `ORACLE=1` (15s), `NOP=0` (12s), `0` exceptions.
- **Frontier VLM evaluation (`GPT-6.3 Astra`, `xhigh`, airgapped Harbor `codex` harness, `web_search = 0`, `authoring/` excluded, 1-run stop-loss):**
  - **Outcome:** `reward = 0` (`valid = true`, verifier `error = null`; agent hit `AgentTimeoutError` at the `5400s` wall-clock cap while still refining a valid `/workspace/answer.json` it wrote at line `1318` and updated at line `1589` of `1606` `codex.txt` events).
  - **Per-item breakdown:** `mid_pair = 3/5 (60.0%)`, `mid_joint = 3/5 (60.0%)` (correct chirality and `0.4–2.7 deg` angular error on 3 of 5 intermediate regions; missed 2 of 5), `ihc_pair = 0/5 (0.0%)`, `ihc_joint = 0/5 (0.0%)`, `full_stack = 0/5 (0.0%)`.
  - **Compute & strategy:** `122` shell/Python commands, `83` rendered visual overlay images, `36,908,853` input tokens (`36,660,731` cached), `90,776` output tokens, `$20.28` USD. Zero harness, permission, network, or schema errors; genuine cross-stain visual/correspondence failure on the tightened `260 um` 20-tile pools.
- **Round-4 Pre-Astra Blind Review:** `PRE_ASTRA_VERDICT: [READY_FOR_ASTRA]` (`0 / 7,241` combined classical-CV, `MS5`, ensemble, reverse `ref->ihc->mid` [max `3/5`, `0` near-misses], `20x20`, and prefilter solves; independent 36-setting mirror audit `MAX_ABS_DIFF = 0.000000`).
