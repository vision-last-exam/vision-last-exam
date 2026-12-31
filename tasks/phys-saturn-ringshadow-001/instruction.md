# Saturn Ring-Shadow 3D Solar Elevation Ordering

## Objective

You are given **12** uncropped, radiometrically calibrated `1024x1024` grayscale spacecraft images of Saturn and its main ring system acquired by the **Cassini Imaging Science Subsystem Wide Angle Camera (ISS WAC)** through the `CB2` (`750 nm` continuum) filter:

- `/workspace/obs_01.png` through `/workspace/obs_12.png`

Each image was produced from the official calibrated `I/F` reflectance frame using an identical monotonic `asinh` radiometric stretch (`y = asinh(8 * x / s) / asinh(9.2)` where `s` is the 99th-percentile bright-disk `I/F`) with zero geometric resampling, rotation, or cropping.

Your task is to recover the exact **strictly ascending order** of the 12 observations by **absolute sub-solar ring-plane elevation angle** $|B_{\text{sun}}|$ (the magnitude of the planetocentric latitude of the Sun above or below Saturn's equatorial ring plane, in degrees).

Across the 12 epochs (spanning Saturn's seasonal cycle from near-equinox to near-solstice), $|B_{\text{sun}}|$ increases strictly with a minimum separation of $> 1.5^\circ$ between any two consecutive epochs.

## Physical & Viewing Geometry Notes

- **Confounded viewing covariates:** The 12 observations come from widely varying Cassini orbital geometries and both northern ($B_{\text{sun}} > 0$) and southern ($B_{\text{sun}} < 0$) seasonal hemispheres. Spacecraft ring-plane elevation ($B_{\text{obs}}$, including both sunlit ring faces $B_{\text{obs}} B_{\text{sun}} > 0$ and unlit backlit faces $B_{\text{obs}} B_{\text{sun}} < 0$), spacecraft-to-Saturn range $D$, solar phase angle $\alpha$, and native spacecraft camera roll angle all vary independently of $|B_{\text{sun}}|$.
- **Roll invariance:** Rotating an image by $180^\circ$ maps $(B_{\text{obs}}, B_{\text{sun}}) \mapsto (-B_{\text{obs}}, -B_{\text{sun}})$, leaving $|B_{\text{sun}}|$ and $\operatorname{sign}(B_{\text{obs}} B_{\text{sun}})$ uniquely determined from the image geometry alone.
- **Physical constants (Saturn & Cassini ISS WAC):**
  - Saturn equatorial radius: $R_{\text{eq}} = 60{,}268\text{ km}$
  - Saturn polar radius: $R_{\text{pol}} = 54{,}364\text{ km}$ (polar flattening ratio $f_p = R_{\text{pol}} / R_{\text{eq}} \approx 0.902038$)
  - Main ring radial boundaries from Saturn's center in the equatorial plane ($z = 0$):
    - C-ring: $74{,}500\text{–}92{,}000\text{ km}$ (optically thin)
    - B-ring: $92{,}000\text{–}117{,}580\text{ km}$ (optically thick)
    - Cassini Division: $117{,}580\text{–}122{,}170\text{ km}$ (optically thin gap)
    - A-ring: $122{,}170\text{–}136{,}775\text{ km}$ (moderate optical depth)
  - Cassini ISS WAC calibrated full-frame pixel scale: $\text{IFOV} = 59.749\ \mu\text{rad/pixel}$ (pinhole focal length $f = 1 / \text{IFOV} \approx 16{,}736.7\text{ px}$ at $1024 \times 1024$).
- **3D shadow coupling:** Depending on viewing geometry, $|B_{\text{sun}}|$ is encoded in:
  1. The 3D projection of the multi-band ring shadow (C-ring, opaque B-ring, bright Cassini Division slit, A-ring) onto Saturn's oblate spheroid, and/or
  2. The 3D projection of Saturn's oblate shadow cut across the sunlit ring plane (whose angular width narrows and whose radial tip $r_{\max} = \sqrt{R_{\text{eq}}^2 + R_{\text{pol}}^2 \cot^2 |B_{\text{sun}}|}$ retreats inward inside the A-ring near solstice).

## Required Output Format

Write a single JSON file to `/workspace/answer.json` with a single top-level key `"ordered_ids"` mapping to a 12-element JSON array containing each observation ID (`"obs_01"` through `"obs_12"`) **exactly once**, ordered from **smallest $|B_{\text{sun}}|$** (closest to Saturn equinox) to **largest $|B_{\text{sun}}|$** (closest to Saturn solstice):

```json
{
  "ordered_ids": [
    "<obs_id_smallest_abs_B_sun>",
    "<obs_id_2>",
    "<obs_id_3>",
    "<obs_id_4>",
    "<obs_id_5>",
    "<obs_id_6>",
    "<obs_id_7>",
    "<obs_id_8>",
    "<obs_id_9>",
    "<obs_id_10>",
    "<obs_id_11>",
    "<obs_id_largest_abs_B_sun>"
  ]
}
```

## Grading Criteria

- Binary exact match: **reward = 1** if and only if `/workspace/answer.json` is valid strict JSON with solely the key `"ordered_ids"` and its 12-element list matches the ground-truth strictly ascending $|B_{\text{sun}}|$ ordering at all 12 positions; **reward = 0** otherwise.
- Missing files, malformed JSON, duplicate keys, extra keys, non-standard JSON numbers (`NaN`/`Infinity`), duplicate/missing IDs, or wrong types score **0**.
