# Provenance & Scientific Audit — `vle/med-brightfield-sperm-motility-001`

## 1. Upstream Dataset & License
- **Dataset**: *HSMV: A Dataset of Human Sperm Microscopy Videos* (`sys-opt` brightfield optical microscopy modality)
- **Repository**: `https://huggingface.co/datasets/DFL-KamLab/HSMV_A-Dataset-of-Human-Sperm-Microscopy-Videos`
- **Dataset DOI**: `10.57967/hf/11092`
- **Peer-Reviewed Paper**: Sivri, A., Choi, J., Bopp, J., Anouna, A., VerMilyea, M., Alkhoury, G., Hocaoglu, O. O., Kam, M., & Alkhoury, L. (2026). *A Dataset of Human Sperm Microscopy Videos for Detection, Tracking, and Motility Parameter Analysis*. Scientific Data. DOI: `10.1038/s41597-026-08776-x`
- **License**: **CC-BY-4.0** (`https://creativecommons.org/licenses/by/4.0/`)
- **Acquisition Hardware**: Swift M10DB-MP optical microscope + Fujifilm X-T10 camera, transmitted brightfield optical path, `200×` magnification, `1321 × 1080` native capture at `59.94 fps`, unwashed clinical donor semen specimens collected under IRB-approved informed-consent protocols.

## 2. Clip Selection & Anti-Shortcut Design
Of the 20 manually annotated `sys-opt` brightfield recordings:
- Excluded dim-lamp (`p50 < 40`: `HC013, HC019, HC023, HC024`), green-cast (`|R-G| > 2`: `HC002, HC003`), and ultra-sparse (`< 15` sperm: `HC006, HC008, HC009`) runs.
- Selected **9 optically matched neutral-gray brightfield recordings** (`p50 ∈ [46.7, 59.0]`, `|R-G| <= 0.3`, converted cleanly to luminance grayscale to remove residual chroma noise) with deliberate **decoupling between specimen density, motile count, immotile burden, and motility percentage**:
  - `CAL_01` (`HC004/run-038`): low density (`24.3`), moderate motility (`30.2%`)
  - `CAL_02` (`HC017/run-048`): high density (`75.2`), high motility (`78.7%`)
  - `TEST_01` (`HC018/run-045`): `Mot = 46.6%`, `Tot = 69.4`, `Imm = 37.1`
  - `TEST_02` (`HC010/run-049`): `Mot = 84.2%`, `Tot = 145.6`, `Imm = 23.0`
  - `TEST_03` (`HC020/run-043`): `Mot = 0.0%` (total asthenozoospermia), `Tot = 29.0`, `Imm = 29.0`
  - `TEST_04` (`HC021/run-045`): `Mot = 79.6%`, `Tot = 88.4`, `Imm = 18.0`
  - `TEST_05` (`HC007/run-041`): `Mot = 19.0%`, `Tot = 115.6`, `Imm = 93.6` (**highest immotile burden**)
  - `TEST_06` (`HC005/run-041`): `Mot = 34.6%`, `Tot = 90.7`, `Imm = 59.3` (nearly identical total count to `TEST_04`, yet `-45 pp` lower motility)
  - `TEST_07` (`HC016/run-072`): `Mot = 24.9%`, `Tot = 28.0`, `Imm = 21.0` (3.1× fewer motile sperm than `TEST_05`, yet higher motility %)

## 3. Ground Truth Derivation (Zero Fabrication / Zero Visual Fitting)
Every target value in `tests/gt.json` is computed deterministically by `authoring/build_task.py` directly from the upstream dataset's official manually annotated CVAT/Labelbox per-frame bounding-box + persistent track-ID files (`frame-0.txt, frame-2.txt, ..., frame-238.txt`, exact 2× stride matching the encoded 29.97 fps video). Whole-slide technician CSV reports (`sys-opt_technicianMotilityReports.csv`) were audited and not used as single-clip GT because late-run recordings (`run-041..072`) experience real-time slide drying that lowers true clip motility by up to 35 pp relative to initial slide-prep reports.

## 4. Privacy & Asset Hygiene
- **Face policy**: `strict_zero_face` (100% microscopic spermatozoa imagery; visually verified via `authoring/audit_frames.png`).
- **Audio & metadata**: `0` audio streams (`-an`), container metadata stripped (`-map_metadata -1`), silent H.264 MP4 (`<= 25 MiB`).


## 5. Anti-Shortcut Benchmark & Principled Beer-Lambert Solver Verification
Evaluated directly on the final encoded `environment/assets/brightfield_motility.mp4` (`20.06 MiB`, `authoring/asset_verification.json`):
- **Zero-pixel & naive baselines (ALL `reward = 0`)**: placeholder example, calibration-mean guess, 10,000 Monte Carlo random trials (`0 / 10,000`), `mean_gray`, `std_gray`, `p50`, `p95`, `border_mean`, `diff_l1`, `spatial_grad`, `moving_area`, `static_dark_area`, temporal-only `DoG + tracker` (erases 100% of immotile sperm), and naive static dark-blob + tracker (`Mot MAE = 10.00 pp`, `Tot MRE = 67.96%`).
- **Principled Zero-Leakage Beer-Lambert Brightfield Solver (`reward = 1`)**: Beer-Lambert relative absorbance + self-supervised morphological prototype learned automatically from verified moving sperm heads, with a single scalar distance threshold calibrated strictly on `CAL_01` & `CAL_02`:
  - `motility_ascending_order`: **7/7 EXACT** (`TEST_03 < TEST_05 < TEST_07 < TEST_06 < TEST_01 < TEST_04 < TEST_02`)
  - `highest_immotile_clip`: **EXACT** (`TEST_05`)
  - `motility_pct`: **`MAE = 2.30 pp`** (`<= 6.5 pp`, `2.83x` margin), **`Max = 3.82 pp`** (`<= 11.0 pp`, `2.88x` margin)
  - `mean_total_sperm_count`: **`MRE = 12.89%`** (`<= 24.0%`, `1.86x` margin), **`Max = 33.70%`** (`<= 40.0%`)

## 6. Isolated Airgapped Frontier Self-Evaluation (`Gemini Neon (High)`)
Full record saved in `authoring/frontier_self_eval_gemini_4_neon_high.json`.
- **Setup**: Clean airgapped workspace containing ONLY `instruction.md`, `clip_manifest.csv`, and `brightfield_motility.mp4` (`web_search = 0`, `--network none` Docker execution, full Python/NumPy/SciPy/FFmpeg/visual-frame inspection enabled).
- **Runtime**: `62 min` (within the `120 min` budget).
- **Official Verifier Result**: **`reward = 0` (`FAIL`)**
  - `highest_immotile_clip`: **PASS** (`TEST_05`)
  - `mean_total_sperm_count`: **PASS** (`MRE = 7.33%`, `Max = 28.41%`; 6/7 clips within `1.18%–7.40%` — confirming unambiguous physical ground truth and solvability!)
  - `motility_ascending_order`: **FAIL** (predicted `["TEST_03", "TEST_06", "TEST_07", "TEST_05", "TEST_01", "TEST_04", "TEST_02"]` vs GT `["TEST_03", "TEST_05", "TEST_07", "TEST_06", "TEST_01", "TEST_04", "TEST_02"]`)
  - `motility_pct`: **`MAE = 4.62 pp`**, **`Max = 14.30 pp > 11.0 pp` — FAIL** (`TEST_06` predicted `20.34%` vs true `34.64%`, `-14.30 pp` due to coherent-drift over-subtraction on low-contrast slow motile swimmers).
