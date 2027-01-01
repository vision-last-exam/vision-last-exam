# Cross-Modal Martian Daylight Optical (MRO CTX) to Pre-Dawn Nighttime Thermal IR (THEMIS) 5-DoF Registration

## Workspace

In `/workspace/`, you are given geodetically co-registered dual-mission orbital imagery of equatorial Mars (listed in `/workspace/manifest.json`):

- `/workspace/ctx/ctx_01.png` through `ctx_16.png`: **16 shuffled** circular `240 × 240` afternoon daylight visible-wavelength optical discs from the **NASA Mars Reconnaissance Orbiter Context Camera (MRO CTX)** (~`42 m/px` nominal, `~10 km` diameter, resampled from `6 m/px` controlled mosaics with independent per-disc `±8%` scale jitter; circular mask radius `114 px` centered at `(120, 120)`, black outside). Each optical disc has been independently rotated to an arbitrary continuous angle (so apparent solar illumination direction varies independently from disc to disc) and contrast-normalized.
- `/workspace/nir/nir_01.png` through `nir_16.png`: **16 independently shuffled** circular `104 × 104` pre-dawn (~`4 AM` local Martian solar time) **Nighttime Thermal Infrared (`12.57 µm`, Band 9)** sub-ROIs from the **NASA Mars Odyssey THEMIS** instrument (rendered in the perceptually uniform `inferno` thermal colormap; circular mask radius `48 px` centered at `(52, 52)`, black outside).

### Modality Physics

- **Daylight Optical Reflectance (`ctx_01`..`ctx_16`):** Afternoon solar illumination (`~3 PM` local time). Brightness is governed by **directional topographic shading** (one wall of every impact crater, canyon, graben, and mesa casts a deep black shadow while the opposite sun-facing wall shines bright white) combined with **visible surface albedo** (fine windblown dust blankets appear bright; dark basaltic sand and exposed rock appear dark).
- **Pre-Dawn Nighttime Thermal Infrared (`nir_01`..`nir_16`):** Acquired near `4 AM` local Martian time in complete darkness (**zero solar illumination, zero directional shadows**). Radiance (mapped in `inferno` from black/indigo = coldest to orange/yellow/white = warmest) is governed by **surface thermal inertia** (`I = sqrt(k ρ c)`):
  - **Warm / Bright (`inferno` orange / yellow / white):** Exposed bedrock, rocky crater rims, terraced walls, consolidated ejecta blocks, canyon cliff faces, and pit-chain walls retain daytime heat through the Martian night and glow brightly (often forming full symmetric rings around craters or bright streaks along steep rock scarps).
  - **Cold / Dark (`inferno` deep purple / black):** Unconsolidated fine dust blankets, dust-filled crater floors, and loose regolith plains cool rapidly after sunset and appear dark — frequently inverting visible optical brightness polarity relative to CTX.

### Unknown 5-DoF Geometric Transform

Each nighttime thermal-IR sub-ROI `nir_i` was extracted from **exactly one** daylight CTX disc `ctx_k`'s co-registered Martian terrain footprint (forming an exact 1-to-1 bijection between `nir_01`..`nir_16` and `ctx_01`..`ctx_16`) under an unknown 5-DoF transform:
1. **Optical disc identity** (`ctx_id` in `"ctx_01"`..`"ctx_16"`, exact 1-to-1 bijection),
2. **Interior off-center localization** `center = [cx, cy]` inside the `240 × 240` CTX disc (the sub-ROI circular footprint lies completely within the CTX disc),
3. **Chirality reflection** `flip` (`true` or `false`, balanced across the 16 queries),
4. **Continuous clockwise alignment rotation** `angle_deg` in `[0, 360)`, and
5. **Unknown relative scale jitter** `s` in `[0.90, 1.10]` (CTX pixels per thermal-IR pixel — an unscored nuisance variation).

## Coordinate, Flip & Rotation Convention

