# Locate all subsurface defects in real step-heating thermography bands

`/workspace/thermo_bands/` contains 30 co-registered grayscale PNG bands (`band_00.png` through `band_29.png`, each 480 rows × 640 columns, uint16) from a real active step-heating thermography inspection of a carbon-fibre-reinforced polymer (CFRP) laminate specimen. Each band is a different thermal post-processing feature (PCT components, PPT, kurtosis, skewness, and TSR coefficients) of the same specimen pose; pixel values are linearly normalized per band. The specimen is tilted in the image. It contains multiple artificial defects; in this task, focus on the **four defects that produce strong dark indications** (local intensity clearly below the surrounding plate) in `band_16.png` (the band with 0-based index 16).

Coordinates: use zero-based image pixel indices, with x (column) increasing to the right and y (row) increasing downward; the coordinate of a defect is the mean `(x, y)` index of its segmented pixels. The four target defects are compact regions roughly 10–30 pixels across and appear as strong dark localized anomalies in `band_16.png`; other bands may show them faintly or with reversed contrast. Ignore the background, plate edges, faint texture, and other low-contrast indications.

Write `/workspace/answer.json` with this exact schema:

```json
{
  "defects": [[<x>, <y>], [<x>, <y>], ...]
}
```

Requirements:

- Top-level object has exactly one key `"defects"`, whose value is an array of exactly 4 two-element arrays of finite numbers `[x, y]` in pixel coordinates.
- The order of the 4 entries does not matter.
- Scoring is binary: each predicted centre must be matched one-to-one to a ground-truth defect centre within Euclidean distance **8.0 pixels**; all 4 must match.
- Every coordinate must lie inside the image bounds (`0 <= x < 640`, `0 <= y < 480`).
- Do not add extra keys, comments, strings, booleans, null values, or non-finite numbers.
