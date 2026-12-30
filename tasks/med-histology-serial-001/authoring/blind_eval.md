# Self-Evaluation & Anti-Shortcut Audit: `med-histology-serial-001`

## 1. Task Summary & Solvability Reason

- **Task ID:** `med-histology-serial-001`
- **Domain / Capability:** `D02 Clinical Medicine` / `I. Micro-Perception`
- **Modality & Assets:** 10 lossless `368 x 368` RGB PNG interior human prostate cryosection micro-fields (`2.28 MiB` total, strictly `{IHDR, IDAT, IEND}` chunks): 5 reference **HES** (Hematoxylin-Eosin-Saffron, Section 6) fields and 5 shuffled, independently rotated and optionally mirror-flipped **IHC** (hematoxylin-counterstained Immunohistochemistry, Section 10) fields cut **`40 um` deeper (`4` serial `10 um` cryosections)** from the same surgical tissue block.
- **Ground Truth Provenance & Selection Neutrality:** Derived exclusively from the published, CC0-1.0 licensed **MIIT** test dataset (Wess et al., *GigaScience* 2025, `10.1093/gigascience/giaf035`; Zenodo `10.5281/zenodo.14931377`), using expert-annotated cross-section anatomical landmarks (`06.csv` and `10.csv`) and published `tissue_mask.tif` masks. The 5 anatomical landmarks (`Pt-106`, `Pt-38`, `Pt-5`, `Pt-90`, `Pt-112`) were selected purely on geometric and histological quality criteria—`100.0%` containment inside `tissue_mask.tif`, zero fold/tear artifacts, asymmetric multi-gland architecture, and strictly disjoint spacing (`min pairwise center distance = 648.12 px` in Section 6 and `615.66 px` in Section 10; `612.35 px` after the `7-14 px` per-axis framing shifts, strictly exceeding the worst-case rotated diameter `2 * R_max = 565.69 px` for `0.0%` pixel overlap)—with zero reverse-filtering by classical-CV or frontier-model errors. An offline verification renderer (`authoring/render_overlay_check.py`) reproduces all 5 GT overlays alongside wrong-chirality controls directly from `environment/assets/` and `tests/gt.json`.
- **Random-Guess Baseline:** `1 / (5! * 2^5 * (360 / 60)^5) = 1 / 29,859,840 = 3.35e-8` (`<< 1e-6`).

### Solvability Reason

1. **Information source:** The decisive cue resides in the asymmetric multi-glandular prostatic cytoarchitecture shared across `40 um` (`4` serial slices) between `/workspace/hes/hes_01.png`–`hes_05.png` (magenta-pink eosinophilic stroma, dark-violet hematoxylin epithelial rings, bright white glandular lumens) and `/workspace/ihc/ihc_01.png`–`ihc_05.png` (faint pale-blue epithelial nuclear silhouettes delineating the same acinar walls against a nearly unstained white stroma and lumen background).
2. **Extraction & derivation:** Because IHC renders both fibromuscular stroma and lumens pale white while HES stains stroma intensely pink, a solver must visually trace the continuous epithelial nuclear bands and acinar-wall branching geometry (distinguishing empty stromal corridors from epithelial-lined lumens), match each asymmetric multi-gland constellation across all `5 x 5` candidate pairs under `O(2)` Euclidean transforms (testing both unmirrored and horizontally mirrored orientations across `0-360 deg` with `<= 16 px` shift), and read off the canonical alignment angle `ccw_deg` via the exact two-step recipe (`ImageOps.mirror` if `"flipped"`, then counter-clockwise rotation `Image.rotate(ccw_deg)`).
3. **Uniqueness & tolerance:** Each of the 5 strictly disjoint interior fields contains a distinct, chiral constellation of branching glands and stromal wedges whose 1-to-1 bijection, handedness (`det > 0` vs `det < 0`), and upright angle are uniquely determined upon visual overlay; the global-vs-local rotational distortion between Section 6 and Section 10 measured from surrounding MIIT expert landmarks is `<= 7.82 deg` across all 5 fields (and `< 3 deg` relative to the local rigid landmark frame used for ground truth), giving a `> 10x` margin inside the `+-30.0 deg` circular pass tolerance.

---

## 2. Frontier Model Self-Evaluation (Airgapped Harbor Docker)

