# Flowing Epithelial Sheet Three-Way Cell Fate & Lineage Reconstruction

## Background and Workspace Files

`/workspace/` contains a live confocal microscopy time-lapse of a developing *Drosophila* notum epithelial sheet containing roughly 720 to 860 tightly packed polygonal cells with zero background gaps:

- `/workspace/notum.mp4`: A `60`-frame silent grayscale video (`0`-indexed frames `0` through `59`, `700x700` pixels at `6 fps` playback). Bright white E-cadherin junctional walls outline dark polygonal cell interiors under confocal shot noise. Across the 60 frames, the confluent cell sheet flows coherently by roughly 20–55 pixels while cells rearrange neighbors, divide, or shrink and disappear out of the plane.
- `/workspace/seeds.json`: A JSON object mapping thirty-two cell IDs (`"C01"` through `"C32"`) to `[x, y]` interior pixel coordinates (`x` rightward in `[0, 699]`, `y` downward in `[0, 699]`) identifying thirty-two area-matched polygonal cells on frame `0`.

Between frame `0` and frame `59`, each seeded cell follows one of three fates:
1. **`"divide"`** (mitosis): A new bright junctional membrane wall forms cleanly across the tracked cell interior, splitting it into two persistent daughter polygons.
2. **`"extrude"`** (delamination / cell loss): The tracked cell progressively shrinks in apical area until it collapses to a junctional vertex and disappears completely from the epithelial sheet before frame `59`.
3. **`"persist"`**: The tracked cell remains a single undivided cell all the way to the final frame (`frame 59`).

## Task

Track every one of the 32 seeded cells (`"C01"` through `"C32"`) from frame `0` through frame `59` in `/workspace/notum.mp4` and report:

- **`"fate"`**: `"divide"`, `"extrude"`, or `"persist"`.
- When `"fate" == "divide"`:
  - **`"event_frame"`**: Integer `0`-indexed frame in `1..59` on which the two daughter cells first appear separated by the newly formed dividing membrane wall.
  - **`"division_angle_deg"`**: Finite number in `[0, 180)` giving the undirected orientation angle in degrees (`atan2(y2 - y1, x2 - x1) mod 180`, `+x` right, `+y` down) of the axis connecting the two daughter cell centroids on `event_frame`.
  - **`"event_xy"`**: `null`, **`"final_xy"`**: `null`.
- When `"fate" == "extrude"`:
  - **`"event_frame"`**: Integer `0`-indexed frame in `1..59` on which the shrinking cell has completely disappeared from the sheet (one frame after its last visible frame).
  - **`"event_xy"`**: `[x, y]` finite pixel coordinates of the cell's last visible centroid right before disappearance.
  - **`"division_angle_deg"`**: `null`, **`"final_xy"`**: `null`.
- When `"fate" == "persist"`:
  - **`"final_xy"`**: `[x, y]` finite pixel coordinates of the tracked cell centroid on the final frame (`frame 59`).
  - **`"event_frame"`**: `null`, **`"division_angle_deg"`**: `null`, **`"event_xy"`**: `null`.

## Output Format

Write a single UTF-8 JSON file to `/workspace/answer.json`:

```json
{
  "cells": {
    "C01": {
      "fate": "divide",
      "event_frame": 33,
      "division_angle_deg": 86.5,
      "event_xy": null,
      "final_xy": null
    },
    "C02": {
      "fate": "extrude",
      "event_frame": 28,
      "division_angle_deg": null,
      "event_xy": [412.5, 224.0],
      "final_xy": null
    },
    "C03": {
      "fate": "persist",
      "event_frame": null,
      "division_angle_deg": null,
      "event_xy": null,
      "final_xy": [310.2, 198.4]
    }
  }
}
```

### Schema and Grading Rules

- Top-level JSON must contain only the key `"cells"`, mapping exact keys `"C01"` through `"C32"` (no missing, extra, or duplicate keys).
- Each cell object must contain exact keys `"fate"`, `"event_frame"`, `"division_angle_deg"`, `"event_xy"`, and `"final_xy"` with types and `null`s matching the fate above (no floats or booleans for integer frame fields).
- **Exact binary reward (`1` or `0`):** Every one of the 32 cells must match exact `"fate"` AND satisfy all inclusive bounds:
  - for `"divide"`: `|pred.event_frame - ref.event_frame| <= 2` frames AND undirected angular difference `min(|da|, 180 - |da|) <= 15.0` degrees;
  - for `"extrude"`: `|pred.event_frame - ref.event_frame| <= 3` frames AND Euclidean distance `hypot(pred_x - ref_x, pred_y - ref_y) <= 12.0` pixels;
  - for `"persist"`: Euclidean distance `hypot(pred_x - ref_x, pred_y - ref_y) <= 12.0` pixels.
- Any misclassified fate, out-of-tolerance frame/angle/position, missing cell, or malformed JSON scores `0`.
