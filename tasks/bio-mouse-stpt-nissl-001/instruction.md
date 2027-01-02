You are given cross-modal neuroanatomy circular apertures from 15 distinct anteroposterior stations of the mouse brain in the Allen Mouse Brain Common Coordinate Framework v3:

- `/workspace/references/ref_01_parent.png`, `ref_01_query.png`, `ref_02_parent.png`, `ref_02_query.png`, and `/workspace/references/reference_annotations.json`: two labeled example pairs showing a `384 x 384` circular interior coronal serial two-photon autofluorescence tomography disc (`parent`, STPT) paired with a `128 x 128` circular thionin-stained brightfield Nissl histological sub-ROI (`query`), together with the exact ground-truth `(center_x, center_y, rotation_deg, scale)` convention.
- `/workspace/stpt/stpt_01.png` .. `stpt_13.png` (384 x 384 circular grayscale PNG): 13 blind interior coronal STPT autofluorescence discs from distinct anteroposterior stations.
- `/workspace/nissl/nissl_01.png` .. `nissl_13.png` (128 x 128 circular grayscale PNG): 13 independently shuffled blind Nissl cytoarchitecture sub-ROIs. Reflecting real cryostat sectioning geometry, each Nissl disc is resliced at a modest 3D oblique sectioning tilt of 11 to 16 degrees passing directly through the ground-truth center `(center_x, center_y)` of its matched coronal STPT plane, covers an off-center circular interior sub-region (35% to 44% of the parent diameter, varying independently per station), and is rotated by an arbitrary in-plane angle in `[0, 360)` degrees.

Coordinate and rotation convention as demonstrated in `/workspace/references/reference_annotations.json`:
- `center_x` and `center_y` are the pixel coordinates of the Nissl disc center inside its matched `384 x 384` STPT parent disc (`x` increases right from 0, `y` increases downward from 0).
- `rotation_deg` is the counter-clockwise rotation angle in `[0, 360)` degrees matching `M = cv2.getRotationMatrix2D((center_x, center_y), rotation_deg, scale)` with translation shifted so `(center_x, center_y)` maps to the `128 x 128` query center `(63.5, 63.5)`.

For each blind Nissl disc `nissl_01.png` through `nissl_13.png`, determine its unique matched `parent` STPT disc (`stpt_01.png` .. `stpt_13.png`, forming a one-to-one bijection), `center_x`, `center_y`, and `rotation_deg`.

Write your predictions to `/workspace/answer.json` using this exact JSON schema with all 13 keys required and each `stpt_XX.png` used exactly once:

```json
{
  "matches": {
    "nissl_01.png": {
      "parent": "<stpt_filename>",
      "center_x": 165.0,
      "center_y": 212.0,
      "rotation_deg": 210.0
    },
    "nissl_02.png": {
      "parent": "<stpt_filename>",
      "center_x": 228.5,
      "center_y": 148.0,
      "rotation_deg": 65.0
    }
  }
}
```

Verification rule: strict binary `{0, 1}`. You receive reward `1` if and only if `/workspace/answer.json` is valid strict JSON with no duplicate or whitespace-colliding keys and no non-standard numeric constants, forms a valid 13-to-13 bijection over all `nissl_01.png` .. `nissl_13.png` and `stpt_01.png` .. `stpt_13.png`, and every station matches the exact ground-truth `parent` with Euclidean center error `<= 18.0` px and circular rotation error `<= 12.0` deg.