| Setting | Value |
| :--- | :--- |
| **Model** | `GPT-6.3 Astra` (`reasoning_effort = xhigh`) |
| **Execution Harness** | Harbor 1.4 Docker (`codex` CLI, `authoring/` excluded) |
| **Airgapped / Web Search** | Strictly airgapped (`disable_web_search = true`, `web_search_calls = 0`) |
| **Runtime** | `44.27 min` agent elapsed (`45m 29s` total job), `110` steps (`54` bash exec, `15` image views) |
| **Exception / Validity** | `exception = null`, `valid_submission = true` |
| **Harbor Oracle / Nop** | `oracle = 1.0` (`0` exceptions), `nop = 0.0` (`0` exceptions) |
| **Pair Bijection Accuracy** | **`3 / 5` (`60.0%`)** |
| **Pair + Chirality Accuracy** | **`2 / 5` (`40.0%`)** |
| **Joint Exact (`ihc_id` + `chirality` + `ccw_deg <= 30 deg`)** | **`1 / 5` (`20.0%`)** |
| **Final Binary Reward** | **`reward = 0`** |

### Per-Item Failure Breakdown (`GPT-6.3 Astra xhigh`)

| Reference | Landmark | Pred IHC | GT IHC | Pair | Pred Chirality | GT Chirality | Chir | Pred `ccw_deg` | GT `ccw_deg` | Ang Err (`deg`) | Joint |
| :--- | :--- | :--- | :--- | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `hes_01` | `Pt-106` | `ihc_04` | `ihc_03` | FAIL | `unflipped` | `unflipped` | OK | `276.0` | `133.9` | `142.1` | **FAIL** |
| `hes_02` | `Pt-38` | `ihc_05` | `ihc_05` | OK | `unflipped` | `unflipped` | OK | `320.0` | `314.6` | **`5.4`** | **PASS** |
| `hes_03` | `Pt-5` | `ihc_02` | `ihc_02` | OK | `unflipped` | `flipped` | FAIL | `8.0` | `208.0` | `160.0` | **FAIL** |
| `hes_04` | `Pt-90` | `ihc_01` | `ihc_01` | OK | `unflipped` | `unflipped` | OK | `240.0` | `47.0` | `167.0` | **FAIL** |
| `hes_05` | `Pt-112` | `ihc_03` | `ihc_04` | FAIL | `unflipped` | `flipped` | FAIL | `338.0` | `259.4` | `78.6` | **FAIL** |

### Error Analysis

- **Solvability & convention verified:** On `hes_02` (`Pt-38`), `GPT-6.3 Astra xhigh` recovered the exact pairing (`ihc_05`), exact chirality (`unflipped`), and alignment angle to within **`5.4 deg`** (`320.0` vs `314.6`), confirming that the two-step `ccw_deg` convention is unambiguous under airgapped execution.
- **Core perceptual failure mode:** Despite running 54 Python stain-normalization and multiscale rotation scripts alongside 15 visual inspections, the model predicted `"unflipped"` for all 5 pairs (failing both mirror-reflected cases `hes_03 -> ihc_02` and `hes_05 -> ihc_04`), inverted the papillary starburst gland of `hes_04 -> ihc_01` by `167.0 deg`, and swapped `hes_01` and `hes_05`. When HES pink stroma and IHC unstained white stroma break pixel-level NCC peaks across `40 um` of 3D acinar evolution, current frontier multimodal agents fail to visually verify fine-grained epithelial handedness and orientation.

---

## 3. Classical CV, Corrected Stain-Deconvolution, Tabular ML & 0-Image Red-Team Audit

All **50** attacks in `authoring/classical_cv_baselines.py` (exact results in `authoring/classical_cv_results.json`) use verified Beer-Lambert stain deconvolution (`od @ inv(M)`, guarded by `std > 0.05` on HES), reflect-padded rotation windows (`BORDER_REFLECT`, inscribed `tpl_r + max_s <= 45` so zero black corner fill enters the search box), and exact grading by `tests/evaluate.py`. **All 50/50 scored `reward = 0`**:

