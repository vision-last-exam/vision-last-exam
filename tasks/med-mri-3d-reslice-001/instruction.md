# Multi-Patient 7-DOF Cross-Modal 3D Brain MRI Oblique Slice-to-Volume Inversion

## Task Overview

You are given real clinical 3-Tesla human brain MRI studies from **4 distinct subjects** acquired with two physically distinct magnetic-resonance pulse sequences:

1. `/workspace/volumes/P01.mp4` – `P04.mp4` (**4 silent videos**, each `80` frames at `10 fps`, `176 × 208` pixels, 8-bit grayscale):
   Four **3D T1-weighted (`T1w`) structural brain volumes** at **`1.0 mm` isotropic voxel resolution** (`1 voxel = 1.0 mm` along all three axes), each stored sequentially as an inferior-to-superior stack of axial slices:
   - `x ∈ [0, 175]` (in mm): image **column** index (`0` = left edge of frame, `175` = right edge)
   - `y ∈ [0, 207]` (in mm): image **row** index (`0` = top edge of frame, `207` = bottom edge)
   - `z ∈ [0, 79]` (in mm): **0-indexed frame number** in `P_k.mp4` (`0` = first/most inferior axial slice, `79` = last/most superior axial slice)

2. `/workspace/queries/Q01.png` – `Q12.png` (`96 × 96` pixels, 8-bit grayscale, circular FOV of radius `45 px` centered at `(47.5, 47.5)`):
   **12 oblique T2-weighted (`T2w`) diagnostic slices** resliced from co-registered 3D `T2w` SPACE MRI volumes of those **4 patients** (3 slices per patient, shuffled in unknown order). Each slice is resliced along an **unknown 3D oblique cutting plane** (tilted `30°–88°` out of the axial `xy` plane, arbitrary 3D azimuth, arbitrary continuous in-plane roll in `[0°, 360°)`, arbitrary 3D slice center), with **unknown isotropic in-plane pixel spacing** `scale_mm_per_px ∈ [0.80, 1.20]` mm/px and **unknown viewing chirality** (either radiological or neurological left-right display convention, i.e., mirrored or non-mirrored in-plane basis).

Because `T2w` spin-echo contrast **inverts tissue intensities** relative to `T1w` (CSF bright on `T2w` vs dark on `T1w`; white matter dark on `T2w` vs bright on `T1w`; cortical gray matter bright on `T2w` vs intermediate on `T1w`), every query cuts obliquely across ~41–79 axial slice intervals (spanning 42–80 discrete axial frames; samples falling outside the `z ∈ [0, 79]` slab on steep oblique disks are zero-padded) simultaneously, and patient identity, scale, and viewing chirality are all unknown, 2D frame-by-frame matching, keypoint detectors (`ORB`/`SIFT`), and direct intensity correlation fail. Recovering all 12 slices requires 3D volumetric reconstruction, cross-modal structural/information-theoretic matching across all 4 brains, and 7-DOF `Sim(3)` + chirality optimization.

## Exact 3D Oblique Reslicing Convention

For each query image `Q_i.png` (`96 × 96`, column `px ∈ [0, 95]` left-to-right, row `py ∈ [0, 95]` top-to-bottom) originating from patient volume `patient_id` (`"P01"`–`"P04"`), pixel `(px, py)` inside the circular FOV (`hypot(px - 47.5, py - 47.5) <= 45`) samples that patient's 3D volume at continuous voxel coordinate:

$$P(px, py) = c + s \cdot \big((px - 47.5)\,\hat{u} + (py - 47.5)\,\hat{v}\big)$$

where:
- `patient_id` is `"P01"`, `"P02"`, `"P03"`, or `"P04"`.
- `center` = $c = [c_x, c_y, c_z]$ is the 3D voxel coordinate `(x, y, z)` in `patient_id.mp4` corresponding to query center `(47.5, 47.5)`.
- `u` = $\hat{u} = [u_x, u_y, u_z]$ is the **unit 3D vector** in `(x, y, z)` along the query image **right** (`+px`) axis.
- `v` = $\hat{v} = [v_x, v_y, v_z]$ is the **unit 3D vector** in `(x, y, z)` along the query image **down** (`+py`) axis.
- `scale_mm_per_px` = $s \in [0.80, 1.20]$ is the isotropic in-plane sampling spacing in mm/px.
- `u` and `v` are orthonormal ($\|\hat{u}\| = \|\hat{v}\| = 1$, $\hat{u} \cdot \hat{v} = 0$). Note that `(u, v)` directly encodes the slice's viewing chirality (a mirrored display simply reverses one axis); both chiralities occur across the 12 queries.

## Goal & Output Format

Write your predictions to `/workspace/answer.json` using this exact JSON schema (synthetic placeholder values shown):

```json
{
  "slices": {
    "Q01": {
      "patient_id": "P01",
      "center": [85.0, 100.0, 40.0],
      "u": [1.0, 0.0, 0.0],
      "v": [0.0, 0.0, 1.0],
      "scale_mm_per_px": 1.0
    }
  }
}
```

Requirements:
- Top-level JSON object must contain the single key `"slices"`.
- `"slices"` must contain exact keys `"Q01"` through `"Q12"` (no missing, extra, or duplicate keys).
- Each entry must contain exact keys `"patient_id"`, `"center"`, `"u"`, `"v"`, and `"scale_mm_per_px"`.
- `"patient_id"` must be one of `"P01"`, `"P02"`, `"P03"`, `"P04"`.
- `"center"`, `"u"`, `"v"` must each be a 3-element JSON array of finite numbers; `"u"` and `"v"` must be near-unit (`0.95 <= ||u||, ||v|| <= 1.05`) and near-orthogonal (`|u · v| / (||u|| ||v||) <= 0.05`).
- `"scale_mm_per_px"` must be a finite positive JSON number.

## Scoring

Strict binary pass/fail (`reward ∈ {0, 1}`):
- `reward = 1` if and only if `/workspace/answer.json` is valid and, for **all 12 slices** (`Q01`–`Q12`), all four conditions hold simultaneously:
  - Exact `"patient_id"` match,
  - 3D Euclidean center localization error `||pred_center - gt_center|| <= 3.0` mm,
  - Both in-plane basis axis angular errors `arccos(clamp(hat(u_pred) · u_gt, -1, 1)) <= 4.0°` AND `arccos(clamp(hat(v_pred) · v_gt, -1, 1)) <= 4.0°`,
  - In-plane scale error `|pred_scale - gt_scale| <= 0.04` mm/px.
- Otherwise `reward = 0`.
