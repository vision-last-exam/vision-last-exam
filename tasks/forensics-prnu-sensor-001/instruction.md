# Forensics: Blind CMOS Silicon PRNU Source Attribution & Geometric Inversion

You are performing digital image forensics on **12 real-world evidence photographs** (`/workspace/evidence/E01.png` through `/workspace/evidence/E12.png`, each `384×384` lossless 8-bit grayscale PNG, EXIF-stripped) captured by **4 physically distinct, identical-generation Apple iPhone 5 / 5c cameras** (`CAM_01`, `CAM_02`, `CAM_03`, `CAM_04`, all using the same non-OIS `3264×2448` Sony IMX145 BSI CMOS sensor architecture and Apple A6 ISP).

To characterize each physical sensor's unique silicon Photo-Response Non-Uniformity (PRNU) multiplicative noise fingerprint, you are provided **16 flat-field calibration frames per camera** (`640×640` lossless 8-bit grayscale PNGs, cropped from the exact same central `640×640` native silicon sensor window in fixed native sensor pixel coordinates):
- `/workspace/flatfields/CAM_01/flat_01.png` .. `flat_16.png`
- `/workspace/flatfields/CAM_02/flat_01.png` .. `flat_16.png`
- `/workspace/flatfields/CAM_03/flat_01.png` .. `flat_16.png`
- `/workspace/flatfields/CAM_04/flat_01.png` .. `flat_16.png`

## Geometric Forward Model

Let the `640×640` native sensor calibration window have pixel-center coordinates `(x, y)` with `x ∈ [0, 639]` rightward and `y ∈ [0, 639]` downward. Let each `384×384` evidence image `Q(u, v)` have pixel-center coordinates `u ∈ [0, 383]` rightward, `v ∈ [0, 383]` downward, and center `(c_q, c_q) = (191.5, 191.5)`.

Each evidence photograph `E01..E12` was generated from an unseen real natural photograph `S(x, y)` captured on the same `640×640` native sensor window of one of the four cameras (`camera_id ∈ {"CAM_01", "CAM_02", "CAM_03", "CAM_04"}`) by applying an exact 2D similarity transform followed by an optional horizontal mirror:

1. **Rotation + Isotropic Zoom about Sensor Center `(cx, cy)`:**
   A sensor point `(x, y)` maps to pre-mirror evidence coordinates `(u', v')` via a counter-clockwise (CCW) rotation by `angle_deg ∈ [0, 360)` and isotropic magnification `scale ∈ [0.90, 1.14]`:
   ```
   u' = 191.5 + scale * ( cos(θ) * (x - cx) + sin(θ) * (y - cy))
   v' = 191.5 + scale * (-sin(θ) * (x - cx) + cos(θ) * (y - cy))
   ```
   where `θ = angle_deg * π / 180` (with `y` pointing downward, positive `angle_deg` rotates image content counter-clockwise, matching `cv2.getRotationMatrix2D`).
   Each image's rotation consists of a cardinal `90°` increment plus a continuous straightening tilt within `[-3.5°, +3.5°]`, i.e. `angle_deg = (90 * k + tilt) mod 360` for `k ∈ {0, 1, 2, 3}` and `tilt ∈ [-3.5°, +3.5°]`.
   The crop center `(cx, cy)` is always strictly inside `[0, 640) × [0, 640)` such that all four corners of the `384×384` evidence frame fall strictly inside the `640×640` calibration window.
2. **Optional Horizontal Mirror (`mirrored ∈ {false, true}`):**
   - If `mirrored` is `false`: `(u, v) = (u', v')`.
   - If `mirrored` is `true`: `(u, v) = (383 - u', v')` (left-right flip applied after rotation and zoom).

Notice that `(cx, cy)` always maps to the exact center `(191.5, 191.5)` of the evidence image regardless of `angle_deg`, `scale`, or `mirrored`, and that `camera_id`, `mirrored`, `angle_deg` (mod 360), `scale`, and `(cx, cy)` are uniquely determined by the sub-pixel silicon PRNU pattern.

## Required Output

For every evidence image `E01` through `E12`, determine:
- `camera_id`: `"CAM_01"`, `"CAM_02"`, `"CAM_03"`, or `"CAM_04"`
- `mirrored`: boolean (`true` or `false`)
- `angle_deg`: float in `[0, 360)` (CCW rotation angle in degrees before optional horizontal mirror)
- `scale`: float in `[0.90, 1.14]` (isotropic magnification factor)
- `center_xy`: `[cx, cy]` (sensor-window pixel coordinates in `[0, 640) × [0, 640)`)

Write `/workspace/answer.json` with this exact JSON structure (replace placeholder values with your recovered estimates):

```json
{
  "evidence": {
    "E01": {
      "camera_id": "CAM_01",
      "mirrored": false,
      "angle_deg": 0.0,
      "scale": 1.0,
      "center_xy": [320.0, 320.0]
    },
    "...": "...",
    "E12": {
      "camera_id": "CAM_04",
      "mirrored": true,
      "angle_deg": 90.0,
      "scale": 1.0,
      "center_xy": [320.0, 320.0]
    }
  }
}
```

## Evaluation

Binary pass/fail (`reward ∈ {0, 1}`): `reward = 1` if and only if `/workspace/answer.json` is valid JSON matching the schema above and **all 12 of 12** evidence images (`E01`..`E12`) simultaneously satisfy:
- Exact `camera_id` match
- Exact `mirrored` boolean match
- Sensor crop center Euclidean error `hypot(cx - gt_cx, cy - gt_cy) <= 2.5` px
- Circular angular error `min(|angle_deg - gt_angle_deg| mod 360, 360 - (|angle_deg - gt_angle_deg| mod 360)) <= 0.6` deg
- Isotropic magnification error `|scale - gt_scale| <= 0.01`