| Attack Family | Representative Methods Tested | Best Pair | Best Pair+Chir | Best Joint | Reward |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **0-Image Metadata / Order** (5 attacks) | Identity, Reverse-Alternating, PNG Byte-Size Rank Match, Random `O(2)` Best-of-1000 | `3/5` (Rand-1000); `1/5` (FileSize) | `3/5` (Rand-1000); `1/5` (FileSize) | `2/5` (`40%`, Rand-1000); `0/5` (all deterministic) | `0` |
| **Keypoint Descriptors** (6 attacks) | `SIFT` & `ORB` on Gray, CLAHE, and corrected Ruifrok-H / IHC-InvR Nuclei Proxy + Hungarian | `3/5` (`ORB-CLAHE`) | `2/5` (`ORB-CLAHE`) | **`1/5` (`20.0%`)** (`ORB-NucleiProxy`) | `0` |
| **Dense 144-Orient + All-Shift (±26 px)** (21 attacks) | GrayInv, CLAHEInv, LumenSoft, LAB-L, BlueExcess, symmetric `InvRed-vs-InvRed` (`s=1.5, 3.0`), `ODRed-vs-ODRed`, EdgeMag, `8ch-MIND`, `72-Orient MutualInfo` | `3/5` (`LAB-L`) | `2/5` (`LAB-L`, `InvRed`, `ODRed`, `EdgeMag`, `MI`) | **`2/5` (`40.0%`)** (`LAB-L-InvFl`, `MI`); `0/5` (`GrayInv`, `CLAHEInv`, `InvRed`, `ODRed`, `MIND`) | `0` |
| **Corrected Asymmetric Stain Deconv** (14 attacks) | `Ruifrok-H vs IHC-InvR` (`s=1.5, 3.0`), `skimage HED-H vs IHC-InvR`, `Ruifrok-H vs IHC-BmR`, `KMeans3 vs KMeans2`, `OtsuH vs OtsuInvR`, `DoG` | `5/5` (`RuifrokH-InvR-s3.0`) | `2/5` direct (`KMeans`); `4/5` inverted flip (`RuifrokH-InvR-s3.0-InvFl`) | **`1/5` (`20.0%`)** direct (`2/5 = 40%` inverted flip); `0/5` (`HED-H`, `KMeans`, `Otsu`, `DoG`) | `0` |
| **Rotation-Invariant Tabular / FFT ML** (3 attacks) | Radial FFT + corrected Nuclei/Lumen/Gradient L2, Cosine, 1-NN | `1/5` | `1/5` | **`0/5` (`0.0%`)** | `0` |
| **Cheating Oracle-Pair + Angle + LOLO ML** (1 attack) | Given true `ihc_id` & `ccw_deg`, LOLO Logistic Regression on paired features | `5/5` (oracle) | `4/5` | `4/5` (`80.0%`) | `0` |

Note that even when heavily smoothed Beer-Lambert deconvolution (`RuifrokH-vs-IHCInvR-s3.0`) achieves `5/5` pair correspondence via broad nuclear density envelopes, pixel-level NCC still fails on chirality and upright `O(2)` alignment (`1/5 = 20.0%` joint, `2/5 = 40.0%` even under forced flip inversion, `reward = 0`), confirming that `40 um` 3D acinar morphogenesis defeats pixel-level template matching for fine-grained chirality and orientation.

---

## 4. Packaging, Hygiene & Verifier Verification

- `instruction.md` length: `4,579` bytes (`< 5,000`-char AI pre-screen cap, zero truncation).
- `ruff check --select E4,E7,E9,F,B tasks/med-histology-serial-001/`: **0 errors**.
- `ty check` (`tests/evaluate.py`, `authoring/test_verifier.py`, `authoring/classical_cv_baselines.py`, `authoring/render_overlay_check.py`): **0 diagnostics**.
- `python3 scripts/validate_tasks.py tasks/med-histology-serial-001`: **PASSED (0 errors, 0 warnings)**.
- `python3 scripts/prescreen_media.py tasks/med-histology-serial-001`: **Prompt Audit OK** (`10` images, `2.28 MiB`, `example_leak_lines=[]`).
- `scripts/check_verifier_robustness.py`: **11/11 probes PASSED** (including `duplicate_json_key`, `nested_duplicate_json_key`, `nan_constant`, `inf_constant`, `unpaired_surrogate`, `huge_integer`).
- `authoring/test_verifier.py`: **83/83 fuzz & exact-Decimal boundary tests PASSED** (including exact `+-30.0` inclusive pass, `+-30.01` and sub-`1e-16` `163.90000000000000001` fail via `parse_float=Decimal`, `0/360` wraparound, out-of-range `[0, 360)`, `1e309`, `10000`-digit integer, UTF-8 BOM, directory path, NBSP key, boolean rejection, symlink rejection, whitespace-colliding keys, and non-bijection rejection).
- PNG metadata audit: all 10 PNG files strictly contain `{IHDR, IDAT, IEND}` chunks only.
