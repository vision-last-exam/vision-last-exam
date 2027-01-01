# Cross-Modal Same-Section H&E Brightfield to Pan-Leukocyte (CD45) Immunofluorescence 5-DoF Registration

## Workspace

In `/workspace/`, you are given same-section co-registered dual-modality colorectal histopathology imagery (listed in `/workspace/manifest.json`):

- `/workspace/he/he_01.png` through `he_16.png`: **16 shuffled** circular `240 × 240` RGB brightfield Hematoxylin & Eosin (H&E) histopathology discs (~`4.2 µm/px` nominal with independent per-disc `±8%` scale jitter; circular mask radius `114 px` centered at `(120, 120)`, black outside). Each H&E disc has been independently rotated to an arbitrary continuous angle and Lab-equalized in global stain chromaticity across slides.
- `/workspace/mif/mif_01.png` through `mif_16.png`: **16 independently shuffled** circular `104 × 104` single-marker pan-leukocyte (`CD45`) darkfield immunofluorescence sub-ROIs (rendered in the perceptually uniform `viridis` colormap; circular mask radius `48 px` centered at `(52, 52)`, black outside) acquired from the **exact same FFPE tissue section** prior to H&E staining.

### Modality Semantics

- **Brightfield H&E (`he_01`..`he_16`):** Standard transmissive optical staining of colorectal tissue where all cell nuclei stain violet-purple (Hematoxylin) and cytoplasm, collagenous stroma, and smooth-muscle bundles stain varying shades of pink (Eosin), while glandular lumens and micro-clefts appear bright pale/white.
- **Single-Marker Pan-Leukocyte Immunofluorescence (`mif_01`..`mif_16`):** Darkfield molecular fluorescence mapping **CD45** (pan-leukocyte membrane antigen, after autofluorescence subtraction and sensor dark-current offset, mapped to `viridis` from dark indigo = low signal to bright yellow-green = high signal):
  - **Bright (`viridis` teal / green / yellow):** Immune-cell infiltrates (**CD45+ leukocytes**): lymphoid follicles/aggregates, lamina propria interstitial corridors weaving between colonic crypts, and peritumoral immune bands flanking invasive tumor margins.
  - **Dark (`viridis` deep purple / near-black):** Epithelial colonic crypts, solid adenocarcinoma nests/nodules, smooth-muscle bundles (`SMA`), acellular collagen stroma, and glandular lumens remain dark (nuclear Hoechst/DAPI, epithelial Pan-CK, proliferative Ki-67, and smooth-muscle SMA are excluded), so crypt rings and tumor islands appear primarily as negative-space cutouts framed by glowing CD45+ immune networks.

### Unknown 5-DoF Geometric Transform

Each fluorescence sub-ROI `mif_i` was extracted from **exactly one** H&E disc `he_k`'s co-registered tissue footprint (forming an exact 1-to-1 bijection between `mif_01`..`mif_16` and `he_01`..`he_16`) under an unknown 5-DoF transform:
1. **H&E disc identity** (`he_id` in `"he_01"`..`"he_16"`, exact 1-to-1 bijection),
2. **Interior off-center localization** `center = [cx, cy]` inside the `240 × 240` H&E disc (the sub-ROI circular footprint lies completely within the H&E disc),
3. **Chirality reflection** `flip` (`true` or `false`, balanced across the 16 queries),
4. **Continuous clockwise alignment rotation** `angle_deg` in `[0, 360)`, and
5. **Unknown relative scale jitter** `s` in `[0.90, 1.10]` (H&E pixels per fluorescence pixel — an unscored nuisance variation).

## Coordinate, Flip & Rotation Convention

Image pixel coordinates use origin `(0, 0)` at the top-left corner, with `x` increasing rightward and `y` increasing downward.

For a fluorescence sub-ROI `mif_i` (center `(52, 52)`) aligned to H&E disc `he_k` at center `(cx, cy)` with chirality `flip`, clockwise rotation `angle_deg` in `[0, 360)`, and nuisance relative scale `s` near `1.0`:
- Apply the **horizontal flip first** (if `flip` is `true`), then rotate **clockwise by `angle_deg`**, then place at `(cx, cy)`.
- Explicitly, letting `(u, v) = (x_m - 52, y_m - 52)` and `θ = radians(angle_deg)`:
  - `u' = -u` if `flip` is `true`, else `u`
  - `x_h = cx + s * (u' * cos(θ) - v * sin(θ))`
  - `y_h = cy + s * (u' * sin(θ) + v * cos(θ))`
  *(For example, with `flip = false`, `angle_deg = 90`, and `s = 1.0`, the upward vector `(0, -20)` in `mif_i` maps to the rightward vector `(+20, 0)` in `he_k`. With `flip = true`, `angle_deg = 90`, and `s = 1.0`, the rightward vector `(+20, 0)` in `mif_i` first reflects to `(-20, 0)` and then rotates clockwise by `90°` to the upward vector `(0, -20)` in `he_k`.)*

## Task

For every fluorescence sub-ROI `mif_01` through `mif_16`, determine:
1. `he_id`: the exact matching H&E disc ID (`"he_01"` through `"he_16"`, exact 1-to-1 bijection — each H&E ID must appear exactly once),
2. `center`: `[cx, cy]` in pixels (`0 <= cx <= 240`, `0 <= cy <= 240`) of the sub-ROI center inside that H&E disc,
3. `flip`: strict JSON boolean (`true` or `false`) indicating whether a horizontal reflection precedes the clockwise rotation, and
4. `angle_deg`: continuous clockwise alignment angle in `[0, 360)` degrees.

## Output Format

Write `/workspace/answer.json` as a regular UTF-8 JSON file of at most 1 MiB. Its sole top-level key `"alignments"` must map exact keys `"mif_01"` through `"mif_16"` to objects with exact keys `"he_id"`, `"center"`, `"flip"`, and `"angle_deg"`:

```json
{
  "alignments": {
    "mif_01": {"he_id": "he_01", "center": [120.0, 120.0], "flip": false, "angle_deg": 45.0}
  }
}
```

Rules:
- `"he_id"` must be one of `"he_01"`..`"he_16"`, and the 16 assignments must form a valid 1-to-1 bijection (no duplicate or missing H&E IDs).
- `"center"` must be a 2-element list `[cx, cy]` of finite JSON numbers with `0 <= cx <= 240` and `0 <= cy <= 240`.
- `"flip"` must be a strict JSON boolean (`true` or `false`, not `0`/`1` or strings).
- `"angle_deg"` must be a finite JSON number with `0 <= angle_deg < 360`.
- Standard JSON only: no booleans as numbers, no `NaN`/`Infinity`, no duplicate or whitespace-colliding keys.

## Scoring

- Binary reward (`1` or `0`).
- Reward is `1` if and only if **all 16** queries pass simultaneously:
  1. `"he_id"` matches the ground-truth H&E disc (exact 16-of-16 bijection),
  2. `"flip"` matches the ground-truth chirality boolean exactly,
  3. Euclidean distance `hypot(cx_pred - cx_gt, cy_pred - cy_gt) <= 18.0` pixels (inclusive, exact comparison before rounding), and
  4. Circular angular difference `min(|angle_pred - angle_gt|, 360 - |angle_pred - angle_gt|) <= 15.0` degrees (inclusive, exact comparison before rounding).
- Otherwise reward is `0`.
