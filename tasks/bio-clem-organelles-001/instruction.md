# Correlative Cryo-PALM to FIB-SEM Subcellular Organelle 5-DoF Registration

You are given real-world correlative light and electron microscopy (CLEM) imagery acquired from the same cryofixed mammalian COS-7 cell (HHMI Janelia OpenOrganelle `jrc_cos7-11`). All regions are strictly non-overlapping pure-cytoplasm fields (zero extracellular resin, cell border, or nuclear envelope).

## Workspace Assets

- `/workspace/manifest.json` — lists all 16 FIB-SEM electron microscopy discs and 16 dual-color Cryo-PALM nanoscopy sub-ROIs with their image dimensions.
- `/workspace/em/em_01.png` through `/workspace/em/em_16.png` — **16 independently shuffled** `224 x 224` grayscale circular FIB-SEM fields (~`4.10 um` nominal diameter, ~`20 nm/px`). Heavy-metal electron staining labels **all** cellular ultrastructure indiscriminately: mitochondria (ranging from lighter oval or elongated profiles with visible internal cristae to compact, heavily stained near-black electron-dense bodies), endoplasmic reticulum (ER) sheets/tubules, dark electron-dense endolysosomal/autolysosomal bodies and lipid droplets, glycogen granules, vesicles, and pale vacuoles.
- `/workspace/palm/palm_01.png` through `/workspace/palm/palm_16.png` — **16 independently shuffled** `124 x 124` RGB circular single-molecule Cryo-PALM fluorescence nanoscopy sub-ROIs (~`2.30 um` nominal diameter, ~`20 nm/px`). Fluorescence selectively labels genetically tagged outer mitochondrial membrane protein **TOMM20** (**magenta**, R+B channels) and **ER** (**green**, G channel). Because heavily stained mitochondrial profiles and endolysosomal/autolysosomal compartments containing TOMM20-bearing membranes also appear electron-dense in FIB-SEM, large near-black bodies frequently carry strong magenta fluorescence, whereas other dark bodies (such as unlabeled lipid droplets or lysosomes lacking TOMM20), pale vacuoles, and glycogen clusters emit little or no fluorescence despite appearing prominent in FIB-SEM.

## Correspondence & 5-DoF Transform Convention

Every Cryo-PALM sub-ROI (`palm_01`..`palm_16`) originates wholly inside **exactly one** FIB-SEM disc (`em_01`..`em_16`), forming a strict **1-to-1 bijection** across all 16 pairs. Each `palm_i` differs from its ground-truth footprint inside `em_k` by an unknown **5-DoF similarity + chirality transform**:

1. **Identity (`em_id`)**: exact matching FIB-SEM disc (`"em_01"`..`"em_16"`).
2. **Off-center 2D localization (`center = [cx, cy]`)**: pixel coordinates of the `palm_i` disc center inside the `224 x 224` EM image (strictly interior and off-center).
3. **Cryo-grid chirality (`flip`)**: boolean (`true` or `false`) indicating whether `palm_i` was inverted across the cryo-grid plane and must be mirrored horizontally before rotation.
4. **Continuous alignment angle (`angle_deg`)**: continuous angle in `[0, 360)` degrees.
5. **Unknown relative magnification jitter (nuisance, not scored)**: independent `+/- 8%` per-image scale jitter (`scale` in roughly `[0.86, 1.19]` EM pixels per PALM pixel) mimicking cryo-CLEM shrinkage and calibration drift.

### Exact Algebraic Convention (Flip First, Then Rotate Clockwise)

Image pixel coordinates have origin `(0, 0)` at the top-left corner, `x` increasing rightward, and `y` increasing downward. The exact center of each `124 x 124` Cryo-PALM image is `(61.5, 61.5)`.

To align `palm_i` onto its matching `em_k` using `(center=[cx, cy], flip, angle_deg)` (with `theta = radians(angle_deg)`):
1. **Optional horizontal mirror first**:
   - if `flip` is `false`: `x0 = +(x_p - 61.5)`, `y0 = y_p - 61.5`
   - if `flip` is `true`: `x0 = -(x_p - 61.5)`, `y0 = y_p - 61.5`
2. **Clockwise rotation by `angle_deg` around `(61.5, 61.5)`**:
   - `x1 = x0 * cos(theta) - y0 * sin(theta)`
   - `y1 = x0 * sin(theta) + y0 * cos(theta)`
3. **Scale and translate onto `em_k`**:
   - `x_e = cx + scale * x1`
   - `y_e = cy + scale * y1`

*(Sanity checks: if `flip = false` and `angle_deg = 90`, the upward vector `(0, -10)` in `palm_i` maps to rightward `(+10*scale, 0)` in `em_k`, and the rightward vector `(+10, 0)` maps to downward `(0, +10*scale)`. If `flip = true` and `angle_deg = 90`, mirroring first sends `(+10, 0) -> (-10, 0)` and leaves `(0, -10)` unchanged, so clockwise rotation by `90` degrees sends `(0, -10) -> (+10*scale, 0)` and `(+10, 0) -> (0, -10*scale)`.)*

## Required Output

Write a regular UTF-8 JSON file (`<= 1 MiB`, standard JSON only — no duplicate or whitespace-colliding keys, no `NaN`/`Infinity`, no unpaired surrogates) to `/workspace/answer.json` with sole top-level key `"alignments"`.

`"alignments"` must map exact keys `"palm_01"` through `"palm_16"` to JSON objects with exact keys `"em_id"`, `"center"`, `"flip"`, and `"angle_deg"`:

```json
{
  "alignments": {
    "palm_01": {
      "em_id": "<em_01..em_16>",
      "center": [112.0, 112.0],
      "flip": false,
      "angle_deg": 0.0
    }
  }
}
```

Validation rules:
- `"em_id"`: string in `"em_01"`..`"em_16"`, forming a strict 1-to-1 bijection (every EM disc appears exactly once).
- `"center"`: 2-element list `[cx, cy]` of finite JSON numbers (not booleans/strings) satisfying `0 <= cx <= 224` and `0 <= cy <= 224`.
- `"flip"`: strict JSON boolean (`true` or `false`).
- `"angle_deg"`: finite JSON number (not boolean/string) satisfying `0 <= angle_deg < 360`.

## Scoring

Binary reward (`1` or `0`):
- Reward is **`1`** if and only if `/workspace/answer.json` satisfies all structural and bijection rules AND **all 16** Cryo-PALM sub-ROIs (`palm_01`..`palm_16`) pass simultaneously:
  1. `"em_id"` matches ground truth exactly (16-of-16 bijection),
  2. `"flip"` matches ground truth chirality (`true` or `false`) exactly,
  3. Euclidean center error `hypot(cx_pred - cx_gt, cy_pred - cy_gt) <= 18.0` pixels (`<= 0.36 um`, inclusive, evaluated before rounding), and
  4. Circular angular error `min(|angle_pred - angle_gt|, 360 - |angle_pred - angle_gt|) <= 15.0` degrees (inclusive, evaluated before rounding).
- Otherwise, reward is **`0`**.
