# Cross-Modal 3D Oblique Brain MRI Super-Decoding (T1w MPRAGE ↔ Axial FLAIR)

## Workspace

In `/workspace/`, you are given **32 grayscale 3T human brain MRI intracranial cross-sections** (`144 × 144` circular intracranial windows, listed in `/workspace/manifest.json`) acquired from **16 distinct healthy young adults** scanned on the same 3T MRI system:

- `/workspace/t1w/patient_01.png` through `patient_16.png`: **16 labeled 3D-oblique T1-weighted (MPRAGE) reference slices** (white matter bright, gray matter intermediate-dark, CSF dark).
  - Every T1w reference is oriented canonically with **Anterior (frontal pole) at the top (12 o'clock)** and **Posterior (occipital pole) at the bottom (6 o'clock)**.
  - Each T1w reference is sliced along a **3D clinical oblique plane** tilted by `14°–17°` in sagittal pitch and `10.5°–13.5°` in coronal roll (with a small `±2.5 mm` through-plane offset and `0.92×–1.08×` scale variation) relative to the patient's axial FLAIR plane.
- `/workspace/flair/scan_01.png` through `scan_16.png`: **16 independently shuffled axial FLAIR slices** from the same 16 patients, acquired in a physically separate 3T scan (inverted tissue contrast: gray matter bright, white matter intermediate-dark, CSF dark; thicker slice acquisition).
  - Each FLAIR slice is cropped to a circular intracranial window (removing outer skull/scalp contours and normalizing intracranial diameter) under an **unknown in-plane rotation**, unknown scale (`0.90×–1.10×`), and small center offset (`±4.5 mm`).

Each questioned FLAIR scan `scan_01`..`scan_16` belongs to **exactly one** reference patient `patient_01`..`patient_16`, forming an exact **1-to-1 bijection** across all 16 patients.

## Task

For every FLAIR scan `"scan_01"` through `"scan_16"`, decode **all three** 3D cross-modal neuroanatomical quantities:

1. **`"patient_id"`**: The exact matching T1w reference patient (`"patient_01"` through `"patient_16"`), forming a 1-to-1 bijection across all 16 patients.
2. **`"anterior_angle_deg"`**: The exact anatomical **Anterior (frontal pole) direction** of the brain inside `flair/scan_YY.png`, in degrees `[0, 360)`:
   - `0.0` = straight up (12 o'clock, `-y` direction),
   - `90.0` = right (3 o'clock, `+x` direction),
   - `180.0` = straight down (6 o'clock, `+y` direction),
   - `270.0` = left (9 o'clock, `-x` direction), increasing clockwise.
   - Note: determining the interhemispheric midline gives the axis modulo `180°`; you must distinguish the Anterior frontal horns / corpus callosum genu from the Posterior occipital trigones / splenium to resolve the true `[0, 360)` Anterior heading.
3. **`"superior_quadrant"`**: Which of the four image quadrants of the matched canonical T1w reference `t1w/<patient_id>.png` — `"top_left"` (`x < W/2, y < H/2`), `"top_right"` (`x >= W/2, y < H/2`), `"bottom_left"` (`x < W/2, y >= H/2`), or `"bottom_right"` (`x >= W/2, y >= H/2`) — cuts **most superiorly** (closest to the cranial vertex / top of the head) relative to the patient's axial FLAIR plane.
   - Anatomically, the **superior** quadrant of the oblique T1w plane ascends toward the centrum semiovale / high white matter (narrower or closed ventricular horn, reduced subcortical nuclei), whereas the **diagonally opposite inferior** quadrant descends toward the skull base (exposing deeper structures such as the lentiform nucleus, thalamus, deep Sylvian insula, and wider ventricular trigone / occipital horn).

## Output Format

Write `/workspace/answer.json` as a regular UTF-8 JSON file of at most 1 MiB. Its sole top-level key `"scans"` must map exact keys `"scan_01"` through `"scan_16"` to objects with exact keys `"patient_id"`, `"anterior_angle_deg"`, and `"superior_quadrant"`:

```json
{
  "scans": {
    "scan_01": {
      "patient_id": "patient_01",
      "anterior_angle_deg": 45.0,
      "superior_quadrant": "bottom_right"
    },
    "scan_02": {
      "patient_id": "patient_02",
      "anterior_angle_deg": 180.0,
      "superior_quadrant": "bottom_left"
    }
  }
}
```

Rules:
- `"scans"` must contain all 16 exact keys `"scan_01"`..`"scan_16"` and no extra keys.
- Every `"patient_id"` must be a string in `"patient_01"`..`"patient_16"` and all 16 must form a valid 1-to-1 bijection (each patient assigned exactly once).
- Every `"anterior_angle_deg"` must be a finite JSON number (not a string or boolean) in `[0, 360)`.
- Every `"superior_quadrant"` must be one of `"top_left"`, `"top_right"`, `"bottom_left"`, `"bottom_right"`.
- Standard JSON only: no duplicate keys, no whitespace-colliding keys, no non-standard JSON constants (`NaN`, `Infinity`).

## Scoring

- Binary reward (`1` or `0`).
- Reward is `1` if and only if **all 16** scans simultaneously satisfy:
  1. Exact `"patient_id"` match (16-of-16 bijection),
  2. Circular angular error on `"anterior_angle_deg"` `<= 10.0` degrees (inclusive), and
  3. Exact `"superior_quadrant"` match;
  otherwise `0`.
