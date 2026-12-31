# Frontier Model Self-Evaluation & Red-Team Forensic Report — `art-tapestry-reassemble-001`

All evaluations were conducted **strictly airgapped (`web_search = 0`)** in an isolated tool-enabled coding/vision agent harness with Python/Pillow/NumPy execution enabled, using the exact neutral `instruction.md` with **zero time-pressure or acceleration nudges**.

---

## 1. Summary Comparison Across All Baselines & Flagship Models

| Evaluator / Baseline | Asset Version | Runtime | Valid `answer.json` | Official `reward` | Exact `(row,col,rot)` | Exact `(row,col)` | Rotation Acc | Directed SRA |
|---|---|---:|:---:|:---:|---:|---:|---:|---:|
| Oracle (`solution/solve.sh`) | **v2 (final)** | <1 s | Yes | **`1`** | `24/24 (100.0%)` | `24/24 (100.0%)` | `24/24 (100.0%)` | `40/40 (100.0%)` |
| Nop (no answer) | **v2 (final)** | <1 s | No | **`0`** | `0/24 (0.0%)` | `0/24 (0.0%)` | `0/24 (0.0%)` | `0/40 (0.0%)` |
| Blind Text-Only (row-major `rot=0`) | **v2 (final)** | <1 s | Yes | **`0`** | `0/24 (0.0%)` | `0/24 (0.0%)` | `6/24 (25.0%)` | `0/40 (0.0%)` |
| Blind Text-Only (100 random trials) | **v2 (final)** | <1 s | Yes | **`0` (0/100)** | `0.96%` mean | — | `26.08%` mean | `0.17%` mean |
| 6 Classical CV Baselines (best: `blur_shift_lab` + 2-opt) | **v2 (final)** | ~6 s | N/A | **`0`** | `1/24 (4.2%)` | `2/24 (8.3%)` | `29.2%` | `1/40 (2.5%)` |
| Automated Red-Team JPEG Phase Attack | v1 → **v2** | ~9 s | N/A | v1:`1` → **v2:`0`** | v1:`24/24` → **v2:`≤3/24`** | — | — | — |
| **`GPT-6.3 Astra (xhigh)` (fair, unhurried)** | **v2 (final)** | **`4,088 s` (68.1 min)** | **Yes** | **`0`** | **`6/24 (25.0%)`** | **`6/24 (25.0%)`** | **`24/24 (100.0%)`** | **`8/40 (20.0%)`** |
| **`Claude Opus 5.6 (xhigh)` (fair, unhurried)** | v1 (control) | **`5,140 s` (85.7 min)** | **Yes** | **`0`** | **`13/24 (54.2%)`** | **`15/24 (62.5%)`** | **`16/24 (66.7%)`** | **`19/40 (47.5%)`** |

---

## 2. Red-Team Side-Channel Discovery & Mathematical Closure (`§4.1`)

During pre-submission red-team testing on an initial v1 prototype (`1782 -> 1500` non-integer resize, `300×300` cells), `GPT-6.3 Astra (xhigh)` achieved `reward = 1` (`24/24` in `22.7 min`) **without visual motif matching** by exploiting a subtle source-JPEG resampling side-channel (`sym = 1782 / 1500 = 1.188`, yielding unique per-cell `8×8` DCT block phase `step = 11 mod 20` and sub-pixel DCT quantization-comb inversion).

The final **v2 zero-leak asset pipeline** (`authoring/build_and_cv.py`) mathematically closes this and all related side-channels (`I(JPEG_phase; row, col, rot) = 0.000 bits`):
1. Native 1:1 unresized crop aligned to `16×16` MCU boundaries (`x0 = 64, y0 = 80, CELL = 352 = 22×16, SIDE = 1760`, `sym = 1.000`).
2. Museum flat-field illumination calibration on ochre silk ground pixels before cutting (eliminating studio left-to-right softbox gradient: `corr(col, mean_lum)` reduced from `-0.704` to `-0.245`).
3. Pre-cut isotropic JPEG de-blocking (`σ = 0.90 px` Gaussian + `σ = 2.0` isotropic grain) erasing source `8×8` DCT quantization harmonics.
4. Full-period continuous sub-pixel bicubic jitter `(dx, dy) ~ Uniform(-8.0, +8.0)` applied identically to all 25 fragments (including anchor `frag_06`).
5. Verified by `authoring/redteam_jpeg_audit.py`: spectral gain at `1.188/8` dropped from `6.88` (v1) to `2.12` (v2 noise floor); non-zero DCT shift correlation with `(row, col)` = `0.000 / 0.000`; own-JPEG `f=1/8` circular phase coherence = `0.9785` (constant across all 25 files); phase-only Hungarian solver collapsed to `3/24 (12.5%)`.

---

## 3. Fair Unhurried Flagship Failure Attribution (`§2.2`)

### A. `GPT-6.3 Astra (xhigh)` on Final v2 Assets (`reward = 0`, `6/24 = 25.0%` Exact, `68.1 min`)
- **What Astra solved (confirming `§3.1` visual well-posedness)**:
  - With the JPEG phase shortcut eliminated, Astra relied purely on physical tapestry cues: silk warp/weft grain (`grain.py`) plus 3D raised-stitch raking-light micro-shadow polarity (`polar.py`, `shift.py`, `phase.py`), recovering **`24/24 (100.0%)` exact rotations** (zero 180° flips!).
  - Visually reconstructed the **top-left `2×2` anchor neighborhood `[6, 11, 19, 23]` (`4/4` exact)**, the diagonal black paradise-flycatcher tail seam `[4, 12]` at `(3,2)-(3,3)` (`exact`), `frag_16` at `(4,1)` (`exact`), and two shifted true islands (`[8, 18, 21]` myna strip shifted up 4 rows; `[10, 15]` blue bird + white peony shifted from `(2,1..2)` to `(1,3..4)`).
- **Why Astra failed (`18/24` misplaced, `32/40 = 80.0%` broken seams)**:
  - Even with 100% correct fragment orientations (`24/24`), matching 25 uniform-ground ochre embroidery fragments across non-interlocking `28–56 px` eroded gaps creates massive combinatorial ambiguity across deceptive floral/leaf seams; Astra's beam/pose-hypothesis solver collapsed to `6/24 (25.0%)` Exact and `8/40 (20.0%)` Directed SRA.

### B. `Claude Opus 5.6 (xhigh)` Fair Unhurried Control (`reward = 0`, `13/24 = 54.2%` Exact, `85.7 min`)
- **What Opus solved**: Discovered silk warp/weft parity (`24/24 = 100.0%` parity accuracy) and visually reconstructed almost the entire left `5×3` half of the panel (`12/14` non-anchor pieces exact), again confirming genuine visual solvability.
- **Why Opus failed (`11/24` wrong, `21/40 = 52.5%` broken seams)**: On the remaining right two columns, without global gravity cues, Opus assembled two true local islands upside-down (`180°` flips: `8/24 = 33.3%` pure 180° errors) and got trapped in a locally plausible false-positive global layout (`13/24 = 54.2%` Exact, `19/40 = 47.5%` Directed SRA).
- *(Note on v2 Opus run)*: Two unhurried v2 `Claude Opus 5.6 xhigh` runs terminated early (`8 min`, `16 min`) due to upstream Anthropic Usage Policy false positives during session execution; the 16-minute run had already visually verified the v2 top-left `2×2` (`6@0, 11@180, 19@270, 23@90`, `4/4` exact) before mis-locking `(2,1)` as `frag_17@90` (true `(1,2)@0`).
