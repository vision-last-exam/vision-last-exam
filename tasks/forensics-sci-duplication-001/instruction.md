You are performing a scientific publication image-integrity audit across **12 two-panel cellular microscopy submissions** (`/workspace/cases/case_01/` through `/workspace/cases/case_12/`), totaling `24` grayscale `512×512` PNG panels (`panel_A.png` and `panel_B.png` in each case directory).

In every case, `panel_A.png` and `panel_B.png` originate from the same biological microscopy assay (identical cell morphology, magnification, and illumination noise, with exposure/brightness shifts between panels). However:
- **4 authentic cases** (`"is_duplicated": false`) show two genuinely disjoint, non-overlapping fields of view from the experiment.
- **8 duplicated cases** (`"is_duplicated": true`) contain an illicit **inter-panel partial overlap duplication** (occupying anywhere from **`2.4%` to `33%`** of the panel area) where `panel_B.png` was cropped from an overlapping slide position after applying **one** geometric disguise transform `T` to the slide orientation of `panel_A.png` followed by a 2D translation and brightness adjustment.

### Geometric Transform & Coordinate Conventions

Use 0-indexed pixel coordinates `[x, y]` (`0 <= x < 512` rightward, `0 <= y < 512` downward). For a `512×512` image `A`, the four possible orientation disguise transforms `"transform_A_to_B"` mapping `panel_A`'s pixel orientation to `panel_B`'s pixel orientation (prior to 2D slide translation `(dx, dy)`) are:
- `"rot90_cw"`: `90°` clockwise rotation (`(x, y) -> (511 - y, x)`, equivalent to `numpy.rot90(A, k=-1)`).
- `"rot180"`: `180°` rotation (`(x, y) -> (511 - x, 511 - y)`, equivalent to `numpy.rot90(A, k=2)`).
- `"rot90_ccw"`: `90°` counter-clockwise rotation (`(x, y) -> (y, 511 - x)`, equivalent to `numpy.rot90(A, k=1)`).
- `"hflip"`: horizontal left-to-right mirror reflection (`(x, y) -> (511 - x, y)`, equivalent to `numpy.fliplr(A)`).

For every duplicated case (`"is_duplicated": true`), you must report:
1. `"transform_A_to_B"`: exact string in `{"rot90_cw", "rot180", "rot90_ccw", "hflip"}`.
2. `"point_A"` and `"point_B"`: a pair of **homologous pixel coordinates** `[x_A, y_A]` on `panel_A.png` and `[x_B, y_B]` on `panel_B.png` marking the **exact same duplicated biological structure** inside the overlapping region of the two panels.

For every authentic case (`"is_duplicated": false`), set `"transform_A_to_B"`, `"point_A"`, and `"point_B"` to `null`.

### Output Format

Write `/workspace/answer.json` with the exact JSON schema:

```json
{
  "cases": {
    "case_01": {
      "is_duplicated": true,
      "transform_A_to_B": "rot90_ccw",
      "point_A": [100.0, 400.0],
      "point_B": [100.0, 100.0]
    },
    "case_02": {
      "is_duplicated": false,
      "transform_A_to_B": null,
      "point_A": null,
      "point_B": null
    }
  }
}
```
Include all 12 keys `"case_01"` through `"case_12"` under `"cases"`.

### Grading Requirements

Reward is strict binary `{0, 1}`:
- `"cases"` must contain exact keys `"case_01"` through `"case_12"`.
- For all **4 authentic cases**, `"is_duplicated"` must be `false` and `"transform_A_to_B"`, `"point_A"`, `"point_B"` must all be `null`.
- For all **8 duplicated cases**:
  - `"is_duplicated"` must be `true` and `"transform_A_to_B"` must match the ground-truth transform identically.
  - `"point_A"` and `"point_B"` must be finite numeric `[x, y]` coordinates inside `[0, 512)` that fall within the ground-truth duplicated overlap masks on `panel_A` and `panel_B` (with a `6 px` disk boundary dilation tolerance) **and** satisfy homologous geometric correspondence `||(x_B, y_B) - (T(x_A, y_A) + shift_xy)||_2 <= 12.0` pixels (inclusive).
- **Reward = 1** if and only if all 12 cases pass every check; **0** otherwise.
