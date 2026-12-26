# Provenance & Anti-Shortcut Audit — `game-chessboard-woodgrain-001`

## 1. Matrix Coverage
- **Domain:** `D08 Games & Magic`
- **Capability:** `I. Micro-Perception` (`0` tasks in `D08 × I. Micro-Perception` in `v0.1`)
- **Modality:** `multi_image` (`0` tasks in `D08 × multi_image` in `v0.1`; `14` stripped `184x184` RGB PNG circular patches, `strict_zero_face`)

## 2. Upstream Dataset & License
- **Source:** `Kripi/so101-chess-king-moves-real` (*SO-101 chess king moves (real)*, wrist-camera `1280x720` AV1 real-robot captures from `file-001.mp4` and `file-004.mp4`, project: *VLA Adaptation with Real and Simulated Data: A Case Study on Robotic Chess*).
- **License:** `Apache-2.0` (attributed in `NOTICE`).
- **Ground-Truth Construction:** Seven distinct physical interior `2x2` walnut/maple chessboard `X`-junctions paired across independent video chunks or widely separated episodes (`492–4788` frames apart under shifted camera viewpoints). Ground-truth continuous clockwise rotations (`28.27°` to `339.81°`, spanning all quadrants) are independently derived from the SVD polar decomposition of the full-frame board homography Jacobian evaluated at the junction center plus the exact in-plane pre-crop rotation applied before circular aperture masking.

## 3. Anti-Leakage & Anti-Shortcut Design
- **100% pure interior woodgrain patches (visually audited):** Every single `specimen_A`..`specimen_G` and `query_01`..`query_07` PNG (`14 / 14`) was verified via polar radial filtering and individual high-resolution manual visual inspection to contain strictly four alternating walnut/maple interior squares—zero board outer frame, zero printed letters/numbers (`A–H`, `1–8`), zero robot gripper/servo, and zero chess pieces.
- **Pre-mask rotation:** Continuous rotations are applied in full-frame coordinates prior to circular masking (`R = 86 px`) so no square-crop corner or interpolation-edge orientation cue exists.
- **Macro-isomorphism & 180° seam symmetry:** All seven junctions share identical macroscopic dark/light `X`-seam geometry, and each seam pattern is invariant under `180°` rotation (`7! × 2^7 = 645,120` macro-indistinguishable hypotheses). Only microscopic woodgrain pores and veneer fibers determine the unique bijection and break the `180°` ambiguity (180°-flipped, constant-angle, and identity-order baselines all score `reward = 0` in `ablation_baselines.py`).
- **Non-trivial derangement & stripped metadata:** `query_01`..`query_07` map to `specimen_A`..`specimen_G` via a fixed-point-free permutation with non-monotonic rotation angles (`211.36°, 339.81°, 119.68°, 307.45°, 28.27°, 248.34°, 167.00°`), and all 14 PNGs are stripped of EXIF/text metadata (`331.3 KiB` total).
