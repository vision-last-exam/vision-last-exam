# Cross-Modal Bare-Earth Airborne LiDAR (RRIM) to Forest-Canopy Aerial Optical 5-DoF Registration

## Workspace

In `/workspace/`, you are given co-registered dual-modality remote-sensing imagery over densely forested Appalachian Plateau valleys (listed in `/workspace/manifest.json`):

- `/workspace/optical/opt_01.png` through `opt_16.png`: **16 shuffled** circular `240 × 240` RGB peak-summer aerial optical discs (USDA NAIP, ~`3.80 m/px` nominal with independent per-disc `±8%` scale jitter; circular mask radius `114 px` centered at `(120, 120)`, black outside). Each optical disc has been independently rotated to an arbitrary continuous azimuth, so **there is no fixed north-up or sun-direction prior** across scenes.
- `/workspace/lidar/lidar_01.png` through `lidar_16.png`: **16 independently shuffled** circular `132 × 132` RGB bare-earth airborne LiDAR **Red Relief Image Map (RRIM)** sub-ROIs (circular mask radius `61 px` centered at `(66, 66)`, black outside).

### Modality Semantics

- **NAIP Optical (`opt_01`..`opt_16`):** Dense leaf-on summer deciduous and conifer forest canopy obscures the bare ground surface beneath. Pixel brightness and color vary strongly with tree species albedo, crown texture, and canopy shadows, while macro-scale bare-earth geomorphology (winding incised ravines, dendritic tributary hollows, concave headwater bowls, convex ridge noses, and opposing sunlit/shaded valley walls) manifests subtly through the canopy drape.
- **Bare-Earth LiDAR RRIM (`lidar_01`..`lidar_16`):** Rendered strictly from laser ground-return elevations (USGS 3DEP 2 m DTM) penetrating the forest canopy, using an **isotropic (rotation- and reflection-invariant) Chiba-style Red Relief Image Map** with **zero directional hillshade**:
  - **Bright pale-gray to white:** convex ridges, spurs, and plateau crests (positive multi-scale Topographic Position Index).
  - **Dark gray to near-black:** concave incised ravines, stream valleys, and hollows (negative multi-scale TPI).
  - **Vivid red saturation:** steep bare-earth slope magnitude (`|∇z|`), independent of slope compass aspect.

### Unknown 5-DoF Geometric Transform

Each LiDAR RRIM sub-ROI `lidar_i` was extracted from **exactly one** optical disc `opt_k`'s co-registered bare-earth terrain footprint (forming an exact 1-to-1 bijection between `lidar_01`..`lidar_16` and `opt_01`..`opt_16`) under an unknown 5-DoF transform:
1. **Optical disc identity** (`optical_id` in `"opt_01"`..`"opt_16"`, exact 1-to-1 bijection),
2. **Interior off-center localization** `center = [cx, cy]` inside the `240 × 240` optical disc (the sub-ROI circular footprint lies completely within the optical disc),
3. **Chirality reflection** `flip` (`true` or `false`, balanced across the 16 queries),
4. **Continuous clockwise alignment rotation** `angle_deg` in `[0, 360)`, and
5. **Unknown relative scale jitter** `s` in `[0.92, 1.08]` (optical pixels per LiDAR pixel — an unscored nuisance variation).

## Coordinate, Flip & Rotation Convention

Image pixel coordinates use origin `(0, 0)` at the top-left corner, with `x` increasing rightward and `y` increasing downward.

For a LiDAR sub-ROI `lidar_i` (center `(66, 66)`) aligned to optical disc `opt_k` at center `(cx, cy)` with chirality `flip`, clockwise rotation `angle_deg` in `[0, 360)`, and nuisance relative scale `s` near `1.0`:
- Apply the **horizontal flip first** (if `flip` is `true`), then rotate **clockwise by `angle_deg`**, then place at `(cx, cy)`.
- Explicitly, letting `(u, v) = (x_l - 66, y_l - 66)` and `θ = radians(angle_deg)`:
  - `u' = -u` if `flip` is `true`, else `u`
  - `x_o = cx + s * (u' * cos(θ) - v * sin(θ))`
  - `y_o = cy + s * (u' * sin(θ) + v * cos(θ))`
  *(For example, with `flip = false`, `angle_deg = 90`, and `s = 1.0`, the upward vector `(0, -20)` in `lidar_i` maps to the rightward vector `(+20, 0)` in `opt_k`. With `flip = true`, `angle_deg = 90`, and `s = 1.0`, the rightward vector `(+20, 0)` in `lidar_i` first reflects to `(-20, 0)` and then rotates clockwise by `90°` to the upward vector `(0, -20)` in `opt_k`.)*

## Task

For every bare-earth LiDAR sub-ROI `lidar_01` through `lidar_16`, determine:
1. `optical_id`: the exact matching optical disc ID (`"opt_01"` through `"opt_16"`, exact 1-to-1 bijection — each optical ID must appear exactly once),
2. `center`: `[cx, cy]` in pixels (`0 <= cx <= 240`, `0 <= cy <= 240`) of the LiDAR sub-ROI center inside that optical disc,
3. `flip`: strict JSON boolean (`true` or `false`) indicating whether a horizontal reflection precedes the clockwise rotation, and
4. `angle_deg`: continuous clockwise alignment angle in `[0, 360)` degrees.

## Output Format

Write `/workspace/answer.json` as a regular UTF-8 JSON file of at most 1 MiB. Its sole top-level key `"alignments"` must map exact keys `"lidar_01"` through `"lidar_16"` to objects with exact keys `"optical_id"`, `"center"`, `"flip"`, and `"angle_deg"`:

```json
{
  "alignments": {
    "lidar_01": {"optical_id": "opt_01", "center": [120.0, 120.0], "flip": false, "angle_deg": 45.0}
  }
}
```

Rules:
- `"optical_id"` must be one of `"opt_01"`..`"opt_16"`, and the 16 assignments must form a valid 1-to-1 bijection (no duplicate or missing optical IDs).
- `"center"` must be a 2-element list `[cx, cy]` of finite JSON numbers with `0 <= cx <= 240` and `0 <= cy <= 240`.
- `"flip"` must be a strict JSON boolean (`true` or `false`, not `0`/`1` or strings).
- `"angle_deg"` must be a finite JSON number with `0 <= angle_deg < 360`.
- Standard JSON only: no booleans as numbers, no `NaN`/`Infinity`, no duplicate or whitespace-colliding keys.

## Scoring

- Binary reward (`1` or `0`).
- Reward is `1` if and only if **all 16** LiDAR queries pass simultaneously:
  1. `"optical_id"` matches the ground-truth optical disc (exact 16-of-16 bijection),
  2. `"flip"` matches the ground-truth chirality boolean exactly,
  3. Euclidean distance `hypot(cx_pred - cx_gt, cy_pred - cy_gt) <= 18.0` pixels (inclusive, exact comparison before rounding), and
  4. Circular angular difference `min(|angle_pred - angle_gt|, 360 - |angle_pred - angle_gt|) <= 15.0` degrees (inclusive, exact comparison before rounding).
- Otherwise reward is `0`.
