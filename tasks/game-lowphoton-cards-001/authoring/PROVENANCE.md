# Provenance & Anti-Shortcut Verification — `game-lowphoton-cards-001`

## 1. Upstream Dataset & License
- **Title**: Photographic dataset of playing cards
- **Authors**: Teemu Helenius, Santeri Kaupinmäki, David Villacís, Samuli Siltanen (University of Helsinki & Finnish Inverse Problems Society)
- **DOI**: `10.5281/zenodo.1195556` (`arXiv:1701.07354`)
- **License**: `CC-BY-4.0`
- **Raw Integrity Check**: Official `MD5SUMS` verified on all four 60.2-MP (`6716 x 8964`) 16-bit Phase One XF IQ260 TIFFs:
  - `im_clean.tif`: `2cf21f300690e1c8ebbd956c5841722f`
  - `im_noise1.tif`: `4e1f3070d9478a90df54b02698209689`
  - `im_noise2.tif`: `6e2d662f086a8cec5713c1730bb68b37`
  - `im_noise3.tif`: `1ee201adf3fd300d312652b1f71db4d7`

## 2. VLE Taxonomy & Privacy Audit
- **Quadrant**: `D08 Games & Magic` x `I. Micro-Perception` x `multi_image` (fills two empty cells in `v0.1` + Open PRs: `D08 x I. Micro-Perception` and `D08 x multi_image`).
- **Face Policy**: `strict_zero_face` — only numeric cards (`3` through `10`, zero court cards `J/Q/K`) and the 5-step grayscale radiometric phantom are included. OpenCV YuNet (`face_detection_yunet_2023mar.onnx`, threshold `0.55`) verified `0` detections across all 19 PNGs.

## 3. Blind Solvability & Anti-Shortcut Baselines
- **Blind Reference Solver (`authoring/reference_solver.py`)**: Recovers `15/15` sensor regimes, `15/15` calibrated ink-to-stock ratios within `+-0.030`, `15/15` monochrome card codes across `0/90/180/270`-degree rotations, and `3/3` poker hand categories + strict ranking (`reward = 1`).
- **Shortcut Baseline 1 (Uncalibrated raw `I_pip / I_stock` skipping 5-step phantom nonlinear inversion)**: Fails on `9/15` cards (`max_abs_err = 0.237 > 0.030`, `reward = 0`).
- **Shortcut Baseline 2 (Mean-intensity-only regime matching without high-frequency noise variance decoupling)**: Misclassifies low-exposure regimes (`regime_A` vs `regime_B`) across varying ink density cards (`reward = 0`).
