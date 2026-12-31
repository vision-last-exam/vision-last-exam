## Task

Recover the following three 3D kinematic quantities of the left camera's optical center from the monocular fisheye flight video:

1. **Instantaneous 3D Euclidean speeds (`speeds_m_s`)**: For each of the 8 dynamic maneuver anchor frames **`30, 80, 130, 180, 230, 280, 330, 380`**, estimate the camera's 3D speed in `m/s` (centered finite-difference speed over `±0.10 s` around that frame's capture timestamp in `/workspace/frame_timestamps.csv`).
2. **Signed vertical altitude changes (`altitude_changes_m`)**: For each of the 7 anchor frames **`80, 130, 180, 230, 280, 330, 380`**, estimate the signed vertical altitude change $\Delta z_i = z(F_i) - z(30)$ in meters (positive upward, negative downward) relative to the camera's altitude at anchor frame `30`.
3. **Closest-approach loop revisit (`closest_approach`)**: Relative to the camera's 3D position at reference frame **`135`**, find the later frame `revisit_frame` (integer in `[255, 419]`) where the camera passes closest in 3D Euclidean space to its `frame 135` position, and estimate that minimum 3D Euclidean separation `distance_m` in meters.

## Inputs

You are given a silent monochrome onboard video at `/workspace/input.mp4` (`640×520`, `420` frames indexed `0` through `419`, `0` audio streams) together with exact per-frame capture timestamps in `/workspace/frame_timestamps.csv` (`frame_index,timestamp_sec`).

The video shows a `15.49 s` outdoor aggressive flight of a racing quadrotor flying over a sloped meadow surrounded by trees:
- The upper `640×480` region contains authentic, unrectified monochrome frames from a single rigid onboard **equidistant (Kannala-Brandt) fisheye** camera (the upper edge of the frame includes the drone's static carbon-fiber airframe canopy).
- The lower `40 px` strip displays only the zero-based `FRAME` index and relative capture timestamp `t` (matching `/workspace/frame_timestamps.csv`).
- **No camera intrinsics or distortion coefficients, no IMU/gyroscope stream, no stereo pair, no GPS, and no depth maps** are provided.
- **Physical scale anchor:** The straight-line 3D Euclidean distance between the left camera's optical center at `frame 30` and its optical center at `frame 130` is exactly **`14.3563 m`**.
- **Calibrated gravity-vertical reference:** World vertical altitude `z` is defined positive upward along the true gravity-vertical axis (`+Z` upward, opposite to gravity). Because the outdoor meadow is sloped, the exact world-up (`+Z`) unit vector expressed in the camera's standard right-handed optical frame (`+x` right, `+y` down, `+z` forward along the optical axis) at anchor `frame 30` is provided: **`[0.058587, -0.993218, -0.100422]`**.

## Requirements

Use the specified units for each quantity.

## Output Format

Write your final answer to `/workspace/answer.json` using the exact JSON schema below (synthetic placeholders shown):

```json
{
  "speeds_m_s": {
    "30": 2.50,
    "80": 2.50,
    "130": 2.50,
    "180": 2.50,
    "230": 2.50,
    "280": 2.50,
    "330": 2.50,
    "380": 2.50
  },
  "altitude_changes_m": {
    "80": 0.00,
    "130": 0.00,
    "180": 0.00,
    "230": 0.00,
    "280": 0.00,
    "330": 0.00,
    "380": 0.00
  },
  "closest_approach": {
    "revisit_frame": 300,
    "distance_m": 1.00
  }
}
```

## Scoring

- Binary pass/fail (`1` or `0`): reward is `1` if and only if ALL of the following hold simultaneously:
  1. Mean Relative Error (`MRE`) across all 8 anchor speeds `<= 10%` (`0.10`),
  2. All `8/8` anchor speeds satisfy `relative_error <= 15%` (`0.15`) OR `abs_error <= 0.50 m/s`,
  3. All `7/7` signed vertical altitude changes satisfy `abs_error <= 0.45 m`,
  4. `|revisit_frame - gt_revisit_frame| <= 4` frames (integer frame index in `[255, 419]`), AND
  5. `|distance_m - gt_distance_m| <= 0.50 m`.
- Extra, missing, duplicate, or non-finite (`NaN`/`Infinity`) JSON keys or values receive reward `0`.
- Detailed diagnostics are written to `/logs/verifier/report.json`.
