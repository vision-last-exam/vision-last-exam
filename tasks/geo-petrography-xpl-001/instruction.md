## Task

For each blind eyepiece view `view_01.png` through `view_20.png`, determine:
1. `slide`: which PPL thin-section overview (`"slide_01.png"`, `"slide_02.png"`, `"slide_03.png"`, or `"slide_04.png"`) the view originates from.
2. `center_x` and `center_y`: pixel coordinates of the eyepiece view center on that PPL overview slide (`x` increases right from 0, `y` increases downward from 0).
3. `rotation_deg`: counter-clockwise rotation angle in degrees within `[0, 360)` by which the slide image was rotated around `(center_x, center_y)` to produce the eyepiece view (matching `cv2.getRotationMatrix2D((center_x, center_y), rotation_deg, magnification)`, as illustrated in `reference_annotations.json`).

## Inputs

- `/workspace/slides/slide_01.png` .. `slide_04.png` — four plane-polarized light (PPL) overview scans of distinct geological rock thin sections.
- `/workspace/references/ref_01.png`, `ref_02.png` — two labeled circular cross-polarized light (XPL) microscope eyepiece views (256 x 256 px).
- `/workspace/references/reference_annotations.json` — ground-truth slide assignment, overview center `(center_x, center_y)`, stage rotation `rotation_deg`, and relative eyepiece magnification for the two reference views, demonstrating the exact coordinate and rotation convention.
- `/workspace/views/view_01.png` .. `view_20.png` — twenty blind circular XPL microscope eyepiece views (256 x 256 px). Each view was captured from one of the four thin sections (`slide_01.png` .. `slide_04.png`) under crossed polarizers at an arbitrary stage rotation and a higher objective magnification (between 1.35x and 1.85x relative to the PPL overview scan).

## Requirements

Give one prediction for each of the 20 views.

## Output Format

Write your predictions to `/workspace/answer.json` using this exact JSON structure (all 20 keys required):

```json
{
  "views": {
    "view_01.png": {
      "slide": "slide_01.png",
      "center_x": 420.0,
      "center_y": 310.5,
      "rotation_deg": 125.0
    },
    "view_02.png": {
      "slide": "slide_03.png",
      "center_x": 285.5,
      "center_y": 490.0,
      "rotation_deg": 248.5
    }
  }
}
```

## Scoring

All 20 views must pass. For each view, the slide must be correct, the Euclidean center error must be at most 20 overview pixels, and the shortest angular difference modulo 360° must be at most 10°.
