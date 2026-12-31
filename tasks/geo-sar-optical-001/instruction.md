## Task

**Cross-Modal X-Band SAR Radar to Optical Satellite 4-DoF Similarity Registration**

For every SAR sub-patch `sar_01` through `sar_16`, determine:
1. `optical_id`: the exact matching optical scene ID (`"opt_01"` through `"opt_16"`, exact 1-to-1 bijection — each optical ID must appear exactly once),
2. `center`: `[cx, cy]` in pixels (`0 <= cx <= 360`, `0 <= cy <= 360`) of the SAR sub-patch center inside that optical scene,
3. `angle_deg`: the continuous clockwise alignment angle in `[0, 360)` degrees, and
4. `scale`: the continuous relative scale (optical pixels per SAR pixel, `0 < scale <= 4.0`).

## Inputs

In `/workspace/`, you are given multi-sensor Earth-observation imagery over urban and industrial neighborhoods (listed in `/workspace/manifest.json`):

- `/workspace/optical/opt_01.png` through `opt_16.png`: **16 shuffled** north-up `360 × 360` RGB optical satellite scenes at **0.80 m/pixel** ground sampling distance (`288 m × 288 m` footprint).
- `/workspace/sar/sar_01.png` through `sar_16.png`: **16 independently shuffled** `176 × 176` grayscale X-band Synthetic Aperture Radar (SAR) backscatter sub-patches.

Each SAR sub-patch `sar_i` was extracted from **exactly one** optical scene's co-registered SAR footprint (forming an exact 1-to-1 bijection between `sar_01`..`sar_16` and `opt_01`..`opt_16`) under an **unknown 4-DoF similarity transform**:
- unknown interior center `(cx, cy)` inside the `360 × 360` optical scene,
- unknown continuous clockwise alignment angle `angle_deg` in `[0, 360)`, and
- unknown continuous relative scale `scale` in `[0.84, 1.22]` (**optical pixels per SAR pixel**, i.e., each SAR sub-patch was sampled at an unknown ground sampling distance between `0.67 m/px` and `0.98 m/px`).

Note that oblique airborne SAR exhibits multiplicative speckle, non-monotonic radar-to-optical contrast reversal (e.g., dark specular roofs/water, bright double-bounce wall reflections), radar shadows, and building layover along both north-looking and south-looking passes.

## Requirements

### Coordinate, Rotation & Scale Convention

Image pixel coordinates use origin `(0, 0)` at the top-left corner, with `x` increasing rightward and `y` increasing downward.

For a SAR sub-patch `sar_i` (center `(88, 88)`) matched to optical scene `opt_k` at center `(cx, cy)`, clockwise rotation `angle_deg` in `[0, 360)`, and relative scale `scale` (optical pixels per SAR pixel):
- Scaling `sar_i` by `scale` and rotating it **clockwise by `angle_deg`** aligns its features with north-up `opt_k`.
- Explicitly, letting `θ = radians(angle_deg)`, a pixel `(x_s, y_s)` in `sar_i` maps to optical pixel `(x_o, y_o)` in `opt_k` via:
  - `x_o = cx + scale * ((x_s - 88) * cos(θ) - (y_s - 88) * sin(θ))`
  - `y_o = cy + scale * ((x_s - 88) * sin(θ) + (y_s - 88) * cos(θ))`
  *(For example, `angle_deg = 90` and `scale = 1.1` means the upward vector `(0, -10)` in `sar_i` maps to the rightward vector `(+11, 0)` in `opt_k`, so a `176 × 176` SAR patch covers a `193.6 × 193.6` optical-pixel square.)*

## Output Format

Write `/workspace/answer.json` as a regular UTF-8 JSON file of at most 1 MiB. Its sole top-level key `"queries"` must map exact keys `"sar_01"` through `"sar_16"` to objects with exact keys `"optical_id"`, `"center"`, `"angle_deg"`, and `"scale"`:

```json
{
  "queries": {
    "sar_01": {"optical_id": "opt_01", "center": [180.0, 180.0], "angle_deg": 45.0, "scale": 1.0}
  }
}
```

Rules:
- `"optical_id"` must be one of `"opt_01"`..`"opt_16"`, and the 16 assignments must form a valid 1-to-1 bijection (no duplicate or missing optical IDs).
- `"center"` must be a 2-element list `[cx, cy]` of finite JSON numbers within `[0, 360] × [0, 360]`.
- `"angle_deg"` must be a finite JSON number with `0 <= angle_deg < 360`.
- `"scale"` must be a finite JSON number with `0 < scale <= 4.0`.
- Standard JSON only: no booleans as numbers, no `NaN`/`Infinity`, no duplicate or whitespace-colliding keys.

## Scoring

- Binary reward (`1` or `0`).
- Reward is `1` if and only if **all 16** SAR queries pass simultaneously:
  1. `"optical_id"` matches the ground-truth optical scene (exact 16-of-16 bijection),
  2. Euclidean distance `hypot(cx_pred - cx_gt, cy_pred - cy_gt) <= 20.0` pixels (inclusive, exact comparison before rounding),
  3. Circular angular difference `min(|angle_pred - angle_gt|, 360 - |angle_pred - angle_gt|) <= 8.0` degrees (inclusive, exact comparison before rounding), and
  4. Absolute scale error `|scale_pred - scale_gt| <= 0.06` (inclusive, exact comparison before rounding).
- Otherwise reward is `0`.
