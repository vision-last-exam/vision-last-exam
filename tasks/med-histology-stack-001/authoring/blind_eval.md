# Blind Evaluation & Verification Report: `med-histology-stack-001`

## Design Summary

- **Task schema:** 3-section cross-stain serial histopathology sub-field matching and `O(2)` pose decoding on real human prostate cryosections from the CC0-1.0 MIIT test dataset (Wess et al., *GigaScience* 2025, `10.1093/gigascience/giaf035`, `10.5281/zenodo.14931377`).
- **Assets (`21` lossless RGB PNGs, `4,520,344` bytes / `4.31 MiB`, uniform `1.25 um/px`):**
  - `ref/ref_01.png`–`ref_05.png` (`384x384 px`, `480x480 um`, Sec 6 magenta-pink HES, `z = 0 um`).
  - `mid/mid_01.png`–`mid_08.png` (`256x256 px`, `320x320 um`, Sec 8 golden-saffron HES variant, `z = +20 um`): 5 true off-center targets + 3 matched-pair distractors (`Pt-35`, `Pt-71`, `Pt-15`).
  - `ihc/ihc_01.png`–`ihc_08.png` (`256x256 px`, `320x320 um`, Sec 10 hematoxylin-counterstained IHC, `z = +40 um`): 5 true off-center targets + 3 matched-pair distractors from the **same** 3 withheld regions (`Pt-35`, `Pt-71`, `Pt-15`).
- **Target regions:** `Pt-98`, `Pt-39`, `Pt-54`, `Pt-116`, and `Pt-5` (fixed `+140/-30 um` Sec 6 anchor offset excluding a bottom-left micro-slit and widening `Pt-116` clearance to `582 px`).
- **Geometric guarantees (`authoring/selection_manifest.json`, `authoring/registration_audit.json`):**
  - `100.0%` tissue-mask containment across all 21 crops; `0.00%` polygon pixel overlap within every section (`Sec 6`, `Sec 8`, `Sec 10`).
  - Synthetic off-center shift `30–50 um` radially; max total per-axis offset including MIIT LOO residual `49.31 um` (`39.44 px` in `ref_XX`, strictly inside the `80 um` half-margin and the prompt bound `<= 78 um / <= 62 px`).
  - Synthetic `mid`–`ihc` separation `45–90 um` (max `79.31 um`; max `91.59 um` incl. LOO residual).
  - Global rigid fits vs whole-slide 8x image registration: `Sec 8->6 = -2.28 deg` (`0.22 deg` diff), `Sec 10->6 = -29.53 deg` (`0.53 deg` diff). Max LOO landmark residual `28.92 px`; validated angular error bound `2.00 deg` -> `+-25.0 deg` tolerance gives **`12.50x` safety margin** (accounting for real local `Sec 10` shear up to `1.1059` and `~14.5–20 deg` elastic twist on `Pt-116`/`Pt-5`).
  - Random-guess pass probability: **`5.776e-20`** (`P(8, 5) * 2^5 * 7.2^5` per level, squared).
  - Uniform `1.25x` `INTER_AREA` downsampling + `sigma=0.45` Gaussian pre-blur suppresses resampling lattice peaks (`max_popescu_farid_offaxis_z = 12.08`; oracle-ID `mod90` mean error `15.20 deg` vs `11.25 deg` uniform random). All 21 PNGs contain strictly `{IHDR, IDAT, IEND}` chunks.

## 36-Setting Mirror-Disambiguation Audit (`authoring/mirror_uniqueness_audit.py`)

Directly addresses the PR #557 rejection criterion (where `ihc_ref` had `>= 27/36` opposite-mirror wins on 3/5 fields). On the 5 delivered GT pairs across **6 channels** (`GrayInv`, `LAB-L`, `LumenSoft`, `InvRed`, `RuifH-InvR`, `GradMag`) × **3 untruncated `(0,0)`-kernel Gaussian scales** (`0.5, 1.5, 3.0`) × **2 metrics** (`MaskedNCC` inscribed-disk 72-angle full-slide + `NMI24` percentile-robust 72-angle `step=2` no-wrap sliding disk), comparing best valid true-chirality score (`|theta - gt| <= 25 deg`) against unconstrained opposite-mirror max over all `0–360 deg` and all valid translations inside `ref`:

