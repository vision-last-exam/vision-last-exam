You are given **16 independent clinical abdominal CT patient stacks** (`case_01` through `case_16`), stored in `/workspace/case_01/` through `/workspace/case_16/`, spanning both non-contrast and contrast-enhanced clinical abdominal CT phases.

Each patient folder contains **16 axial CT slices** (`slice_01.jpg` through `slice_16.jpg`, resolution `384×384`, grayscale) rendered with the standard clinical abdominal soft-tissue window (`Window Width = 400 HU`, `Window Level = 40 HU`) in canonical radiological orientation:
- **Anterior** (abdominal wall) is at the **top**; **posterior** (vertebral column and CT table) is at the **bottom**.
- **Patient's right side** (liver and right kidney) is on the **viewer's left**; **patient's left side** (spleen and left kidney) is on the **viewer's right**.
- Within each case, slices `slice_01.jpg` through `slice_16.jpg` are sampled at a **constant uniform physical axial slice stride** running **superior-to-inferior** (cranial to caudal), spanning the entire 3D extent of the **spleen**, **left kidney**, and **right kidney** with empty boundary slices (`slice_01.jpg` and `slice_16.jpg` lie completely above and below all three organs).

Physical measurement note (Cavalieri's principle):
- Because all 16 slices within any given patient stack have identical in-plane pixel spacing and uniform inter-slice spacing, the dimensionless **3D Spleen-to-Total-Kidney Volume Ratio**,
  $$R = \frac{V_{\text{spleen}}}{V_{\text{left kidney}} + V_{\text{right kidney}}},$$
  is completely invariant to physical voxel spacing or field-of-view scale and equals the ratio of the summed cross-sectional pixel areas of the spleen to the summed cross-sectional pixel areas of both kidneys combined across the 16 slices (`<= 0.96%` discretization error relative to full-resolution 3D radiologist volumetry, with `>= 9.3%` relative separation between every consecutive patient in the true ranking).
- Note that single-slice peak areas, active slice counts, and fixed intensity thresholds are **not** valid surrogates across heterogeneous non-contrast and contrast-enhanced scans due to overlapping soft-tissue Hounsfield units, 3D organ curvature, and variable cranial-caudal elongation.

Your task is to rank all 16 patients strictly from **smallest** (`rank_01`) to **largest** (`rank_16`) 3D Spleen-to-Total-Kidney Volume Ratio $R$.

Write your final answer to `/workspace/answer.json` using the exact JSON schema below (placeholder IDs shown):

```json
{
  "ranked_cases": [
    "<rank_01_case_ID>",
    "<rank_02_case_ID>",
    "<rank_03_case_ID>",
    "<rank_04_case_ID>",
    "<rank_05_case_ID>",
    "<rank_06_case_ID>",
    "<rank_07_case_ID>",
    "<rank_08_case_ID>",
    "<rank_09_case_ID>",
    "<rank_10_case_ID>",
    "<rank_11_case_ID>",
    "<rank_12_case_ID>",
    "<rank_13_case_ID>",
    "<rank_14_case_ID>",
    "<rank_15_case_ID>",
    "<rank_16_case_ID>"
  ]
}
```

Requirements and grading rules:

- The top-level JSON object must contain only the `"ranked_cases"` key.
- `"ranked_cases"` must be a JSON array containing every case ID from `"case_01"` through `"case_16"` exactly once (a valid permutation of length 16).
- Strict binary pass/fail (`{0, 1}`): reward is `1` if and only if all 16 cases appear in the **exact** ground-truth ascending order; otherwise reward is `0`.
- Continuous diagnostics (`exact_position_matches / 16` and `kendall_tau`) are logged in `/logs/verifier/report.json`.