Image pixel coordinates use origin `(0, 0)` at the top-left corner, with `x` increasing rightward and `y` increasing downward.

For a nighttime thermal-IR sub-ROI `nir_i` (center `(52, 52)`) aligned to CTX disc `ctx_k` at center `(cx, cy)` with chirality `flip`, clockwise rotation `angle_deg` in `[0, 360)`, and nuisance relative scale `s` near `1.0`:
- Apply the **horizontal flip first** (if `flip` is `true`), then rotate **clockwise by `angle_deg`**, then place at `(cx, cy)`.
- Explicitly, letting `(u, v) = (x_n - 52, y_n - 52)` and `θ = radians(angle_deg)`:
  - `u' = -u` if `flip` is `true`, else `u`
  - `x_c = cx + s * (u' * cos(θ) - v * sin(θ))`
  - `y_c = cy + s * (u' * sin(θ) + v * cos(θ))`
  *(For example, with `flip = false`, `angle_deg = 90`, and `s = 1.0`, the upward vector `(0, -20)` in `nir_i` maps to the rightward vector `(+20, 0)` in `ctx_k`. With `flip = true`, `angle_deg = 90`, and `s = 1.0`, the rightward vector `(+20, 0)` in `nir_i` first reflects to `(-20, 0)` and then rotates clockwise by `90°` to the upward vector `(0, -20)` in `ctx_k`.)*

## Task

For every nighttime thermal-IR sub-ROI `nir_01` through `nir_16`, determine:
1. `ctx_id`: the exact matching CTX optical disc ID (`"ctx_01"` through `"ctx_16"`, exact 1-to-1 bijection — each CTX ID must appear exactly once),
2. `center`: `[cx, cy]` in pixels (`0 <= cx <= 240`, `0 <= cy <= 240`) of the sub-ROI center inside that CTX disc,
3. `flip`: strict JSON boolean (`true` or `false`) indicating whether a horizontal reflection precedes the clockwise rotation, and
4. `angle_deg`: continuous clockwise alignment angle in `[0, 360)` degrees.

## Output Format

Write `/workspace/answer.json` as a regular UTF-8 JSON file of at most 1 MiB. Its sole top-level key `"alignments"` must map exact keys `"nir_01"` through `"nir_16"` to objects with exact keys `"ctx_id"`, `"center"`, `"flip"`, and `"angle_deg"`:

```json
{
  "alignments": {
    "nir_01": {"ctx_id": "ctx_01", "center": [120.0, 120.0], "flip": false, "angle_deg": 45.0}
  }
}
```

Rules:
- `"ctx_id"` must be one of `"ctx_01"`..`"ctx_16"`, and the 16 assignments must form a valid 1-to-1 bijection (no duplicate or missing CTX IDs).
- `"center"` must be a 2-element list `[cx, cy]` of finite JSON numbers with `0 <= cx <= 240` and `0 <= cy <= 240`.
- `"flip"` must be a strict JSON boolean (`true` or `false`, not `0`/`1` or strings).
- `"angle_deg"` must be a finite JSON number with `0 <= angle_deg < 360`.
- Standard JSON only: no booleans as numbers, no `NaN`/`Infinity`, no duplicate or whitespace-colliding keys.

## Scoring

- Binary reward (`1` or `0`).
- Reward is `1` if and only if **all 16** nighttime thermal-IR queries pass simultaneously:
  1. `"ctx_id"` matches the ground-truth CTX disc (exact 16-of-16 bijection),
  2. `"flip"` matches the ground-truth chirality boolean exactly,
  3. Euclidean distance `hypot(cx_pred - cx_gt, cy_pred - cy_gt) <= 18.0` pixels (inclusive, exact comparison before rounding), and
  4. Circular angular difference `min(|angle_pred - angle_gt|, 360 - |angle_pred - angle_gt|) <= 15.0` degrees (inclusive, exact comparison before rounding).
- Otherwise reward is `0`.