| Field (Landmark) | `mid_ref` opp wins (`NCC+NMI`) | `mid_ref` mean margin | `ihc_ref` opp wins (`NCC+NMI`) | `ihc_ref` mean margin | `ihc<-mid` (18 NCC) | `joint_3sec` (36 sum) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `ref_01` (`Pt-98`) | `10/36` (`3+7`) | `+0.0509` | `6/36` (`2+4`) | `+0.0456` | `7/18` | `6/36` |
| `ref_02` (`Pt-39`) | `11/36` (`4+7`) | `+0.0466` | `8/36` (`3+5`) | `+0.0323` | `9/18` | `7/36` |
| `ref_03` (`Pt-54`) | `12/36` (`8+4`) | `+0.0458` | `10/36` (`3+7`) | `+0.0320` | `8/18` | `7/36` |
| `ref_04` (`Pt-116`) | `15/36` (`9+6`) | `+0.0238` | `24/36` (`14+10`) | `-0.0210` | `3/18` | `17/36` |
| `ref_05` (`Pt-5`+off) | `24/36` (`9+15`) | `-0.0074` | `18/36` (`7+11`) | `+0.0088` | `18/18` | `22/36` |
| **Mean / Max** | **`14.4/36` (max `24`)** | `+0.0319` | **`13.2/36` (max `24`)** | `+0.0195` | **`9.0/18`** | **`11.8/36` (max `22`)** |

- **`0 / 5` fields `>= 25/36`** on `mid_ref`, `ihc_ref`, and `joint_3sec` (compared to closed PR #557 v3's `ihc_ref = 14, 28, 29, 25, 30 / 36`, mean `25.2/36`, `3/5 >= 27/36`).

## Reproducible Classical CV, Hybrid, ML & FFT Red-Team Suite (`authoring/classical_cv_baselines.py`)

All **77** reproducible attacks in `authoring/classical_cv_results.json` use proper untruncated `cv2.GaussianBlur(..., (0, 0), sigma)` kernels and rectangular `5x8` Hungarian assignment:

| Attack Family | Count | Best `mid` (p/j) | Best `ihc` (p/j) | Best `full_stack` | Solved (`reward=1`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Zero-image (order, byte-size, entropy, rand-2000) | 5 | `2/0` | `2/0` | `0/5` | `0` |
| Keypoint (`SIFT`, `RootSIFT`, `ORB` × 3 modes) | 9 | `3/0` | `2/0` | `0/5` | `0` |
| Inscribed-disk masked NCC (18 descriptors/scales) | 18 | `5/5` | `4/4` | `2/5` | `0` |
| 2-stage `{Gray1.5, Lum1.5}Mid + RuifH-BmR s=0.0..3.0` | 14 | `5/5` | `3/3` | `3/5` | `0` |
| No-wrap sliding `MI24` / `NMI24` (8 channels) | 16 | `4/4` | `3/2` | `0/5` | `0` |
| Chained 3-section `LumMid + r+m` (`MI/NMI/NCC`) | 9 | `4/4` | `5/4` | `4/5` | `0` |
| Tabular ML (`HOG+LBP+FFT` + cheating LOLO-LR) | 4 | `5/3` (LOLO) | `5/1` (LOLO) | `0/5` | `0` |
| Popescu-Farid 2D FFT resampling attacks | 2 | `5/0` (oracle) | `5/1` (oracle) | `0/5` | `0` |
| **Total** | **77** | — | — | **max `4/5`** | **`0`** |

- Strongest blind attack: `FUSED-LumMid+LAB-L-s1.5-NCC(r+m)` (`mid=4/4`, `ihc=5/4`, `full=4/5`, `reward=0`).
- Adding 3 matched-pair distractors (`Pt-35`, `Pt-71`, `Pt-15`) breaks the exact 2-stage `GrayInv-s1.5(mid) + RuifH-BmR-s1.5(ihc)` pipeline down to `3/5` (`Pt-35` and `Pt-71` steal `ref_03` and `ref_04`).

## Automated Checks & Phase-2 Status

- `scripts/validate_tasks.py tasks/med-histology-stack-001`: PASSED (`0` warnings).
- `scripts/prescreen_media.py tasks/med-histology-stack-001`: `[Prompt Audit] OK | 21 files (4.31 MiB)`.
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-extreme-values`: `11/11` PASSED.
- `authoring/test_verifier.py`: `83/83` PASSED (includes distractor-pool & `mid_09`/`ihc_09` OOB checks).
- `ty check`: `0` diagnostics on `tests/evaluate.py`, `authoring/test_verifier.py`, and `authoring/render_overlay_check.py` (12 minor `object`/OpenCV stub annotations in `authoring/{build_dataset,mirror_uniqueness_audit,classical_cv_baselines}.py`).
- **Frontier VLM evaluation (`GPT-6.3 Astra (xhigh)`):** Queued for Phase 2 after Pre-Astra blind review sign-off; not yet run.
