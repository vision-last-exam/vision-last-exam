You are given six anonymized clinical 2D transthoracic echocardiography examinations (`case_01` through `case_06`). Each examination consists of a paired silent Apical 4-Chamber (`4ch`) and Apical 2-Chamber (`2ch`) half-cycle B-mode cine video recorded at an isotropic physical pixel spacing of `0.308 mm/pixel` on an `800x640` canvas (`20 fps`):

- Cine videos: `/workspace/cases/case_01_4ch.mp4`, `/workspace/cases/case_01_2ch.mp4` through `/workspace/cases/case_06_4ch.mp4`, `/workspace/cases/case_06_2ch.mp4`
- Frame-0 endocardial initialization landmarks: `/workspace/frame0_landmarks.json`
- Required output file: `/workspace/answer.json`

### Clinical & Geometric Definitions

1. **Coordinate Frame & Initial Contour (`frame = 0` only):**
   - Pixel coordinates `[x, y]` have origin `(0, 0)` at the top-left corner, with `x` increasing rightwards (`0..799`) and `y` increasing downwards (`0..639`). Both axes have physical spacing `0.308 mm/pixel`.
   - `/workspace/frame0_landmarks.json` provides the 48-vertex closed polygon tracing the Left Ventricular (LV) endocardial blood-pool boundary on the **first frame (`t = 0`) only** for each `4ch` and `2ch` clip (`frame0_endocardium_4ch_xy` and `frame0_endocardium_2ch_xy`). Later frames (`t = 1 .. T-1`) have no annotations.

2. **Cardiac Sweep Phase (`phase_4ch` and `phase_2ch`):**
   - Each clip spans exactly one monotonic cardiac half-cycle between End-Diastole (ED, maximum LV cavity) and End-Systole (ES, minimum LV cavity), and the `4ch` and `2ch` clips of the same case may have been acquired in **independent sweep directions**:
     - `"systolic"`: the clip begins at End-Diastole (`t = 0` has larger LV endocardial cavity area than `t = T - 1`) and contracts to End-Systole (`t = T - 1`).
     - `"diastolic"`: the clip begins at End-Systole (`t = 0` has smaller LV endocardial cavity area than `t = T - 1`) and expands/fills to End-Diastole (`t = T - 1`).

3. **20-Disk Biplane Modified Simpson's Rule (`edv_ml`, `esv_ml`, `lvef_pct`):**
   - For a filled binary LV endocardial polygon mask at a given cardiac endpoint (ED or ES):
     - Convert all interior mask pixel indices `(x, y)` to physical coordinates `(x * 0.308, y * 0.308)` in millimeters.
     - Define the apical landmark `apex` as the mask pixel with minimum vertical coordinate `y`, and `base` as the centroid `(mean_x, mean_y)` of all mask pixels with `y >= percentile_90(y)`.
     - Project every mask pixel onto the unit long-axis vector `axis = (base - apex) / ||base - apex||` via `u = (p - apex) . axis`, let `L_eff = max(u)` in mm, and partition `[0, L_eff]` into `N = 20` equal intervals `[edges[k], edges[k+1])` of thickness `dL_view = L_eff / 20` (`k = 0 .. 19`).
     - Compute each disk's equivalent planar chord diameter in mm as `d_k = (pixel_count_in_slice_k * 0.308^2) / dL_view`.
   - Combine the orthogonal `4ch` diameters `a_k` (length `L_4ch`) and `2ch` diameters `b_k` (length `L_2ch`) at the corresponding cardiac phase (matching ED of `4ch` with ED of `2ch` for `edv_ml`, and ES of `4ch` with ES of `2ch` for `esv_ml`):
     - `V_ml = (pi / 4) * sum_{k=0}^{19} (a_k * b_k) * (max(L_4ch, L_2ch) / 20) / 1000.0` (in milliliters, `mL`).
   - Compute Left Ventricular Ejection Fraction in percent:
     - `lvef_pct = 100.0 * (edv_ml - esv_ml) / edv_ml`.

4. **Systolic Function Regime (`ef_category`) & Patient Ordering (`ascending_lvef_order`):**
   - Classify each case's `lvef_pct` into one of three clinical categories:
     - `"reduced"` if `lvef_pct < 40.0`
     - `"mildly_reduced"` if `40.0 <= lvef_pct < 50.0`
     - `"preserved"` if `lvef_pct >= 50.0`
   - Report `ascending_lvef_order` as a list of all six distinct case IDs (`"case_01"` through `"case_06"`) ordered from **lowest `lvef_pct` to highest `lvef_pct`**.

### Output Schema & Binary Pass Criteria

Write UTF-8 JSON (without duplicate keys) to `/workspace/answer.json` matching this exact schema:

```json
{
  "cases": {
    "case_01": {
      "phase_4ch": "<systolic|diastolic>",
      "phase_2ch": "<systolic|diastolic>",
      "edv_ml": <number>,
      "esv_ml": <number>,
      "lvef_pct": <number>,
      "ef_category": "<reduced|mildly_reduced|preserved>"
    },
    "case_02": {
      "phase_4ch": "<systolic|diastolic>",
      "phase_2ch": "<systolic|diastolic>",
      "edv_ml": <number>,
      "esv_ml": <number>,
      "lvef_pct": <number>,
      "ef_category": "<reduced|mildly_reduced|preserved>"
    },
    "case_03": {
      "phase_4ch": "<systolic|diastolic>",
      "phase_2ch": "<systolic|diastolic>",
      "edv_ml": <number>,
      "esv_ml": <number>,
      "lvef_pct": <number>,
      "ef_category": "<reduced|mildly_reduced|preserved>"
    },
    "case_04": {
      "phase_4ch": "<systolic|diastolic>",
      "phase_2ch": "<systolic|diastolic>",
      "edv_ml": <number>,
      "esv_ml": <number>,
      "lvef_pct": <number>,
      "ef_category": "<reduced|mildly_reduced|preserved>"
    },
    "case_05": {
      "phase_4ch": "<systolic|diastolic>",
      "phase_2ch": "<systolic|diastolic>",
      "edv_ml": <number>,
      "esv_ml": <number>,
      "lvef_pct": <number>,
      "ef_category": "<reduced|mildly_reduced|preserved>"
    },
    "case_06": {
      "phase_4ch": "<systolic|diastolic>",
      "phase_2ch": "<systolic|diastolic>",
      "edv_ml": <number>,
      "esv_ml": <number>,
      "lvef_pct": <number>,
      "ef_category": "<reduced|mildly_reduced|preserved>"
    }
  },
  "ascending_lvef_order": ["<case_id>", "<case_id>", "<case_id>", "<case_id>", "<case_id>", "<case_id>"]
}
```

Scoring is strictly binary (`{0, 1}`). Your submission scores `1` if and only if **all** of the following hold simultaneously (evaluated on unrounded floating-point comparisons with inclusive boundaries):
- Every case `case_01`..`case_06` is present with exact `phase_4ch` and `phase_2ch` (`12 / 12` exact matches) and exact `ef_category` (`6 / 6` exact matches);
- For every case: `|edv_ml - gt_edv_ml| / gt_edv_ml <= 0.20`, `|esv_ml - gt_esv_ml| / gt_esv_ml <= 0.25`, and `|lvef_pct - gt_lvef_pct| <= 8.0` percentage points;
- `ascending_lvef_order` is a permutation of `case_01`..`case_06` matching the exact ground-truth ascending LVEF order.
