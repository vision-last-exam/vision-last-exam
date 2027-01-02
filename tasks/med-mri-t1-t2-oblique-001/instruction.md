You are given cross-contrast structural 3T human brain MRI circular apertures extracted from 15 independent subjects at 0.7 mm isotropic resolution, strictly inside the cerebral parenchyma with no skull contour or outer head boundary:

- `/workspace/references/ref_01_parent.png`, `ref_01_query.png`, `ref_02_parent.png`, `ref_02_query.png`, and `/workspace/references/reference_annotations.json`: two labeled example pairs showing a `384 x 384` circular interior axial T1-weighted MRI disc (`parent`, bright white matter, medium gray cortex, dark cerebrospinal fluid in sulci and ventricles) paired with a `128 x 128` circular 3D oblique-sectioned T2-weighted MRI sub-ROI (`query`, inverted NMR tissue contrast where cerebrospinal fluid is bright white, cortical gray matter is light gray, and white matter is dark, resliced along a 3D oblique plane tilted 22 to 28 degrees out of the axial plane through the exact ground-truth pivot `(center_x, center_y)`), together with the exact `(center_x, center_y, rotation_deg, scale)` convention.
- `/workspace/t1w/t1w_01.png` .. `t1w_13.png` (384 x 384 circular grayscale PNG): 13 blind interior axial T1-weighted MRI discs from 13 distinct human subjects.
- `/workspace/t2w/t2w_01.png` .. `t2w_13.png` (128 x 128 circular grayscale PNG): 13 independently shuffled blind 3D oblique-sectioned T2-weighted MRI sub-ROIs. Each T2-weighted disc covers an off-center circular sub-region of one unique T1-weighted disc (27% to 33% of the parent diameter, varying independently per subject) at an arbitrary in-plane rotation in `[0, 360)` degrees and an unknown 3D out-of-plane sectioning tilt between 22 and 28 degrees pivoting at `(center_x, center_y)`.

Coordinate and rotation convention as demonstrated in `/workspace/references/reference_annotations.json`:
- `center_x` and `center_y` are the pixel coordinates of the 3D oblique pivot center inside its matched `384 x 384` T1-weighted parent disc (`x` increases right from 0, `y` increases downward from 0).
- `rotation_deg` is the counter-clockwise in-plane rotation angle in `[0, 360)` degrees matching `M = cv2.getRotationMatrix2D((center_x, center_y), rotation_deg, scale)` with translation shifted so `(center_x, center_y)` maps to the `128 x 128` query center `(63.5, 63.5)`.

For each blind T2-weighted disc `t2w_01.png` through `t2w_13.png`, determine its unique matched `parent` T1-weighted disc (`t1w_01.png` .. `t1w_13.png`, forming a one-to-one bijection), `center_x`, `center_y`, and `rotation_deg`.

Write your predictions to `/workspace/answer.json` using this exact JSON schema with all 13 keys required and each `t1w_XX.png` used exactly once:

```json
{
  "matches": {
    "t2w_01.png": {
      "parent": "<t1w_filename>",
      "center_x": 165.0,
      "center_y": 212.0,
      "rotation_deg": 210.0
    },
    "t2w_02.png": {
      "parent": "<t1w_filename>",
      "center_x": 228.5,
      "center_y": 148.0,
      "rotation_deg": 65.0
    }
  }
}
```

Verification rule: strict binary `{0, 1}`. You receive reward `1` if and only if `/workspace/answer.json` is valid strict JSON with no duplicate or whitespace-colliding keys and no non-standard numeric constants, forms a valid 13-to-13 bijection over all `t2w_01.png` .. `t2w_13.png` and `t1w_01.png` .. `t1w_13.png`, and every subject matches the exact ground-truth `parent` with Euclidean center error `<= 18.0` px and circular rotation error `<= 12.0` deg.
