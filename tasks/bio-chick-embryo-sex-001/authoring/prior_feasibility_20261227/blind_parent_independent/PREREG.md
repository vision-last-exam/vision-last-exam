# PREREG — parent-side independent bounded blind probe, chick sex from released LSCI images

Frozen: 2026-12-27 ~12:21 UTC (20:21 CST), BEFORE any solver call. Author: sexing-vle-feas (parent verifier), independent of the worker's own probe.

## Question
Can a fresh flagship vision model, given only the released chick-embryo LSCI image and a 2+2 labelled reference set, recover the recorded sex (0=male, 1=female; Zenodo Readme + GitHub README) for 12 held-out HH19 images better than chance / well enough to make an all-or-nothing VLE task fair?

## Data / sample (fixed before outcome)
- Source: Mahler et al. 2026 Zenodo record 20316359, CC-BY-4.0, HH19.zip. Only images already cached by the worker in /tmp/hshen14_sexing_vle/cache (one image per egg, HH19, highest Grade / lowest Real_ID / main folder preference; then available subset: 104 eggs, 48 F / 56 M).
- Selection is deterministic by SHA-256 of constant strings, not by any model outcome:
  - refs: female eggs F[0:2] (ref_f1.png, ref_f2.png), male eggs M[0:2] (ref_m1.png, ref_m2.png) under hash order sha256('sexing-vle-parent-probe-v1:<egg>').
  - queries: F[2:8] and M[2:8] = 6 female + 6 male eggs; shuffled/renamed q01..q12 by sha256('sexing-vle-parent-probe-q:<egg>'). No egg overlaps refs/queries.
- Preprocessing fixed: worker cache `crop` = Mahler heart-centred 2300-px square from the full 3000x4096 frame, bilinear to 512x512 uint16; per-image linear percentile normalization (1st, 99.7th) to 8-bit grayscale PNG. No metadata in PNG. (This is the same crop family as the supervised baseline.)
- The kit contains only neutral filenames q01..q12 + ref_f1, ref_f2, ref_m1, ref_m2. Ground truth and egg IDs live outside the kit in `gt.json` / `AUTHOR_ONLY_manifest.json` and are not readable by the solver prompt.

## Solver protocol
- One fresh Claude Code conversation on siai-0 via `dsh-remote siai-cc -Account pc -PermissionMode acceptEdits -AllowedTools "Read"` (default model for that CLI; no resume), cwd = kit directory, prompt = `blind_prompt.md` in the parent directory.
- Prompt tells the model: reference images labelled female/male; classify q01..q12 as male or female by best visual judgement; return one JSON object mapping qNN -> "male"/"female"; do not claim certainty; no access to labels. Solver may only Read files in kit (the label files are outside kit and not named in prompt). No exemplars other than 4 refs. No algorithm recipe, no answer values.
- Single run, no retries to fish for a better outcome. If an infrastructure/usage error occurs before the model returns answers it is logged as a failed run (not scored as a pass or fail). Any rerun would be logged in full.

## Scoring (fixed)
- Primary (VLE-like): reward = 1 iff valid JSON and all 12 qNN labels exactly match ground truth, else 0. Random-guess pass luck = 1/2^12 = 0.0244%; even given the 6F:6M balance, 1/C(12,6)=1/924=0.108%.
- Secondary: number correct /12, per-class recall, majority-class baseline (6/12 by construction), two-sided binomial exact p vs 0.5.
- Reference points (prior work, not this probe): paper ResNetBiT 56%±4% day 3 (p=.28), YOLO 55%±2% (p=.13); our 12-14 egg-grouped ResNet18 AUC 0.575 day 3 (acc ~55.7%), pooled AUC 0.602 (58.1%); later GoogLeNet agg ~62% (AUC 0.658).

## Decision rules / interpretation
- This is a confirmatory sanity check, not the basis of the feasibility verdict. The verdict rests on the paper's own conclusion, the full prior experiments, and VLE docs/TASK_DESIGN.md §3.1 ideal-observer solvability.
- If the model gets reward=0 with a near-chance accuracy record, that is consistent with the prior evidence and supports NO-GO for direct sex classification.
- If a model unexpectedly gets 12/12, report it and flag it as a signal to re-examine solvability (not silently ignored); we would still need an ideal-observer explanation and reproducibility.
- All outcomes (including failures, any refusals, any confusion) are recorded in `RESULT.json` / `solver_stdout.txt`.
