# Authoring Notes: `med-coronary-stereo-001`

## Solvability Reason
Every patient's Left Coronary Artery (LCA) forms a unique 3D bifurcating vascular tree whose left anterior descending (LAD), diagonal, and circumflex/obtuse marginal branches project onto both the RAO-Cranial and LAO-Cranial detector planes across the `~40°-65°` horizontal C-arm swing, as exemplified by `ref1` and `ref2`. By identifying peak contrast-opacification frames, tracing the main bifurcation topology, vertical (cranio-caudal) branch ordering along the shared rotation axis, vessel tortuosity/loop geometry, and relative caliber ratios, an observer can cross-verify each 3D arterial tree across the two views despite table pan and unsynchronized cardiac phase. Because each of the 10 zero-implant patients exhibits distinct multi-branch topology (bifurcation angles, diagonal/marginal takeoff positions, and distal curvature), the exact 10-to-10 bijection is uniquely determined without any tolerance boundary ambiguity.

## Classical CV Baselines (18-Frame Final Assets)
- Peak-frame RootSIFT + Hungarian: `1/10`
- Black-Hat Vessel Structure-Tensor 2D FFT + Hungarian: `1/10`
- 1D Cranio-Caudal Row-Profile Correlation + Hungarian: `3/10`
- Cardiac Rhythm 1D FFT + Hungarian: `3/10`

## Frontier Blind Self-Evaluation (Airgapped, `--network none`, `web_search = 0`)
- **Final packaged 18-frame task (`GPT-6.3 Astra`, `xhigh`, 45 turns, 716.5 s, 1.39M input tokens):** `valid_format = true`, `is_bijection = true`, **`correct = 6/10 (60.0%)`**, **`reward = 0`** (swapped two genuine patient pairs `(rao_02, rao_05)` and `(rao_03, rao_04)` after side-by-side multi-frame inspection).
- **24-frame pilot pre-check (`GPT-6.3 Astra`, `xhigh`, 45 turns, 905.2 s, 1.68M input tokens):** `valid_format = true`, `is_bijection = true`, **`correct = 5/10 (50.0%)`**, **`reward = 0`**.
