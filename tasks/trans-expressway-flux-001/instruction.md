# Unseeded Two-Gate Expressway Traffic Flux and Vehicle Transit Reconstruction

## Workspace

In `/workspace/clips/`, you are given **6 silent fixed-camera highway overpass surveillance recordings** (`clips/hwy_01.mp4` through `clips/hwy_06.mp4`, `960x540 @ 25 fps`, `220` frames each, no audio) capturing multi-lane divided expressways.

In `/workspace/gates.json`, you are given for each clip (`hwy_01` through `hwy_06`):

- `roi_polygon`: list of `[x, y]` vertices defining the monitored **near-side carriageway** (strictly excluding vehicles on the opposite carriageway across the central median);
- `gate_axis`: `"x"` or `"y"`;
- `gate_1`: upstream entry gate coordinate along `gate_axis`;
- `gate_2`: downstream exit gate coordinate along `gate_axis`.

## Task

For every clip (`hwy_01` through `hwy_06`), detect and track **every motor vehicle** inside `roi_polygon` that crosses **`gate_1` first and then crosses `gate_2`** (strictly in order `gate_1 -> gate_2` with `exit_frame > entry_frame + 3`) within the clip, and report:

- `entry_frame`: 0-indexed integer frame when the vehicle's center crosses `gate_1`;
- `exit_frame`: 0-indexed integer frame when the same vehicle's center crosses `gate_2`;
- `exit_center`: `[x, y]` pixel coordinates (`0 <= x < 960`, `0 <= y < 540`) of the vehicle's center as it crosses `gate_2`.

Vehicles that are already past `gate_1` at frame 0, have not yet reached `gate_2` by the final frame, or travel outside `roi_polygon` must **not** be reported.

## Output Format

Write your final answer to `/workspace/answer.json` as strict UTF-8 JSON containing **only** the top-level key `"clips"`, mapping `"hwy_01"` through `"hwy_06"` each to a list of vehicle-passage objects. Each object must contain **exact keys** `"entry_frame"`, `"exit_frame"`, and `"exit_center"`. Reject duplicate or whitespace-colliding keys, `NaN`, and `Infinity`.

Illustrative schema example (placeholder values only):

```json
{
  "clips": {
    "hwy_01": [
      {"entry_frame": 18, "exit_frame": 47, "exit_center": [730.0, 294.5]},
      {"entry_frame": 62, "exit_frame": 95, "exit_center": [730.0, 381.0]}
    ]
  }
}
```

## Scoring

- Binary reward (`1` or `0`).
- Within every clip (`hwy_01` through `hwy_06`), submitted vehicle passages are matched 1-to-1 against the ground-truth passages.
- A submitted passage matches a ground-truth passage iff `|entry_frame_pred - entry_frame_gt| <= 5` frames AND `|exit_frame_pred - exit_frame_gt| <= 5` frames AND `hypot(x_pred - x_gt, y_pred - y_gt) <= 65.0` pixels (exact unrounded inclusive thresholds).
- Exact 1-to-1 bijection (`0` false positives and `0` false negatives) is required across **all 6 clips (43 passages total)**. Any missed vehicle, false positive, extra/missing key, or invalid JSON yields reward `0`.
