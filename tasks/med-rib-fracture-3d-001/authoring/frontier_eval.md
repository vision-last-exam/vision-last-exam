# Frontier Model & Anti-Shortcut Evaluation — `med-rib-fracture-3d-001` (v6)

## Task Configuration & Provenance
- **Source**: Four thin-slice trauma thoracic CT volumes (`120 x 512 x 512` bone-windowed `W=1800 HU, L=400 HU` silent H.264 MP4s, `10.43 MiB` total) derived from the `MICCAI RibFrac2020` benchmark (`CC BY-NC 4.0`):
  - `scan_a`: `RibFrac496` (`z=[15..134]`, `3` scattered posterior-lateral fractures `[codes 2, 1, 3]`, min pairwise 3D spacing `49.02 mm`)
  - `scan_b`: `RibFrac185` (`z=[115..234]`, `2` bilateral opposite-chest pure inner-cortex buckle fractures `[codes 3, 3]`, pairwise 3D spacing `163.74 mm`)
  - `scan_c`: `RibFrac439` (`z=[42..161]`, `0` fractures — negative trauma control)
  - `scan_d`: `RibFrac11` (`z=[154..273]`, `2` widely separated right anterior buckle/nondisplaced fractures `[codes 3, 2]`, pairwise 3D spacing `75.66 mm`)
- **Clinical Hygiene & GT Audit**: All `7` ground-truth fractures are verified compact single-component (`ncc = 1`, `z_span <= 22` slices) radiologist-confirmed cortical fractures with zero unclear/code-4 masks, zero boundary-clipped fractures (`>= 5`-slice margin), and zero surgical plates/wires/metallic hardware (visually verified in `authoring/scan_{a,b,c,d}_coronal_mip.jpg` and `authoring/triplanar_gt_audit.jpg`).
- **Verification**: Exact per-scan count match (`0` FP, `0` FN; including `0` on `scan_c`) plus 1-to-1 physical 3D Euclidean matching within `<= 8.0 mm` across all `4 / 4` scans (`reward = 1` iff `4 / 4` pass).

## Quantitative Results Summary

| Evaluator / Baseline | Environment & Tools | Reward | Scans Passed | True Positives | False Positives | False Negatives | Notes |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Oracle (`solution/solve.sh`)** | Local verifier | `1` | `4 / 4` | `7 / 7` | `0` | `0` | Exact verification pass |
| **Nop (no answer)** | Local verifier | `0` | `0 / 4` | `0 / 7` | `0` | `7` | Clean `reward = 0` |
| **Classical 3D Bone-ZGrad (`p99.85..p99.96`)** | 3D axial bone z-gradient peaks outside spine | `0` | `0 / 4` | `1 / 7` (`14.3%`) | `14–15` | `6` | Fails all 4 scans (`authoring/classical_cv_baseline.json`) |
| **GPT-6.3 Astra (`xhigh`)** | Strictly airgapped (`web_search=disabled`, zero network), full 3D rib centerline unrolling + density profiling (`21m17s`, `316,937` tok) | **`0`** | **`2 / 4`** | **`4 / 7` (`57.1%`)** | **`2`** | **`3`** | Failed `scan_a` (`1/3 TP, 2 FN`) and `scan_b` (`1/2 TP, 2 FP, 1 FN`); `F1 = 61.5%` |
| **Gemini Neon (`XHigh`)** | Strictly airgapped (`web_search=disabled`), cylindrical rib-shell unfolding + 1,540 zoomed axial crops + orthogonal MPRs | **`0`** | **`1 / 4`** | **`2 / 7` (`28.6%`)** | **`0`** | **`5`** | Failed ALL 3 positive scans (`scan_a` `1/3`, `scan_b` `0/2`, `scan_d` `1/2`); `F1 = 44.4%` |
| **Blinded 3-Distractor Local Triplanar Control (`GPT-6.3 Astra xhigh`)** | 7 blinded 4AFC trials (`1` true GT fracture vs `3` same-scan intact rib distractors in static AX/COR/SAG triplanars) | — | — | **`6 / 7` (`85.7%`)** | `1` | `1` | `2/2 (100%)` on `scan_b` (`RibFrac185`), `2/2 (100%)` on `scan_d`, `2/3` on `scan_a` (`authoring/local_control_report.json`) |

## Per-Scan Frontier Failure Breakdown

| Scan | Volume | GT Count | Astra (`xhigh`) | Neon (`XHigh`) |
| :---: | :--- | :---: | :--- | :--- |
| `scan_a` | `RibFrac496` (posterior scattered `[2,1,3]`) | `3` | **FAIL** (`1/3 TP, 0 FP, 2 FN` — hit `#2` `0.84 mm`, missed `#1` & `#3`) | **FAIL** (`1/3 TP, 0 FP, 2 FN` — hit `#2` `1.79 mm`, missed `#1` & `#3`) |
| `scan_b` | `RibFrac185` (bilateral buckles `[3,3]`) | `2` | **FAIL** (`1/2 TP, 2 FP, 1 FN` — hit `#1` `1.29 mm`, missed opposite `#2`, plus 2 costal-cartilage FPs) | **FAIL** (`0/2 TP, 0 FP, 2 FN` — missed both bilateral buckles and called scan negative) |
| `scan_c` | `RibFrac439` (negative control) | `0` | PASS (`0/0`) | PASS (`0/0`) |
| `scan_d` | `RibFrac11` (anterior buckles `[3,2]`) | `2` | PASS (`2/2`, `0.66 mm` & `2.13 mm`) | **FAIL** (`1/2 TP, 0 FP, 1 FN` — hit `#1` `3.47 mm`, missed `#2`) |

## Key Diagnostic Takeaway (Local Recognizability vs. 3D Volumetric Micro-Perception)
1. **Direct Local-vs-Global Gap**: Both `scan_a #1` (`RibFrac496` posterior nondisplaced break) and `scan_b #2` (`RibFrac185` left anterior-lateral cortical buckle) were **missed in full-volume 3D search by Astra (and Neon)** despite `316k` tokens and full 3D rib centerline unrolling — yet **BOTH passed at `100%` in the blinded 4AFC local triplanar control** (`trial_01` PASS, `trial_05` PASS; `6/7 = 85.7%` overall even without interactive z-scrolling). Likewise, `scan_b #1` and `scan_d #2` were missed by Neon in full-volume search despite passing at `100%` locally (`trial_04`, `trial_07`).
2. **Clinical FP Audit**: Both false positives emitted by Astra on `scan_b` (`slice=8.5, x=112.6, y=212.5` and `slice=33.3, x=122.5, y=192.3`) were triplanar-audited and confirmed to be normal partially calcified anterior costochondral junctions (explicitly excluded by `instruction.md`).
3. **Archived Verbatim Evidence**: Exact predictions and verifier reports are archived in `authoring/eval_astra_answer.json`, `authoring/eval_astra_report.json`, `authoring/eval_neon_answer.json`, `authoring/eval_neon_report.json`, `authoring/local_control_report.json`, `authoring/classical_cv_baseline.json`, `authoring/triplanar_gt_audit.jpg`, and `authoring/scan_{a,b,c,d}_coronal_mip.jpg`.
