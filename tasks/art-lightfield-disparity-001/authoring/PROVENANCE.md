# Provenance & Solvability Audit: `art-lightfield-disparity-001`

## 1. Source & License

- **Dataset**: HCI 4D Light Field Benchmark v2.0 (`boxes` and `sideboard` training scenes)
- **Authors**: Katrin Honauer, Ole Johannsen, Daniel Kondermann, Bastian Goldluecke (*ACCV 2016*), University of Konstanz & HCI at Heidelberg University
- **Official URL**: `https://lightfield-analysis.uni-konstanz.de/`
- **License**: **CC BY-NC-SA 4.0** (`Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International`), verified both on the official copyright notice page and inside `license.txt` bundled in `boxes.zip` (SHA-256 `5b05d81c07908b4af91bb63fc71e14adb8e7eea3d7a8b53c7a988e610ae83f2a`) and `sideboard.zip` (SHA-256 `d45fc1bfed676d8dcb310d836974f2589b310d836974f2589b3150528ab53e5fecce7668053e6b`).
- **Privacy (`strict_zero_face`)**: Both scenes are photorealistic indoor object arrangements (wooden crate lattice + boxes; sideboard furniture, books, lamps) with zero human faces or depictions of human faces across all sub-aperture views.

## 2. Anti-Memorization Geometric Transformation

To defeat public coordinate memorization while preserving **exact lossless 4D epipolar geometry**:
1. Subsampled a `5×5` stride-2 sub-aperture array (`r, c in {0, 2, 4, 6, 8}` of the `9×9` camera grid).
2. Cropped off-center `384×384` regions (`[48:432, 64:448]` for `boxes` -> `scene_A`; `[64:448, 80:464]` for `sideboard` -> `scene_B`) and rotated every image by exact `180°` while reversing camera indices `(r', c') = (4 - r/2, 4 - c/2)`.
3. Under `180°` rotation + reversed grid indices, the parallel-axis shifted-sensor projection law $x_{r',c'} = x - (c' - 2)\, d_{\text{step}}$ holds **identically without resampling blur**, with exact ground-truth disparity $d_{\text{step}} = 2\, d_{512}$ extracted directly from `gt_disp_highres.pfm` (`5120×5120` float32).
4. Permuted all 25 sub-aperture filenames (`view_01.png` .. `view_25.png`) independently per scene and stripped all PNG metadata chunks.

## 3. Unsupervised Solvability & Occlusion Anti-Shortcut Verification

- `authoring/reference_solver.py` operates blindly on `/workspace/` alone:
  - Reconstructs **50 / 50** camera grid cells (`25/25` in `scene_A`, `25/25` in `scene_B`).
  - Recovers **16 / 16** signed sub-pixel disparities with max error **`<= 0.028 px/step`** (nearly 4× inside the `±0.10 px/step` pass threshold).
- **2-view stereo failure**: Query points such as `scene_A.p1` (background surface viewed through a narrow wooden crate lattice gap, 2-view outer stereo error `2.46 px`), `scene_A.p2` (`0.37 px`), and `scene_B.p1..p3` (`1.17 – 1.59 px` occlusion errors) defeat standard 2-view stereo pairs (`reward = 0`), requiring multi-view 4D occlusion-robust light-field consensus.
