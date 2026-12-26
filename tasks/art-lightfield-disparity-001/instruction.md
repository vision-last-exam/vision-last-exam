You are given **50 uncalibrated sub-aperture RGB photographs** (`384×384` PNGs) from two planar $5 \times 5$ parallel-axis, shifted-sensor **4D light-field** captures (`/workspace/scene_A/view_01.png` .. `view_25.png` and `/workspace/scene_B/view_01.png` .. `view_25.png`), together with `/workspace/queries.json`.

Within each scene, the 25 sub-aperture filenames (`"view_01"` through `"view_25"`) have been randomly permuted across the $5 \times 5$ camera grid (`row r in {0, 1, 2, 3, 4}` from top to bottom; `col c in {0, 1, 2, 3, 4}` from left to right). Both scenes feature narrow foreground occluders (such as crate lattice slats, hanging cords, and stacked objects) that partially occlude background surfaces across subsets of off-center views, alongside a non-infinite zero-disparity focus plane (so disparities span both negative and positive values).

### Geometric & Sign Convention

`/workspace/queries.json` specifies for each scene (`"scene_A"` and `"scene_B"`):

1. `"center_view"`: the exact view ID (e.g. `"view_14"`) located at the central grid position `(r = 2, c = 2)`.
2. `"top_left_view"`: the exact view ID located at the top-left corner `(r = 0, c = 0)`, uniquely anchoring the 2D grid axes and signed disparity direction.
3. `"query_points"`: 8 target pixels `[{"id": "p1", "x": <int>, "y": <int>}, ..., {"id": "p8", "x": <int>, "y": <int>}]` defined on `"center_view"`, where `x` is the 0-indexed horizontal pixel column (`0 <= x < 384`, left to right) and `y` is the 0-indexed vertical pixel row (`0 <= y < 384`, top to bottom).

Under the parallel-axis shifted-sensor light-field model, a 3D surface point visible at pixel `(x, y)` in `"center_view"` `(r = 2, c = 2)` with signed disparity `d` (measured in **pixels per unit $5 \times 5$ grid step**) projects in view `(r, c)` (whenever unoccluded) to sub-pixel image coordinates:

$$x_{r,c} = x - (c - 2)\, d, \qquad y_{r,c} = y - (r - 2)\, d$$

In particular, in `"top_left_view"` `(r = 0, c = 0)`, an unoccluded point shifts to $(x + 2d,\, y + 2d)$.

### Output Format

Write `/workspace/answer.json` with the exact JSON schema:

```json
{
  "scenes": {
    "scene_A": {
      "camera_grid": [
        ["view_XX", "view_XX", "view_XX", "view_XX", "view_XX"],
        ["view_XX", "view_XX", "view_XX", "view_XX", "view_XX"],
        ["view_XX", "view_XX", "view_XX", "view_XX", "view_XX"],
        ["view_XX", "view_XX", "view_XX", "view_XX", "view_XX"],
        ["view_XX", "view_XX", "view_XX", "view_XX", "view_XX"]
      ],
      "disparities": {
        "p1": 0.0,
        "p2": 0.0,
        "p3": 0.0,
        "p4": 0.0,
        "p5": 0.0,
        "p6": 0.0,
        "p7": 0.0,
        "p8": 0.0
      }
    },
    "scene_B": {
      "camera_grid": [
        ["view_XX", "view_XX", "view_XX", "view_XX", "view_XX"],
        ["view_XX", "view_XX", "view_XX", "view_XX", "view_XX"],
        ["view_XX", "view_XX", "view_XX", "view_XX", "view_XX"],
        ["view_XX", "view_XX", "view_XX", "view_XX", "view_XX"],
        ["view_XX", "view_XX", "view_XX", "view_XX", "view_XX"]
      ],
      "disparities": {
        "p1": 0.0,
        "p2": 0.0,
        "p3": 0.0,
        "p4": 0.0,
        "p5": 0.0,
        "p6": 0.0,
        "p7": 0.0,
        "p8": 0.0
      }
    }
  }
}
```

### Grading Requirements

Reward is strict binary `{0, 1}`:
- `camera_grid` for each scene must be a `5×5` list of strings (`camera_grid[r][c]` for `0 <= r, c <= 4`) forming an exact bijection of `"view_01"` .. `"view_25"` that matches the true 2D camera array layout (`25/25` views in `"scene_A"` and `25/25` views in `"scene_B"`).
- `disparities` for each scene must map exact keys `"p1"` .. `"p8"` to finite numeric values (in pixels per $5 \times 5$ grid step) satisfying `|pred - gt| <= 0.10` (inclusive, evaluated directly on unrounded floating-point values) for **all 16/16** query points across both scenes.
- **Reward = 1** if and only if both camera grids and all 16 disparity estimates pass; **0** otherwise.
