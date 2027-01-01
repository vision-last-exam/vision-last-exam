# Archaeological Pompeii Fresco Fragment 2D Rigid Reassembly

You are given two fractured real-world Roman wall frescoes from the Pompeii Archaeological Park (`panel_a` and `panel_b`), shattered during WWII and digitized as RGBA fragment PNGs at uniform physical pixel scale (`transparent alpha = 0` outside the physical fragment plaster):

- **`/workspace/panel_a/`**: 17 real eroded fresco fragments (`a_01.png` through `a_17.png`).
- **`/workspace/panel_b/`**: 12 real eroded fresco fragments (`b_01.png` through `b_12.png`).

Because the plaster edges are physically weathered, chipped, and separated by missing mortar gaps, neighboring fragments often do not cleanly interlock like a synthetic jigsaw puzzle.

## Coordinate & Rotation Convention

In each panel, fragment `01` (`a_01.png` in `panel_a`, `b_01.png` in `panel_b`) is the **upright reference anchor**, fixed at rotation `0.0` degrees and position `(dx = 0.0, dy = 0.0)`.

Every other fragment (`a_02`..`a_17` and `b_02`..`b_12`) has been rotated by an arbitrary continuous angle and must be rigidly placed back into its panel's assembled coordinate frame:
- **`angle_deg`**: the **counterclockwise** rotation angle in degrees (`0.0 <= angle_deg < 360.0`, matching `PIL.Image.rotate(angle_deg, expand=True)` in standard image coordinates with `+x` right and `+y` down) required to rotate the input fragment image into the upright assembled orientation of anchor `01`.
- **`dx`, `dy`**: the assembled offset in pixels (`+x` right, `+y` down) from anchor `01`'s opaque mask centroid (`alpha > 128`) to the fragment's opaque mask centroid (`alpha > 128`) once rotated upright by `angle_deg`.

In other words, if you load a fragment PNG, rotate it counterclockwise by `angle_deg` (`im.rotate(angle_deg, expand=True)`), and translate it so its opaque (`alpha > 128`) centroid sits at `(anchor_cx + dx, anchor_cy + dy)`, all fragments reconstruct the 2D orthographic projection of the original Pompeii wall fresco. Because these are 2D orthographic scans of real 3D fractured plaster shards with beveled and undercut mortar edges, adjacent fragments can exhibit partial 2D alpha-mask overlap along beveled fracture seams (up to ~22% of a small shard's projected 2D area when a protruding lower mortar lip projects beneath an overhanging adjacent painted surface); solvers should therefore not enforce a strict zero-pixel 2D mask-overlap constraint.

## Objective & Scoring

Reconstruct the exact 2D rigid pose `{"angle_deg": ..., "dx": ..., "dy": ...}` for all **27 non-anchor fragments** (`a_02`..`a_17` in `panel_a` and `b_02`..`b_12` in `panel_b`).

A fragment passes if and only if:
1. Its predicted `angle_deg` is within **`15.0` degrees** (circular angular distance) of ground truth, **and**
2. Its predicted `[dx, dy]` centroid offset is within **`45.0` pixels** (Euclidean distance) of ground truth.

All 27 fragments must pass for full credit (`reward = 1`).

## Output Format

Write a single JSON file to `/workspace/answer.json` with exact top-level keys `"panel_a"` and `"panel_b"` (extra or duplicate keys are rejected), containing entries for all 16 non-anchor fragments `"a_02"`..`"a_17"` and all 11 non-anchor fragments `"b_02"`..`"b_12"`. Every pose value (`angle_deg`, `dx`, `dy`) must be a finite JSON number (no `NaN`/`Infinity` or booleans) satisfying `0.0 <= angle_deg < 360.0` and `|dx|, |dy| <= 1e6` (the truncated entries below illustrate the schema format only):

```json
{
  "panel_a": {
    "a_02": {"angle_deg": 45.0, "dx": -150.0, "dy": 80.0},
    "a_03": {"angle_deg": 210.5, "dx": 220.0, "dy": -60.0}
  },
  "panel_b": {
    "b_02": {"angle_deg": 135.0, "dx": 90.0, "dy": 140.0},
    "b_03": {"angle_deg": 300.0, "dx": -180.0, "dy": -95.0}
  }
}
```
