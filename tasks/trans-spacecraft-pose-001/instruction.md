You are given twelve `1920x1200` 8-bit grayscale monocular images of an uncooperative rigid spacecraft mock-up (Tango) captured against a deep-space background inside a calibrated hardware-in-the-loop orbital testbed:

- Six pre-maneuver reference views: `/workspace/reference/ref_01.png` through `/workspace/reference/ref_06.png`
- Six shuffled post-maneuver target views: `/workspace/targets/target_A.png` through `/workspace/targets/target_F.png`
- Camera calibration and reference distance priors: `/workspace/navigation_prior.json`
- Required output file: `/workspace/answer.json`

### Geometric & Physical Definitions

1. **Calibrated Monocular Camera & Reference Priors (`/workspace/navigation_prior.json`):**
   - `cameraMatrix` is the `3x3` OpenCV pinhole intrinsic matrix `K` (pixels) and `distCoeffs` is the 5-element Brown-Conrady radial/tangential lens distortion vector `[k1, k2, p1, p2, k3]`.
   - For each reference view `ref_01`..`ref_06`, `references[ref_id].ref_range_m` gives the calibrated Euclidean distance `||r_ref||_2` (in meters) from the camera optical center to the spacecraft body origin at the pre-maneuver epoch.

2. **Bijective Maneuver Matching (`matched_target`):**
   - Each reference view `ref_0i` (`i = 1..6`) corresponds bijectively (1-to-1) to exactly one post-maneuver target view in `{"target_A", "target_B", "target_C", "target_D", "target_E", "target_F"}` representing the same orbital encounter after a rigid 3D attitude slew and radial range change.
   - Across all six reference views, `matched_target` must form a duplicate-free permutation of `target_A`..`target_F`.

3. **3D Relative Attitude Rotation Angle (`relative_rotation_deg`):**
   - Let `R_ref` and `R_tgt` in `SO(3)` denote the spacecraft-to-camera attitude rotation matrices at the reference and matched target epochs, respectively.
   - Define the unsigned geodesic 3D relative attitude rotation angle `relative_rotation_deg` in degrees (`[0, 180]`) as:
     `theta_deg = arccos(clamp((trace(R_tgt @ R_ref^T) - 1) / 2, -1, 1)) * (180 / pi)`.
   - Equivalently, `theta_deg` is the rotation magnitude of the relative rigid rotation matrix `R` recovered from calibrated two-view epipolar geometry (`E = [t]_x R`) between the undistorted reference and target frames.

4. **Post-Maneuver Metric Range (`target_range_m`) & Radial Direction (`radial_motion`):**
   - `target_range_m` is the Euclidean camera-to-spacecraft distance `||r_tgt||_2` (in meters) at the matched target epoch, anchored to the metric scale provided by `ref_range_m`.
   - `radial_motion` classifies the range change relative to the reference epoch:
     - `"approaching"` if `target_range_m < ref_range_m` (spacecraft moved closer to the camera)
     - `"receding"` if `target_range_m > ref_range_m` (spacecraft moved farther from the camera)

### Output Schema & Binary Pass Criteria

Write UTF-8 JSON (without duplicate or whitespace-colliding keys, `<= 256 KiB`) to `/workspace/answer.json` matching this exact schema:

```json
{
  "maneuvers": {
    "ref_01": {
      "matched_target": "<target_A|target_B|target_C|target_D|target_E|target_F>",
      "relative_rotation_deg": <number>,
      "target_range_m": <number>,
      "radial_motion": "<approaching|receding>"
    },
    "ref_02": {
      "matched_target": "<target_A|target_B|target_C|target_D|target_E|target_F>",
      "relative_rotation_deg": <number>,
      "target_range_m": <number>,
      "radial_motion": "<approaching|receding>"
    },
    "ref_03": {
      "matched_target": "<target_A|target_B|target_C|target_D|target_E|target_F>",
      "relative_rotation_deg": <number>,
      "target_range_m": <number>,
      "radial_motion": "<approaching|receding>"
    },
    "ref_04": {
      "matched_target": "<target_A|target_B|target_C|target_D|target_E|target_F>",
      "relative_rotation_deg": <number>,
      "target_range_m": <number>,
      "radial_motion": "<approaching|receding>"
    },
    "ref_05": {
      "matched_target": "<target_A|target_B|target_C|target_D|target_E|target_F>",
      "relative_rotation_deg": <number>,
      "target_range_m": <number>,
      "radial_motion": "<approaching|receding>"
    },
    "ref_06": {
      "matched_target": "<target_A|target_B|target_C|target_D|target_E|target_F>",
      "relative_rotation_deg": <number>,
      "target_range_m": <number>,
      "radial_motion": "<approaching|receding>"
    }
  }
}
```

Scoring is strictly binary (`{0, 1}`). Your submission scores `1` if and only if **all** of the following hold simultaneously (evaluated on unrounded floating-point comparisons with inclusive boundaries):
- All `6 / 6` reference views `ref_01`..`ref_06` are present with exact `matched_target` (forming a valid 1-to-1 bijection over `target_A`..`target_F`);
- All `6 / 6` `radial_motion` classifications match ground truth exactly (`"approaching"` or `"receding"`);
- For every reference view: `|relative_rotation_deg - gt_relative_rotation_deg| <= 4.0` degrees;
- For every reference view: `|target_range_m - gt_target_range_m| <= 0.30` meters.
