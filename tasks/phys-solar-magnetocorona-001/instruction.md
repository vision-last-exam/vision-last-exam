# Solar Photospheric Magnetogram to EUV Coronal Loop 5-DoF Registration

You are given co-temporal, spacecraft-WCS-co-registered solar observations from NASA's Solar Dynamics Observatory (SDO) spanning 10 independent Solar Cycle 25 epochs (May 2023 to February 2025). Every field captures a distinct, strictly interior-disk multipolar solar active region (`r <= 0.68 R_sun`, zero solar-limb curvature).

## Workspace Assets

- `/workspace/manifest.json` — lists all 16 photospheric magnetogram discs and 16 EUV coronal sub-ROIs with their image dimensions.
- `/workspace/hmi/hmi_01.png` through `/workspace/hmi/hmi_16.png` — **16 independently shuffled** `224 x 224` RGB circular SDO/HMI line-of-sight photospheric magnetograms (~`256 arcsec` nominal diameter, ~`1.25 arcsec/px`, photospheric height `z = 0 km`). A diverging polarity colormap encodes radial magnetic flux `B_z`:
  - **Red**: strong positive (`+B_z`, outward) photospheric magnetic polarity.
  - **Blue**: strong negative (`-B_z`, inward) photospheric magnetic polarity.
  - **Neutral gray**: weak-field quiet-sun photosphere (`B_z ~ 0`).
- `/workspace/aia/aia_01.png` through `/workspace/aia/aia_16.png` — **16 independently shuffled** `124 x 124` RGB circular SDO/AIA `94 A` (Fe XVIII, ~`6.3 MK`) hot extreme-ultraviolet coronal plasma sub-ROIs (~`128 arcsec` nominal diameter, ~`1.13 arcsec/px`, rendered in a log-intensity inferno palette: dark purple/black = faint emission, orange/gold/bright yellow = intense hot EUV coronal loops).

### Physical Relationship Between Modalities

The two instruments probe **vastly different atmospheric heights and physical regimes** of the same 3D magnetic active region:
- Photospheric **HMI `B_z`** maps the magnetic footpoints anchored at the solar surface (`z = 0 km`): intense red (`+B_z`) and blue (`-B_z`) sunspot umbrae and magnetic plage separated by weak-field neutral gray Polarity Inversion Lines (PILs).
- High-temperature **AIA 94 A (Fe XVIII, ~6.3 MK)** suppresses cool transition-region moss on the photosphere and instead illuminates **hot, elevated coronal plasma loop arcades and sheared sigmoids** arching `15,000–80,000 km` high above the surface.
- Consequently, bright AIA 94 A loops **do not sit directly on top of raw `|B_z|` peaks**: sunspot umbrae frequently appear as dark coronal voids, while the brightest glowing 94 A arches span **across the neutral gray gap** linking opposite-polarity (`red <-> blue`) magnetic footpoints. Because positive (`red`) and negative (`blue`) footpoints produce identical unsigned EUV emission, only the 3D magnetic loop connectivity, arcade curvature, sheared sigmoid orientation, and umbra-cavity geometry link the two views.

## Correspondence & 5-DoF Transform Convention

Every AIA 94 A sub-ROI (`aia_01`..`aia_16`) originates wholly inside **exactly one** HMI magnetogram disc (`hmi_01`..`hmi_16`), forming a strict **1-to-1 bijection** across all 16 pairs. Each `aia_i` differs from its ground-truth footprint inside `hmi_k` by an unknown **5-DoF similarity + chirality transform**:

1. **Identity (`hmi_id`)**: exact matching HMI magnetogram disc (`"hmi_01"`..`"hmi_16"`).
2. **Off-center 2D localization (`center = [cx, cy]`)**: pixel coordinates of the `aia_i` disc center inside the `224 x 224` HMI image (strictly interior and off-center).
3. **Chirality (`flip`)**: boolean (`true` or `false`) indicating whether `aia_i` was mirrored horizontally and must be flipped horizontally before rotation.
4. **Continuous alignment angle (`angle_deg`)**: continuous angle in `[0, 360)` degrees.
5. **Unknown relative plate-scale jitter (nuisance, not scored)**: independent `+/- 8%` per-image scale jitter (`scale` in roughly `[0.77, 1.06]` HMI pixels per AIA pixel).

