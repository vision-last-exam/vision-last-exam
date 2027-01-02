- `/workspace/slides/slide_01.png` .. `slide_04.png` — four plane-polarized light (PPL) overview scans of distinct geological rock thin sections.
- `/workspace/references/ref_01.png`, `ref_02.png` — two labeled circular cross-polarized light (XPL) views (256 x 256 px).
- `/workspace/references/reference_annotations.json` — ground-truth slide assignment, overview center `(center_x, center_y)`, in-plane image rotation `rotation_deg`, and relative image scale for the two reference views, demonstrating the exact coordinate and rotation convention.
- `/workspace/views/view_01.png` .. `view_20.png` — twenty unlabeled circular XPL views (256 x 256 px). Each view corresponds to a region of one of the four thin sections. The point `(center_x, center_y)` on the overview maps to the center of the XPL view. The image scale is 1.35 to 1.85 view pixels per overview pixel. The reference annotations use `magnification` for this scale. The rotation and scale describe image geometry and do not specify microscope settings.

For each unlabeled XPL view `view_01.png` through `view_20.png`, determine:
1. `slide`: which PPL thin-section overview (`"slide_01.png"`, `"slide_02.png"`, `"slide_03.png"`, or `"slide_04.png"`) the view originates from.
2. `center_x` and `center_y`: pixel coordinates of the XPL view center on that PPL overview slide (`x` increases right from 0, `y` increases downward from 0).
3. `rotation_deg`: counter-clockwise angle in degrees within `[0, 360)`. The upper-left 2 × 2 block of `cv2.getRotationMatrix2D((center_x, center_y), rotation_deg, magnification)` maps displacements from the specified center on the overview to displacements from the center of the XPL view.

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
