# Sub-Pixel Digital Image Correlation (DIC) Micro-Displacement & Strain Tensor Metrology

## Task Overview

You are given an undeformed reference micrograph (`reference.png`) and six anonymized deformed micrographs (`case_01.png` through `case_06.png`) of an unpainted industrial S355MC steel surface undergoing progressive planar elastic-plastic shear deformation. All seven images are lossless 8-bit grayscale PNGs of resolution `512 x 480` pixels located in `/workspace/`, together with `/workspace/queries.json`.

The six deformed states have been randomly shuffled (`case_01` through `case_06` do not indicate chronological or loading order), and their sub-pixel to few-pixel surface deformations are visually indistinguishable by eye. Your task is to perform quantitative 2D full-field displacement and micro-strain metrology from the raw image pairs alone and write the results to `/workspace/answer.json`.

## Workspace Inputs

- `/workspace/reference.png`: Undeformed reference surface image (`512 x 480`, 8-bit grayscale).
- `/workspace/case_01.png` .. `/workspace/case_06.png`: Six blind deformed surface images (`512 x 480`, 8-bit grayscale).
- `/workspace/queries.json`: Specification file containing:
  - `reference_image`: filename of the reference image (`"reference.png"`).
  - `cases`: list of `{ "case_id", "deformed_image" }` objects for the six blind deformed states.
  - `gauge_region`: rectangular virtual strain gauge region `{ "x_min", "x_max", "y_min", "y_max" }` in reference image pixel coordinates.
  - `displacement_queries`: list of 30 query objects `{ "query_id", "case_id", "x_px", "y_px" }` specifying reference-image ROI center coordinates for sub-pixel displacement evaluation.

## Coordinate System & Physical Conventions

1. **Image Coordinate Axes**:
   - Origin `(0, 0)` is at the center of the top-left pixel of `reference.png`.
   - `+x` points to the right (increasing column index, `0 .. 511`).
   - `+y` points downward (increasing row index, `0 .. 479`).

2. **Lagrangian Displacement Vector `(u_px, v_px)`**:
   - A material point located at `(x_ref, y_ref)` in `reference.png` moves to `(x_def, y_def) = (x_ref + u_px, y_ref + v_px)` in the deformed image `case_XX.png`.
   - Equivalently:
     - `u_px = x_def - x_ref` (horizontal displacement in pixels, positive rightward).
     - `v_px = y_def - y_ref` (vertical displacement in pixels, positive downward).

3. **Infinitesimal Engineering Strain Tensor (`eps_xx`, `eps_yy`, `gamma_xy`)**:
   - Defined with respect to reference pixel coordinates `(x, y)`:
     - `eps_xx = du/dx` (dimensionless horizontal normal strain)
     - `eps_yy = dv/dy` (dimensionless vertical normal strain)
     - `gamma_xy = du/dy + dv/dx` (dimensionless **engineering** shear strain, equal to twice the tensor shear component `2 * eps_xy`; do **not** report `0.5 * (du/dy + dv/dx)`).
   - For each blind case, `gauge_strains[case_id]` must report the **spatial area average** of `(eps_xx, eps_yy, gamma_xy)` over the rectangular `gauge_region` `[x_min, x_max] x [y_min, y_max]` in reference coordinates.

4. **Ascending Load-Step Ordering (`ascending_load_order`)**:
   - List all six `case_id` strings ordered strictly from the smallest deformation state to the largest deformation state (ascending magnitude of mean shear strain `gamma_xy` in `gauge_region`).

## Required Output Format

Write a single strict JSON file to `/workspace/answer.json` with exact top-level keys `displacements`, `gauge_strains`, and `ascending_load_order` (no duplicate keys, no `NaN`/`Infinity`, no extra keys):

```json
{
  "displacements": {
    "q01": { "u_px": 0.0, "v_px": 0.0 },
    "q02": { "u_px": 0.0, "v_px": 0.0 }
  },
  "gauge_strains": {
    "case_01": { "eps_xx": 0.0, "eps_yy": 0.0, "gamma_xy": 0.0 },
    "case_02": { "eps_xx": 0.0, "eps_yy": 0.0, "gamma_xy": 0.0 },
    "case_03": { "eps_xx": 0.0, "eps_yy": 0.0, "gamma_xy": 0.0 },
    "case_04": { "eps_xx": 0.0, "eps_yy": 0.0, "gamma_xy": 0.0 },
    "case_05": { "eps_xx": 0.0, "eps_yy": 0.0, "gamma_xy": 0.0 },
    "case_06": { "eps_xx": 0.0, "eps_yy": 0.0, "gamma_xy": 0.0 }
  },
  "ascending_load_order": [
    "case_01",
    "case_02",
    "case_03",
    "case_04",
    "case_05",
    "case_06"
  ]
}
```

- `displacements` must contain all 30 query IDs (`q01` through `q30`) defined in `queries.json`.
- `gauge_strains` must contain all 6 case IDs (`case_01` through `case_06`).
- `ascending_load_order` must be a 6-element list containing each of `case_01` through `case_06` exactly once.
