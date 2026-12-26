# Provenance & Anti-Shortcut Audit — `trans-spacecraft-pose-001`

## 1. Matrix Coverage
- **Domain:** `D06 Transportation & Aerospace`
- **Capability:** `II. Hyper-Capacity` (`0` tasks in `D06 × II. Hyper-Capacity` in `v0.1`)
- **Modality:** `multi_image` (`0` tasks in `D06 × multi_image` in `v0.1`; `12` stripped `1920x1200` 8-bit grayscale PNG images, `strict_zero_face`)

## 2. Upstream Dataset & License
- **Source:** SPEED+ (*Next-Generation Spacecraft Pose Estimation Dataset*, Park et al., *IEEE Aerospace Conference*, 2022, DOI: `10.1109/AERO53065.2022.9843439`), Stanford Digital Repository DOI `10.25740/wv398fc4383`, hardware-in-the-loop TRON `lightbox` and `sunlamp` domains.
- **License:** `CC-BY-NC-SA-4.0` (attributed in `NOTICE`).
- **Selection Criteria:** Six disjoint deep-space maneuver pairs (`3` approaching, `3` receding) filtered to pure black deep-space backgrounds (`border p75 < 46, p90 < 52`, manually inspected with zero synthetic Earth cloud backgrounds), pairwise reference attitude separation `>= 57.8°`, relative 3D slews spanning `7.86°–18.73°`, and radial range shifts spanning `0.37–1.21 m`.

## 3. Anti-Leakage & Anti-Shortcut Design
- **Non-trivial derangement:** Target IDs (`target_A`..`target_F`) are assigned via a fixed-point-free permutation (`ref_01->D, ref_02->F, ref_03->B, ref_04->E, ref_05->A, ref_06->C`) with original `imgXXXXXX` filenames completely removed.
- **Hard visual distractors:** Two distinct lightbox pairs (`ref_01` and `ref_06`) both view the solar-array face of the Tango mock-up, preventing coarse face-label shortcuts.
- **Balanced radial directions & non-trivial scale:** Exactly `3` approaching and `3` receding maneuvers ensure constant-guess and identity-permutation baselines score `reward = 0` (verified in `ablation_baselines.py`).
- **Metadata stripped:** All 12 images are re-encoded as stripped 8-bit grayscale PNGs with zero EXIF or PNG text chunks (`13.90 MiB` total, well below the `30 MiB` Git cap) and verified via `scripts/validate_tasks.py`.
