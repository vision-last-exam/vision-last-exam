# Sub-Pixel Video-Oculography Eye-Gaze Target Decoding

## Workspace

In `/workspace/`, you are given **48 close-up infrared (IR) video-oculography eye photographs** (`400x260` lossless grayscale PNGs) from a single subject performing an Augmentative and Alternative Communication (AAC) visual-target gaze fixation task across a `[-20°, +20°]` horizontal (azimuth) × `[-16°, +16°]` vertical (elevation) screen field of view:

- `/workspace/calib/cal_01.png` through `calib/cal_12.png`: **12 labeled calibration fixations** whose exact visual target coordinates `[azimuth_deg, elevation_deg]` are given in `/workspace/calibration.json`.
- `/workspace/queries/q_01.png` through `queries/q_36.png`: **36 held-out test fixations** (listed in `/workspace/calibration.json`) whose gaze target angles you must decode.

Note: Realistic head and camera-mount translation occurs between frames, so the absolute pixel position of the eye varies substantially across the `400x260` image. Accurate gaze decoding therefore requires head-translation-invariant ocular geometry (`1°` of visual gaze shift corresponds to roughly `1.1` pixels in the eye image).

## Task

Calibrate the eye-to-gaze mapping from the 12 labeled calibration images and decode the exact 2D gaze target coordinates `[azimuth_deg, elevation_deg]` (in degrees) for all **36** held-out query fixations (`q_01` through `q_36`).

## Output Format

Write `/workspace/answer.json` with the exact structure:

```json
{
  "queries": {
    "q_01": [-12.0, 8.1],
    "q_02": [14.0, -4.9]
  }
}
```

Rules:
- Top-level JSON object must contain only the key `"queries"`, mapping exact keys `"q_01"` through `"q_36"` (36 keys).
- Each value must be a 2-element list `[azimuth_deg, elevation_deg]` of finite non-boolean numbers within `[-30.0, 30.0] x [-25.0, 25.0]`.
- Standard JSON only (no `NaN`/`Infinity`, no duplicate keys).

## Verification Criteria

Your submission receives reward `1` if and only if:
1. Every one of the 36 held-out fixations (`q_01`..`q_36`) has Euclidean angular error `sqrt((az_pred - az_gt)^2 + (el_pred - el_gt)^2) <= 2.5` degrees, AND
2. The mean Euclidean angular error across all 36 fixations is `<= 1.25` degrees.
