You are given cross-modal remote sensing circular apertures covering 15 distinct densely forested mountain catchments:

- `/workspace/references/ref_01_parent.png`, `ref_01_query.png`, `ref_02_parent.png`, `ref_02_query.png`, and `/workspace/references/reference_annotations.json`: two labeled example pairs showing a `256 x 256` circular North-up leaf-on USDA NAIP RGB aerial orthophoto (`parent`, dense forest canopy) paired with a `128 x 128` circular USGS 3DEP bare-earth LiDAR multidirectional terrain hillshade sub-ROI (`query`, vegetation stripped away), together with the exact ground-truth `(center_x, center_y, rotation_deg, scale)` convention.
- `/workspace/ortho/ortho_01.png` .. `ortho_13.png` (256 x 256 circular RGB PNG): 13 blind North-up leaf-on dense-forest aerial orthophotos.
- `/workspace/lidar/lidar_01.png` .. `lidar_13.png` (128 x 128 circular grayscale PNG): 13 independently shuffled blind bare-earth LiDAR hillshade sub-ROIs. Each LiDAR disc covers an off-center circular interior sub-region of one unique aerial orthophoto (`46%` to `58%` of the parent diameter, varying independently per site) at an arbitrary azimuth rotation in `[0, 360)` degrees.

Coordinate and rotation convention (demonstrated in `/workspace/references/reference_annotations.json`):
- `center_x` and `center_y` are the pixel coordinates of the LiDAR disc center inside its matched `256 x 256` aerial orthophoto disc (`x` increases right from 0, `y` increases downward from 0).
- `rotation_deg` is the counter-clockwise rotation angle in `[0, 360)` degrees matching `M = cv2.getRotationMatrix2D((center_x, center_y), rotation_deg, scale)` with translation shifted so `(center_x, center_y)` maps to the `128 x 128` query center `(63.5, 63.5)`.

For each blind LiDAR disc `lidar_01.png` through `lidar_13.png`, determine its unique matched `parent` aerial orthophoto (`ortho_01.png` .. `ortho_13.png`, forming a one-to-one bijection), `center_x`, `center_y`, and `rotation_deg`.

Write your predictions to `/workspace/answer.json` using this exact JSON schema (all 13 keys required, each `ortho_XX.png` used exactly once):

```json
{
  "matches": {
    "lidar_01.png": {
      "parent": "<ortho_filename>",
      "center_x": 115.0,
      "center_y": 142.0,
      "rotation_deg": 210.0
    },
    "lidar_02.png": {
      "parent": "<ortho_filename>",
      "center_x": 148.5,
      "center_y": 98.0,
      "rotation_deg": 65.0
    }
  }
}
```

Verification rule: strict binary `{0, 1}`. You receive reward `1` if and only if `/workspace/answer.json` is valid strict JSON (no duplicate or whitespace-colliding keys, no non-standard constants), forms a valid 13-to-13 bijection over all `lidar_01.png` .. `lidar_13.png` and `ortho_01.png` .. `ortho_13.png`, and every site matches the exact ground-truth `parent` with Euclidean center error `<= 14.0` px and circular rotation error `<= 12.0` deg.
