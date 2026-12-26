# Provenance & Anti-Shortcut Verification — `trans-drone-3dtrack-001`

## 1. Upstream Dataset & License
- **Title**: DPJAIT DATASET - Multimodal Dataset for Indoor 3D Drone Tracking
- **Authors**: Jakub Rosner, Tomasz Krzeszowski et al. (*Scientific Data*, 2024)
- **DOI**: `10.5281/zenodo.14748573`
- **License**: `CC-BY-4.0`
- **Sequence & Cameras**: `Real_Data/R12_D4` (4 real indoor quadcopters tracked at 100 Hz by Vicon motion capture), frames `1050..1349` (`12.00 s` at `25.0 fps`), front-facing wide-baseline (`6,724.5 mm`) camera pair `55260362` (`cam_right.mp4`) and `61016180` (`cam_left.mp4`), cropped to `1920 x 720` (`y in [336, 1056)`) with updated principal point `(cx, cy)` and Vicon-calibrated extrinsics.

## 2. VLE Taxonomy & Privacy Audit
- **Quadrant**: `D06 Transportation & Aerospace` x `II. Hyper-Capacity` x `silent_video` (fills `D06`, which has `0` Open PRs, and the `0 + 0 = 0` empty cell `D06 x II. Hyper-Capacity`).
- **Face Policy**: `strict_zero_face` — both front-facing cameras view only the flight volume, white front wall, glass enclosure, and closed door (zero human operators in viewport). OpenCV YuNet (`face_detection_yunet_2023mar.onnx`, threshold `0.50`) verified `0` detections across both videos; audio and metadata stripped (`-an -map_metadata -1`).

## 3. Blind Solvability & Anti-Shortcut Baselines
- **Blind Reference Solver (`authoring/reference_solver.py`)**: Pure video + stereo SVD triangulation solver recovers `4/4` frame-0 stereo bijection, `20/20` 3D UAV coordinates within `300 mm` (actual errors `1.9–157 mm` at end/checkpoints), `5/5` 3D altitude rankings, and `4/4` net 3D displacements within `+-250 mm` (`reward = 1`).
- **Shortcut Baseline 1 (2D image vertical pixel-coordinate `v` sorting for altitude ranking)**: Scores **`0 / 5`** (`reward = 0`) because upward-tilted corner camera perspective projects the closer `1.45 m` cruising UAV higher in 2D image coordinates than the farther `1.70 m` hovering UAV on every query frame.
- **Shortcut Baseline 2 (Static frame-0 hold without continuous multi-view tracking)**: Fails `14 / 20` 3D checkpoint positions and `3 / 4` net displacements (`errors up to 4.1 m >> 300 mm`, `reward = 0`).
