# Authoring Notes — `art-origami-viewsync-001`

## Positioning & Originality

- **Domain**: `D10 Arts & Media` (underserved: only 2 merged tasks in VLE v0.1)
- **Capability**: `III. Super-Decoding`
- **Modality**: `silent_video` (`18` real-shot `640x360 @ 10 fps` H.264 clips: `6` overhead `16.0 s` clips + `12` downward bimanual wrist-camera `1.5 s` clips; `114.0 s` total, `11.45 MiB`)
- **Source**: `BitRobot/RoboCap-Origami-500` on Hugging Face (`CC-BY-4.0`). Zero existing VLE tasks use this corpus.
- **Why this exceeds frame-by-frame manual counting and classical CV**:
  - Unlike single-camera tracking or gate-counting tasks (where a human can slowly step through one object at a time), `art-origami-viewsync-001` requires **~90-degree out-of-plane 3D projective cross-view decoding** between a top-down overhead camera and downward macro cameras bolted directly onto the folder's moving left and right wrists.
  - All 6 overhead clips come from **6 strictly disjoint consecutive recording sessions** (`09-51-37`, `09-52-19`, `09-53-15`, `09-53-53`, `09-54-34`, `09-55-17`, captured back-to-back within 4 minutes on 2026-07-21) on **one single hardware rig (`5b36bf78449afe26`)**, one operator, one enclosed booth, one matte black folding mat, and **identical square cream origami paper** following the same folding sequence — eliminating rig, session, background, lighting, clothing, paper-color, and coarse fold-stage shortcuts.
  - Phase offsets of the 6 overhead windows are staggered (`t0` in `2.0..9.0 s`) and the 12 wrist snippets (`1.5 s`, `15 frames @ 10 fps`, strictly non-overlapping `>= 6.1 s` apart within each head, balanced 3 left-early / 3 right-early) uniformly span `[7..136]` of the valid `[0..145]` `start_frame` domain, preventing both folding-stage-to-timestamp and early/late bimodal priors.
  - Using `1.5 s` (`15`-frame) dynamic bimanual fold gestures preserves unmistakable 3D finger-grip and raised-flap choreography while eliminating long-horizon 1D optical-flow speed-correlation shortcuts (see 560-config kinematic sweep below).
  - Strict 12-slot bijection onto `(head_A..head_F, left/right)` with `start_frame` tolerance `+/- 10 frames` (`+/- 1.0 s`). Even given perfect `left`/`right` classification, chance probability is `(1/6!)^2 * (21/146)^12 ~= 1.5e-16`.

## Hardware Ground-Truth Provenance & Verification

1. **Sub-Millisecond Hardware TimeSync**: Every source session carries a `TimeSync Validator` report (`timesync_report.txt`, overall verdict `PASS`, `0.000%` packet drop across all streams, `crypto=PASS`). Across all 12 `(episode, side)` pairs, `StartDelta + EndDelta` closes `duration(head) - duration(wrist)` to `<= 0.0007 s` (`<= 0.02` source frames at `30 fps`).
2. **Independent Visual Sign Verification**: The time-alignment convention `t_wrist = t_head - StartDelta` was independently verified pixel-by-pixel on rapid hand-release transitions, aligning finger contact to `< 1` frame while the opposite sign drifts visibly by `~0.7 s`.
3. **Full Visual Solvability & Zero-Face Audit**: All 12 post-encode synchronized `(head, wrist)` pairs were visually inspected across start (`f=0`), mid (`f=7`), and end (`f=14`) frames, confirming `strict_zero_face` (hands, forearms, black wristbands, cream paper, and matte black mat only; zero faces, zero bystanders, zero watermarks) and unmistakable 3D geometric cues (raised flaps, standing center keels, crossed-hand crease presses, diagonal corner pinches, and opposite-hand entry trajectories).

## Offline Verification & Adversarial Classical-CV Audit

- **Asset budget**: `11.45 MiB` total (`18` clips + `manifest.json`), standardized silent `640x360`, `10 fps`, `yuv420p` H.264, `0` audio streams, metadata stripped (`-map_metadata -1 -fflags +bitexact`).
- **Verifier regressions (`authoring/test_verifier_regressions.py`)**: `22/22 PASS` (exact oracle, boundary `+/-10` pass, `+/-11` fail, swaps, non-bijection, duplicate keys, NaN, symlinks, bool/float/negative/over-max/`10^350` ints, invalid UTF-8).
- **14 standard classical CV & anti-shortcut baselines (`authoring/check.py`, even given ORACLE `left`/`right` side)**: ALL `reward = 0`, max joint `1/12` (`absdiff`, `Farneback`, `MOG2`, `YCrCb skin velocity`, `paper area`, `HSV histogram`, `paper LAB chroma`, `ORB`, `SIFT`, `file-size rank`, `lexicographic`).
- **560-config exhaustive ego-motion & kinematic grid (even given ORACLE `left`/`right` side)**: Swept 7 overhead hand-velocity channels (`Farneback mean/p90/vec`, `skin-masked Farneback`, `skin centroid speed`, `absdiff`, `full Farneback`) × 10 wrist ego-motion channels (`Farneback mean/med/p75/vec`, `background-masked Farneback mean/vec`, `phaseCorrelate`, `sparse PyrLK median`, `absdiff full/bg`) × 4 smoothing windows (`1, 3, 5, 7`) × 2 metrics (`Pearson`, `Spearman`):
  - **Solved (`12/12`): `0 / 560`** (`>= 5/12`: **`0 / 560`**; max single config: `joint = 4/12`, `head = 6/12`).
  - **Top-K multi-channel ensembles (`K = 2, 3, 5, 8, 12`) with strict non-overlapping constraint (`|t_L - t_R| >= 15`)**: max `joint = 3/12` (`1/12` for `K >= 3`).
- **24-config multi-frame local-feature + rotation + RANSAC grid (`ORB` & `SIFT` × `0°/180°/90°cw` × ratio `0.75/0.85` × raw/RANSAC homography)**: `0 / 24` solved, max `joint = 2/12`.
- **Static & Docker/Harbor offline checks**:
  - `validate_tasks.py`: `PASSED (1 task checked, 0 warnings)`
  - `audit_prompt_examples.py`: `0 matching examples, 0 periodic series`
  - Docker `--network=none` `check_verifier_robustness.py --strict-nan --strict-duplicate-keys --strict-extreme-values`: `11/11 PASS`
  - Harbor `oracle=1.000` & `nop=0.000` (serial `concurrency=1`)

## Frontier Model Airgapped Blind Evaluation (see `authoring/blind_eval.md`)

- `gpt-6.3-astra (xhigh)`, `--network=none` Docker with Python/OpenCV/SciPy + `view_image`: **`reward = 0`** (`valid = true`, `wrist = 12/12`, `head = 6/12`, `joint = 4/12`, `max_abs_frame_err_matched = 1` [`0, 0, 1, 1`], `21 turns`, `461.6 s`, `304,629 tokens`, `stop = stop`).
- `gemini-4-neon (high)`, `--network=none` Docker with Python/OpenCV/SciPy + `view_image`: **`reward = 0`** (`24 turns`, `698.6 s`, `768,204 tokens`, `11 run_python / 53 view_image`, `stop = max_turns`).

