# Authoring Notes: `bio-swine-pen-track-001`

## Solvability Reason
Every marked pig in both overhead barn videos (`clip_a`: 17 active unmarked pigs on an open orange-slatted pen; `clip_b`: 13 active pigs under nighttime monochrome infrared illumination) remains continuously visible inside the pen across every frame at 10 fps with zero crate rails, zero opaque huddles, and clear body/head/ear orientation throughout all flank contacts and crossings. Using the exact frame-0 torso markers in `/workspace/markers.json`, an observer or accurate instance-level detector can propagate each individual's body contour continuously frame-by-frame to its unique frame-(N-1) torso center; an oracle-detector constant-velocity Kalman+Hungarian baseline achieves `100.0%` (`30/30`, **0** identity swaps across all 906 frames), confirming zero irreversible occlusion ambiguity. Because every start marker maps uniquely to one physically distinct end torso with zero tolerance boundary ambiguity, the complete 30-identity bijection is uniquely determined.

## Classical Baseline & Oracle-Detector Verification
- Start-End Nearest-Neighbor: `clip_a 1/17`, `clip_b 0/13`
- Oracle-Detector Constant-Velocity KF+Hungarian (anti-ambiguity proof): `30/30` (`0` swaps in `clip_a`, `0` swaps in `clip_b`)
- Automated classical trackers without GT boxes (`Farneback OF`, `PyrLK`, `Template NCC`, `BG+DistTransform+SORT`): all `5.9%–23.5%`

## Frontier Blind Self-Evaluation (Airgapped, `--network none`, `web_search = 0`)
- **Final packaged task (`GPT-6.3 Astra`, `xhigh`, 45 turns, 877.4 s, 1.60M input tokens):** `valid_format = true`, `is_bijection = true`, **`correct = 15/30 (50.0%)`** (`clip_a: 9/17 = 52.9%`, `clip_b: 6/13 = 46.2%`), **`reward = 0`** (built custom foreground segmentation and tracker scripts plus inspected 40+ zoomed crossing montages, still suffering multi-pig crossing swaps in both pens).
- **Initial pilot pre-check (`GPT-6.3 Astra`, `xhigh`, 45 turns, 791.9 s, 1.67M input tokens):** `valid_format = true`, `is_bijection = true`, **`correct = 11/30 (36.7%)`** (`clip_a: 3/17 = 17.6%`, `clip_b: 8/13 = 61.5%`), **`reward = 0`**.
