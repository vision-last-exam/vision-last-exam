# Wide-Baseline Stereo 3D Multi-UAV Trajectory Reconstruction & Altitude Hierarchy Inversion

You are given **two synchronized `1920 x 720` (`25.0 fps`, `300` frames = `12.00 s`) silent RGB videos** and a **calibrated wide-baseline (`6.72 m`) stereo camera specification** in `/workspace/assets/`:

- `/workspace/assets/cam_right.mp4`: Front-right corner camera (`300` frames, `frame_index` `0` through `299`).
- `/workspace/assets/cam_left.mp4`: Front-left corner camera (`300` frames, `frame_index` `0` through `299`, synchronized 1-to-1 by frame index with `cam_right.mp4`).
- `/workspace/assets/stereo_calibration.json`:
  - Calibrated pinhole intrinsics `K`, world-to-camera extrinsics `R_world_to_cam` and `T_world_to_cam_mm`, and `3 x 4` projection matrices `P_3x4` for both cameras in the Vicon world frame (units: **millimeters (`mm`)**, vertical upward axis: **`+Z`**):
    $$s \begin{bmatrix} u \\ v \\ 1 \end{bmatrix} = K \left( R_{\text{world\_to\_cam}} \begin{bmatrix} X \\ Y \\ Z \end{bmatrix} + T_{\text{world\_to\_cam\_mm}} \right) = P_{3\times 4} \begin{bmatrix} X \\ Y \\ Z \\ 1 \end{bmatrix}$$
  - `frame_0_anchors` (`frame_index = 0`):
    - `cam_right_labeled_uv`: Initial 2D pixel centers `[u, v]` of the four quadcopters (`UAV_1`, `UAV_2`, `UAV_3`, `UAV_4`) in `cam_right.mp4` at frame `0`.
    - `cam_left_unlabeled_uv`: Initial 2D pixel centers `[u, v]` of the same four quadcopters (`det_A`, `det_B`, `det_C`, `det_D`) in `cam_left.mp4` at frame `0`, in an **unlabeled shuffled order**.
  - `query_frames`: `[60, 130, 245, 270, 295]` (`0`-indexed video frame numbers).
  - `net_displacement_frames`: `[0, 295]`.

### Physical & Geometric Challenges
1. **Heterogeneous Multi-UAV Flight Regimes & Crossovers**: Two quadcopters launch from low-altitude pads and climb rapidly across multiple meters, crossing paths in 2D projections and overtaking two mid-air quadcopters (one cruising, one hovering as a high-altitude beacon). Mid-clip (around frames `172..208`), one climbing UAV briefly exits the right border of `cam_right.mp4` while remaining continuously visible in `cam_left.mp4`, then re-enters `cam_right.mp4` at high altitude.
2. **Perspective Foreshortening vs. True 3D Altitude (`+Z`)**: Both corner cameras are mounted near floor height (`Z ~ 425–513 mm`) and pitched upward. Consequently, a closer UAV at *lower* physical 3D altitude `Z` frequently projects *higher* in the 2D video frame (smaller pixel `v`) than a farther UAV at *higher* physical 3D altitude `Z`. Naive 2D pixel-height sorting fails on every query frame; true 3D stereo triangulation is required.

---

## Required Tasks

1. **Frame-0 Cross-View Stereo Bijection (`t0_cam_left_assignment`)**:
   Match each labeled quadcopter `"UAV_1"` .. `"UAV_4"` in `cam_right.mp4` at frame `0` to its exact corresponding detection `"det_A"` .. `"det_D"` in `cam_left.mp4` at frame `0` using wide-baseline epipolar geometry.

2. **3D World Trajectory Checkpoints & Altitude Ordering (`checkpoints`)**:
   Track all four UAVs across frames `0..299` while preserving their frame-0 identities (`UAV_1` .. `UAV_4`). At each query frame `q` in `["60", "130", "245", "270", "295"]`, report:
   - `positions_3d_mm`: Estimated 3D world coordinates `[X_mm, Y_mm, Z_mm]` of each of `UAV_1` .. `UAV_4`.
   - `altitude_order_high_to_low`: Permutation of `["UAV_1", "UAV_2", "UAV_3", "UAV_4"]` ordered from **highest physical 3D altitude (`Z_mm`) to lowest physical 3D altitude (`Z_mm`)** at frame `q`.

3. **Net 3D Euclidean Displacement (`net_displacement_mm`)**:
   For each of `UAV_1` .. `UAV_4`, compute its net 3D Euclidean start-to-end displacement in millimeters between frame `0` and frame `295`:
   $$\|\mathbf{X}_{\text{UAV}}(295) - \mathbf{X}_{\text{UAV}}(0)\|_2$$

---

## Output Format

Write `/workspace/answer.json` with the exact JSON structure below (no duplicate keys):

```json
{
  "t0_cam_left_assignment": {
    "UAV_1": "det_B",
    "UAV_2": "det_D",
    "UAV_3": "det_A",
    "UAV_4": "det_C"
  },
  "checkpoints": {
    "60": {
      "positions_3d_mm": {
        "UAV_1": [700.0, -75.0, 190.0],
        "UAV_2": [-690.0, -120.0, 770.0],
        "UAV_3": [950.0, -1850.0, 1450.0],
        "UAV_4": [-40.0, 845.0, 1695.0]
      },
      "altitude_order_high_to_low": ["UAV_4", "UAV_3", "UAV_2", "UAV_1"]
    },
    "130": { "...": "..." },
    "245": { "...": "..." },
    "270": { "...": "..." },
    "295": { "...": "..." }
  },
  "net_displacement_mm": {
    "UAV_1": 4120.5,
    "UAV_2": 3450.2,
    "UAV_3": 1150.0,
    "UAV_4": 35.0
  }
}
```

### Grading Rule (Binary `{0, 1}`)
Your submission receives `reward = 1` if and only if **all** of the following hold simultaneously:
- Exact **4 / 4** `t0_cam_left_assignment` bijection at frame `0`.
- All **20 / 20** 3D UAV positions across the 5 query checkpoints (`4 UAVs x 5 frames`) are within **$320.0\text{ mm}$** 3D Euclidean distance of Vicon motion-capture ground truth.
- All **5 / 5** `altitude_order_high_to_low` 3D vertical rankings match ground truth exactly.
- All **4 / 4** `net_displacement_mm` values between frame `0` and frame `295` are within **$\\pm 250.0\text{ mm}$** of ground truth.
