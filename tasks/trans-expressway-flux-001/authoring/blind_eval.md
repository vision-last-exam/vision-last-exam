# Blind Evaluation & Provenance Log — `trans-expressway-flux-001`

## 1. Local Static, Verifier, Oracle & Shortcut Checks

- `scripts/validate_tasks.py tasks/trans-expressway-flux-001`: **PASSED** (`0` errors, `0` warnings).
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-nan`: **PASSED** (`8/8` probes — all exit `0`, `reward = 0`).
- `scripts/audit_prompt_examples.py`: **PASSED** (`0` matching examples, `0` periodic series).
- Blind text-only shortcut probe (empty passage lists): **`reward = 0`** (`0/6` clips, `0/43` passages).
- `Nop`: `reward = 0`; Bit-exact non-ML `Oracle` (`solution/solve.sh`): `reward = 1` (`6/6` clips, `43/43` passages TP, `0` FP, `0` FN, `max_dt = [3, 5]` frames, `max_d = 17.7 px <= 40.0 px`).

## 2. Ground Truth Provenance & Tolerance Tightening

- **Authoritative source:** **UA-DETRAC** fixed-overpass traffic surveillance benchmark (`CC-BY-4.0`, pinned HuggingFace mirror [`abhineet123/ua_detrac`](https://huggingface.co/datasets/abhineet123/ua_detrac/tree/72045f434a646e6dc9b04e251a4108705cdfa5bf), `ua_detrac_training_set.zip` -> per-sequence `annotations.csv`).
- **Deterministic derivation from raw vehicle tracks:** In clip order (`hwy_01`..`hwy_06`), the six non-overlapping 220-frame excerpts (`960×540 @ 25 fps`, zero audio, metadata stripped, `strict_zero_face`) correspond to `(MVI, first_source_frame)` = `(41073, 826)`, `(40243, 551)`, `(40244, 501)`, `(40241, 476)`, `(41073, 1126)`, `(41073, 1)`. For each sequence, source frame indices are shifted by `-first_source_frame`, bounding-box midpoints are computed per official `target_id`, and for every track whose centers cross `gate_1` then `gate_2` in the directed order inside `roi_polygon` (with `exit_frame > entry_frame + 3`), crossing times and exit center are linearly interpolated between consecutive bracketing frames and rounded to integer frames / `0.1 px`. An independent continuous-polygon re-implementation reproduced all `43/43` passages exactly. Minimum vehicle-center distance to the internal median-curb polygon edge is `19.594 px`.
- **Tolerance tightening (`65.0 px` -> `40.0 px`):** Reduced exit-center tolerance from `65.0 px` to `40.0 px` (eliminating all 3 joint acceptance-disk overlaps among vehicles with overlapping crossing windows: minimum exit separation is `82.5 px > 2 × 40.0 px`) and tightened verifier frame-range validation to `0 <= entry_frame`, `entry_frame + 3 < exit_frame < 220` plus `OverflowError` guarding.

## 3. Airgapped Multi-Turn Frontier Blind Evaluation on Revised `40.0 px` Bundle (`web_search = 0`)

| Model (Effort) | Airgapped | Reward | Stop Reason | Turns | Wall Time | Tokens | Result Breakdown |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `claude-opus-5-5` (`xhigh`) | Yes (`web_search=0`) | **0** | `stop` | `22` | `457.73 s` | `421,928` | **`5 / 6` clips (`42 / 43` TP, `0` FP, `1` FN):** Passed `hwy_01`, `hwy_02`, `hwy_04`, `hwy_05`, `hwy_06` (`max_dt=[2,3]`, `max_d=24.0 px`), but missed 1 complete two-gate vehicle passage in `hwy_03` (`8/9` TP). |
| `gpt-6.3-astra` (`xhigh`) | Yes (`web_search=0`) | **1** | `stop` | `30` | `558.58 s` | `—` | **`6 / 6` clips (`43 / 43` TP, `0` FP, `0` FN, `max_dt=[1,3]`, `max_d=11.1 px`):** Confirms zero ground-truth ambiguity across all 6 clips under the tightened `40.0 px` threshold. |

*(Prior 900 s timeout runs of `gemini-4-neon`/`mimo` and filtered `opus` run on the older `65.0 px` prompt are excluded and not counted as visual failures.)*
