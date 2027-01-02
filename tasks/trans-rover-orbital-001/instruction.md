# Mars 2020 Perseverance Ground-to-Orbital 3D Visual Localization (`trans-rover-orbital-001`)

## Scenario

During surface exploration of Jezero Crater on Mars, the NASA **Mars 2020 Perseverance** rover acquires full `360°` mast-mounted Navigation Camera (`NAVCAM_LEFT`, mounted ~`1.9 m` above the ground) panoramas at spatially separated traverse stops. Prior to landing, the Mars Reconnaissance Orbiter (**MRO HiRISE**) mapped the entire crater from nadir orbit.

Your workspace (`/workspace`) contains **24 RGB PNG images** from **12 spatially disjoint rover stops** (all pairwise distances `>= 485 m`, zero orbital overlap):

- **12 gravity-leveled `360°` cylindrical ground panoramas:** `pano_01.png` through `pano_12.png` (`1800 × 160` px, isotropic angular scale **`0.20°/px`**).
  - Horizontally, each panorama spans a full seamless `360.0°` around the horizon (`x = 0` wraps continuously to `x = 1800`), increasing **clockwise in azimuth from left to right** (moving right by `Δx` pixels increases compass azimuth by `+0.20 × Δx` degrees; `450` px = `+90°` clockwise).
  - Vertically, each panorama is gravity-leveled to the true local Martian horizon across elevation **`+8.0°` (top row) down to `-24.0°` (bottom row)** (`0°` true horizon lies at row `y = 40`). Black regions near the top edge reflect uncaptured sky above the rover's mast-tilt scan envelope.
  - The 12 panoramas were acquired across diverse **morning, midday, and afternoon** local Martian solar times and diverse unknown rover chassis headings (`yaw`), so neither solar shadow direction nor visible rover deck hardware indicates True North.
  - Each panorama has been independently cyclically rolled horizontally so that its **horizontal center meridian (`x = 900` px)** points toward an unknown True Geographic compass azimuth **`center_azimuth_deg ∈ [0, 360)`**.
- **12 North-up nadir orbital orthomosaic patches:** `sat_01.png` through `sat_12.png` (`704 × 704` px at **`0.50 m/px`** = `352 m × 352 m`).
  - Every patch is oriented strictly **North-up** (`top = True North 0°`, `right = True East 90°`, `bottom = True South 180°`, `left = True West 270°`).
  - The rover's exact camera stop sits at the **geometric center `(x = 352, y = 352)`** of its matching orbital patch. Because the HiRISE mosaic was acquired prior to landing, neither the rover nor its wheel tracks appear in the satellite imagery.

The two sets (`pano_01`–`pano_12` and `sat_01`–`sat_12`) have been **independently shuffled** and form an exact **1-to-1 bijection** across the 12 stops.

## Task

For every ground panorama `pano_01` through `pano_12`:

1. Identify the unique matching orbital patch `sat_id` (`"sat_01"`–`"sat_12"`, forming a 1-to-1 bijection).
2. Determine the True Geographic compass azimuth **`center_azimuth_deg`** (in degrees clockwise from True North, strictly in `[0, 360)`) faced by the **horizontal center column (`x = 900`)** of `pano_XX.png`:
   - `0.0` = center column looks **North** (straight UP toward the top edge of `sat_YY.png`)
   - `90.0` = center column looks **East** (straight RIGHT toward the right edge of `sat_YY.png`)
   - `180.0` = center column looks **South** (straight DOWN toward the bottom edge of `sat_YY.png`)
   - `270.0` = center column looks **West** (straight LEFT toward the left edge of `sat_YY.png`)

Equivalently, a surface landmark appearing at horizontal pixel column `x` in `pano_XX.png` lies along bearing `(center_azimuth_deg + 0.20 * (x - 900)) mod 360` clockwise from North starting from the center `(352, 352)` of `sat_YY.png`.

## Output Format

Write your final answer to `/workspace/answer.json` with this exact JSON schema (no extra keys, no duplicate keys, finite numbers strictly in `[0, 360)`):

```json
{
  "matches": {
    "pano_01": {
      "sat_id": "sat_01",
      "center_azimuth_deg": 45.0
    },
    "pano_02": {
      "sat_id": "sat_02",
      "center_azimuth_deg": 225.0
    }
  }
}
```

Include all 12 keys `pano_01` through `pano_12` inside `"matches"`. (The two entries above are illustrative placeholders only.)

## Grading

Binary reward (`1` or `0`):
- **`1`** if and only if `/workspace/answer.json` is valid strict JSON matching the schema above, all 12 `sat_id` assignments form the exact ground-truth 1-to-1 bijection (`12/12`), **and** every `center_azimuth_deg` is within **`<= 15.0` degrees** circular angular error (inclusive) of the NASA JPL hardware `CAHVORE` and rover attitude quaternion ground truth.
- **`0`** otherwise.