### Exact Algebraic Convention (Flip First, Then Rotate Clockwise)

Image pixel coordinates have origin `(0, 0)` at the top-left corner, `x` increasing rightward, and `y` increasing downward. The exact center of each `124 x 124` AIA image is `(61.5, 61.5)`.

To align `aia_i` onto its matching `hmi_k` using `(center=[cx, cy], flip, angle_deg)` (with `theta = radians(angle_deg)`):
1. **Optional horizontal mirror first**:
   - if `flip` is `false`: `x0 = +(x_a - 61.5)`, `y0 = y_a - 61.5`
   - if `flip` is `true`: `x0 = -(x_a - 61.5)`, `y0 = y_a - 61.5`
2. **Clockwise rotation by `angle_deg` around `(61.5, 61.5)`**:
   - `x1 = x0 * cos(theta) - y0 * sin(theta)`
   - `y1 = x0 * sin(theta) + y0 * cos(theta)`
3. **Scale and translate onto `hmi_k`**:
   - `x_h = cx + scale * x1`
   - `y_h = cy + scale * y1`

*(Sanity checks: if `flip = false` and `angle_deg = 90`, the upward vector `(0, -10)` in `aia_i` maps to rightward `(+10*scale, 0)` in `hmi_k`, and the rightward vector `(+10, 0)` maps to downward `(0, +10*scale)`. If `flip = true` and `angle_deg = 90`, mirroring first sends `(+10, 0) -> (-10, 0)` and leaves `(0, -10)` unchanged, so clockwise rotation by `90` degrees sends `(0, -10) -> (+10*scale, 0)` and `(+10, 0) -> (0, -10*scale)`.)*

## Required Output

Write a regular UTF-8 JSON file (`<= 1 MiB`, standard JSON only — no duplicate or whitespace-colliding keys, no `NaN`/`Infinity`, no unpaired surrogates) to `/workspace/answer.json` with sole top-level key `"alignments"`.

`"alignments"` must map exact keys `"aia_01"` through `"aia_16"` to JSON objects with exact keys `"hmi_id"`, `"center"`, `"flip"`, and `"angle_deg"`:

```json
{
  "alignments": {
    "aia_01": {
      "hmi_id": "<hmi_01..hmi_16>",
      "center": [112.0, 112.0],
      "flip": false,
      "angle_deg": 0.0
    }
  }
}
```

Validation rules:
- `"hmi_id"`: string in `"hmi_01"`..`"hmi_16"`, forming a strict 1-to-1 bijection (every HMI disc appears exactly once).
- `"center"`: 2-element list `[cx, cy]` of finite JSON numbers (not booleans/strings) satisfying `0 <= cx <= 224` and `0 <= cy <= 224`.
- `"flip"`: strict JSON boolean (`true` or `false`).
- `"angle_deg"`: finite JSON number (not boolean/string) satisfying `0 <= angle_deg < 360`.

## Scoring

Binary reward (`1` or `0`):
- Reward is **`1`** if and only if `/workspace/answer.json` satisfies all structural and bijection rules AND **all 16** AIA 94 A sub-ROIs (`aia_01`..`aia_16`) pass simultaneously:
  1. `"hmi_id"` matches ground truth exactly (16-of-16 bijection),
  2. `"flip"` matches ground truth chirality (`true` or `false`) exactly,
  3. Euclidean center error `hypot(cx_pred - cx_gt, cy_pred - cy_gt) <= 18.0` pixels (`<= 22.5 arcsec`, inclusive, evaluated before rounding), and
  4. Circular angular error `min(|angle_pred - angle_gt|, 360 - |angle_pred - angle_gt|) <= 15.0` degrees (inclusive, evaluated before rounding).
- Otherwise, reward is **`0`**.
