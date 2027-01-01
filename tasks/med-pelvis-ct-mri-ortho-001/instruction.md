You are given anonymized clinical pelvic medical imaging from distinct radiotherapy patients, captured with independent clinical field-of-view (FOV) scaling and patient table centering across modalities:

- `/workspace/references/ref_01_ct.png`, `ref_01_mri.png`, `ref_02_ct.png`, `ref_02_mri.png`, and `/workspace/references/reference_annotations.json`: two labeled patient pairs illustrating a `256 x 256` transverse Axial CT slice paired with the same patient's perpendicular (90 degrees orthogonal) `256 x 256` frontal Coronal T2-weighted MRI slice, together with the exact pixel row `ct_coronal_y` in the Axial CT where the Coronal MRI plane intersects and the exact pixel row `mri_axial_z` in the Coronal MRI where the Axial CT plane intersects (`y` and `z` increase downward from `0` at the top row to `255` at the bottom row).
- `/workspace/ct/ct_01.png` .. `ct_13.png` (256 x 256 grayscale PNG): 13 blind mid-pelvic Axial CT slices (`xy` plane, left-right horizontally and anterior-posterior vertically; dense cortical bone is bright white).
- `/workspace/mri/mri_01.png` .. `mri_13.png` (256 x 256 grayscale PNG): 13 independently shuffled blind mid-pelvic Coronal T2-weighted MRI slices (`xz` plane, left-right horizontally and superior-inferior vertically; cortical bone is dark signal-void while fluid, fat, and muscle show inverted MR contrast).

Important clinical geometry:
- Each CT slice and each MRI slice has its own independent unknown isotropic clinical FOV scale (varying by roughly `+/- 25%` across modalities and patients) and independent unknown horizontal and vertical table offset, so neither raw body pixel width nor the image center row (`y = 128`) aligns across modalities.
- For every true patient pair, the horizontal intersection line cuts across row `ct_coronal_y` in the Axial CT and across row `mri_axial_z` in the Coronal MRI, sharing identical 1D dimensionless anatomical proportions (relative lateral body contour, subcutaneous fat thickness, femoral head / acetabular / iliac bone spans, and pelvic cavity layout) along the left-right axis.

For each Axial CT slice `ct_01.png` through `ct_13.png`, determine:
1. `mri`: the unique Coronal MRI slice (`mri_01.png` .. `mri_13.png`, forming a one-to-one bijection) from the same patient.
2. `ct_coronal_y`: the row coordinate (`0..255`) in the Axial CT slice intersected by that Coronal MRI plane.
3. `mri_axial_z`: the row coordinate (`0..255`) in the Coronal MRI slice intersected by that Axial CT plane.

Write your predictions to `/workspace/answer.json` using this exact JSON schema (all 13 keys required, each `mri_XX.png` value used exactly once):

```json
{
  "matches": {
    "ct_01.png": {
      "mri": "<mri_filename>",
      "ct_coronal_y": 120.0,
      "mri_axial_z": 135.0
    },
    "ct_02.png": {
      "mri": "<mri_filename>",
      "ct_coronal_y": 142.5,
      "mri_axial_z": 110.0
    }
  }
}
```

Verification rule: strict binary `{0, 1}`. You receive reward `1` if and only if `/workspace/answer.json` is valid strict JSON (no duplicate or whitespace-colliding keys, no non-standard constants), forms a valid 13-to-13 bijection over all `ct_01.png` .. `ct_13.png` and `mri_01.png` .. `mri_13.png`, and every patient matches the exact ground-truth `mri` with both `|ct_coronal_y - gt_ct_coronal_y| <= 10.0` px and `|mri_axial_z - gt_mri_axial_z| <= 10.0` px.
