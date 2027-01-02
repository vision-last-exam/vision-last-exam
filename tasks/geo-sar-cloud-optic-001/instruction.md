You are given cross-modal orbital remote sensing circular apertures covering 15 distinct alpine, canyon, glacier, and volcanic terrains worldwide:

- `/workspace/references/ref_01_parent.png`, `ref_01_query.png`, `ref_02_parent.png`, `ref_02_query.png`, and `/workspace/references/reference_annotations.json`: two labeled example pairs showing a `384 x 384` circular North-up Copernicus Sentinel-2 L2A true-color RGB optical disc (`parent`) with natural partial cumulus cloud cover and cloud shadows paired with a `128 x 128` circular cloud-penetrating Copernicus Sentinel-1 RTC C-band Synthetic Aperture Radar VV backscatter sub-ROI (`query`), together with the exact ground-truth `(center_x, center_y, rotation_deg, scale)` convention.
- `/workspace/optical/optical_01.png` .. `optical_13.png` (384 x 384 circular RGB PNG): 13 blind North-up Sentinel-2 optical terrain discs with natural partial cloud cover and cloud shadows, aspect-corrected locally by `cos(latitude)`.
- `/workspace/sar/sar_01.png` .. `sar_13.png` (128 x 128 circular grayscale PNG): 13 independently shuffled blind Sentinel-1 C-band SAR backscatter sub-ROIs. Because C-band microwave radar penetrates clouds without occlusion, each SAR disc reveals continuous underlying ridge, valley, glacier, and crater geometry across an off-center circular interior sub-region of one unique optical disc (30% to 38% of the parent diameter, varying independently per site) at an arbitrary azimuth rotation in `[0, 360)` degrees.

Coordinate and rotation convention as demonstrated in `/workspace/references/reference_annotations.json`:
- `center_x` and `center_y` are the pixel coordinates of the SAR disc center inside its matched `384 x 384` optical parent disc (`x` increases right from 0, `y` increases downward from 0).
- `rotation_deg` is the counter-clockwise rotation angle in `[0, 360)` degrees matching `M = cv2.getRotationMatrix2D((center_x, center_y), rotation_deg, scale)` with translation shifted so `(center_x, center_y)` maps to the `128 x 128` query center `(63.5, 63.5)`.

For each blind SAR disc `sar_01.png` through `sar_13.png`, determine its unique matched `parent` optical disc (`optical_01.png` .. `optical_13.png`, forming a one-to-one bijection), `center_x`, `center_y`, and `rotation_deg`.

Write your predictions to `/workspace/answer.json` using this exact JSON schema with all 13 keys required and each `optical_XX.png` used exactly once:

```json
{
  "matches": {
    "sar_01.png": {
      "parent": "<optical_filename>",
      "center_x": 165.0,
      "center_y": 212.0,
      "rotation_deg": 210.0
    },
    "sar_02.png": {
      "parent": "<optical_filename>",
      "center_x": 228.5,
      "center_y": 148.0,
      "rotation_deg": 65.0
    }
  }
}
```

Verification rule: strict binary `{0, 1}`. You receive reward `1` if and only if `/workspace/answer.json` is valid strict JSON with no duplicate or whitespace-colliding keys and no non-standard numeric constants, forms a valid 13-to-13 bijection over all `sar_01.png` .. `sar_13.png` and `optical_01.png` .. `optical_13.png`, and every site matches the exact ground-truth `parent` with Euclidean center error `<= 18.0` px and circular rotation error `<= 12.0` deg.
