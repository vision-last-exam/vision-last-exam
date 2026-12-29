# Blind Evaluation & Verification Log — `phys-sungrazer-comets-001`

## 1. Local Static, Verifier, Oracle & Classical-Baseline Verification

| Check | Command / Scope | Result |
| :--- | :--- | :--- |
| Schema & registry validation | `scripts/validate_tasks.py field/tasks/phys-sungrazer-comets-001` | **PASS** (1 task, `0` errors, `0` warnings; `v0.1` registry = 122 frozen tasks) |
| Verifier robustness suite | `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-nan` | **PASS** (`8/8` probes: malformed JSON, `null` root, wrong root type, `NaN`, `Infinity`, `-Infinity`, duplicate top-level & nested keys — all exit `0`, `reward = 0`) |
| Prompt example & leakage audit | `scripts/audit_prompt_examples.py --repo field --task phys-sungrazer-comets-001` | **PASS** (`0` matching examples, `0` periodic series) |
| Verifier regression suite | `authoring/test_verifier_regressions.py` | **PASS** (`17/17`, including `1e350` overflow, `Decimal` boundary precision `15.0` vs `15.0000001`, bool rejection, symlink, >1 MiB payload, whitespace-colliding keys) |
| Nop agent (`missing answer.json`) | `authoring/check.py` | **PASS** (`reward = 0`, `exit 0`) |
| Blind non-ML Oracle (`solution/solve.sh`) | `authoring/check.py` (4-threaded KBMOD 3D velocity shift-and-stack + star registration + split-half & counterfactual null tests, zero GT access) | **PASS** (`reward = 1`, `12/12` clips, `9/9` comets TP, `0` FP, `0` FN, worst endpoint error `11.05 px` on `clip_06`, all other 8 positive clips `1.38–5.12 px`, wall `57 s`) |

### Classical CV Baselines on Final Encoded Clips (`clip_01.mp4` .. `clip_12.mp4`)

Four standard classical moving-object baselines (applied directly to the 12 encoded clips, zero GT access, tuned to detect moving bright objects):

| Classical Baseline | Clips Passed | Positive Comets TP (`9` total) | Reward | Primary Failure Mode |
| :--- | :---: | :---: | :---: | :--- |
| `MOG2 + Hungarian` | `1 / 12` | `0 / 9` | **0** | Swamped by 200–700+ cosmic-ray hits/frame (`>20σ`), drifting star field, and billowing CMEs |
| `Median-BG + Hungarian` | `0 / 12` | `0 / 9` | **0** | Star-field drift (`~0.1–0.3 px/frame` solar roll/orbital parallax) + CME transients create hundreds of false tracks |
| `Spatial-DoG + Hungarian` | `1 / 12` | `0 / 9` | **0** | Single-frame bright cosmic rays (`20–50σ`) overwhelm faint `4–6σ` comets (`clip_06`, `clip_09`) |
| `Median-BG + IoU-SORT` | `1 / 12` | `0 / 9` | **0** | Sub-5 px point-like comets have zero frame-to-frame bounding-box IoU at `2–12 px/frame` |

## 2. Airgapped Multi-Turn Frontier Blind Evaluation (`web_search = 0`)

All runs used the frozen blind bundle (`field/blind/phys-sungrazer-comets-001.zip`, SHA-256 `b71c8d4d49afdd4072249ef0df7577f72fd6df2f06b3b927a0150e49692d8c1a`) in an airgapped Python + image-inspection tool sandbox (`web_search = 0`, `max_turns = 25`, `max_wall = 900 s`).

| Model (Effort) | Airgapped | Reward | Stop Reason | Turns | Wall Time | Total Tokens | Result Breakdown |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `claude-opus-5-5` (`xhigh`) | Yes (`web_search=0`) | **0** | `stop` | `23` | `369.81 s` | `453,761` | **`5 / 12` clips (`2 / 9` comets TP):** Passed `clip_05` (`6.24 px`), `clip_09` (`11.94 px`), and all 3 negatives (`clip_02`, `clip_07`, `clip_11`); **missed 5 comets** (`clip_03`, `clip_06`, `clip_08`, `clip_10`, `clip_12`) and **mislocalized 2 comets** (`clip_01`, `clip_04`) amid cosmic rays, drifting stars, and bright CMEs. |
| `gpt-6.3-astra` (`xhigh`) | Yes (`web_search=0`) | **1** | `stop` | `24` | `538.92 s` | `501,041` | **`12 / 12` clips (`9 / 9` TP, `0` FP, `0` FN, worst anchor error `4.30 px`):** Required 24 turns of iterative velocity-space stacking, star-drift compensation, and visual contact-sheet confirmation across all 12 clips. *(Note: an earlier blind run of `gpt-6.3-astra xhigh` on the identical 12 videos before a minor title edit scored **`0`**, passing `11 / 12` clips and missing the faint `4–6σ` comet `C/2004 V12` in `clip_06`.)* |
| `gemini-helium-xhigh` (`xhigh`) | Yes (`web_search=0`) | **1** | `max_turns` | `25` | `852.77 s` | `1,407,444` | **`12 / 12` clips (`9 / 9` TP, `0` FP, `0` FN, worst anchor error `4.22 px`):** Exhausted the entire 25-turn / 1.41M-token / 14-minute budget before writing the passing submission on the final turn. |

### Difficulty & Solvability Summary
- **Genuine visual/signal-processing bottleneck:** `claude-opus-5-5 (xhigh)` completed cleanly (`stop = "stop"`) with `reward = 0` (`5/12` clips, `2/9` comets), failing directly on separating faint sun-approaching comets from 200–700+ cosmic rays/frame, drifting background stars, and bright coronal mass ejections.
- **Zero ground-truth ambiguity confirmed:** Both passing frontier runs (`gpt-6.3-astra xhigh` worst error `4.30 px`, `gemini-helium-xhigh` worst error `4.22 px`) and our blind non-ML KBMOD oracle (`11.05 px` worst error on `clip_06`, `1.38–5.12 px` on the other 8 positives) independently match NASA JPL Horizons `CENTER=500@-21` spacecraft-centric ephemeris projected via official SOHO LASCO C3 FITS WCS headers well inside the `15.0 px` tolerance, while all 4 classical CV baselines fail completely (`0/9` positive comets).
