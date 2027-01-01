You are given cross-modal space-telescope circular apertures covering strictly disjoint regions across the disk of the face-on spiral galaxy IC 5332:

- `/workspace/references/ref_01_parent.png`, `ref_01_query.png`, `ref_02_parent.png`, `ref_02_query.png`, and `/workspace/references/reference_annotations.json`: two labeled example pairs showing a `256 x 256` circular North-up Hubble Space Telescope WFC3/UVIS F555W optical field (`parent`, 22 arcsec diameter) paired with a `128 x 128` circular James Webb Space Telescope MIRI F770W mid-infrared PAH dust emission sub-ROI (`query`), together with the exact ground-truth `(center_x, center_y, rotation_deg, scale)` convention.
- `/workspace/hst_optical/hst_01.png` .. `hst_11.png` (256 x 256 circular grayscale PNG): 11 blind North-up Hubble F555W optical starlight and dust-extinction fields.
- `/workspace/jwst_midir/jwst_01.png` .. `jwst_11.png` (128 x 128 circular grayscale PNG): 11 independently shuffled blind JWST MIRI F770W mid-infrared (7.7 micron) PAH emission sub-ROIs. Each JWST disc covers an off-center circular interior sub-region of one unique HST disc (`46%` to `62%` of the parent diameter, varying independently per field) at an arbitrary roll rotation in `[0, 360)` degrees.

Coordinate and rotation convention (demonstrated in `/workspace/references/reference_annotations.json`):
- `center_x` and `center_y` are the pixel coordinates of the JWST disc center inside its matched `256 x 256` HST parent disc (`x` increases right from 0, `y` increases downward from 0).
- `rotation_deg` is the counter-clockwise rotation angle in `[0, 360)` degrees matching `M = cv2.getRotationMatrix2D((center_x, center_y), rotation_deg, scale)` with translation shifted so `(center_x, center_y)` maps to the `128 x 128` query center `(63.5, 63.5)`.

For each blind JWST disc `jwst_01.png` through `jwst_11.png`, determine its unique matched `parent` HST disc (`hst_01.png` .. `hst_11.png`, forming a one-to-one bijection), `center_x`, `center_y`, and `rotation_deg`.

Write your predictions to `/workspace/answer.json` using this exact JSON schema (all 11 keys required, each `hst_XX.png` used exactly once):

```json
{
  "matches": {
    "jwst_01.png": {
      "parent": "<hst_filename>",
      "center_x": 120.0,
      "center_y": 140.0,
      "rotation_deg": 180.0
    },
    "jwst_02.png": {
      "parent": "<hst_filename>",
      "center_x": 145.0,
      "center_y": 105.0,
      "rotation_deg": 45.0
    }
  }
}
```

Verification rule: strict binary `{0, 1}`. You receive reward `1` if and only if `/workspace/answer.json` is valid strict JSON (no duplicate or whitespace-colliding keys, no non-standard constants), forms a valid 11-to-11 bijection over all `jwst_01.png` .. `jwst_11.png` and `hst_01.png` .. `hst_11.png`, and every item matches the exact ground-truth `parent` with Euclidean center error `<= 14.0` px and circular rotation error `<= 12.0` deg.
