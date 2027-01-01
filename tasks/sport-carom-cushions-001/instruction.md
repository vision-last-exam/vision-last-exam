# 3-Cushion Carom Billiards Rail-Sequence & 3rd-Cushion Impact Localization

You are given **10 silent overhead videos** (`clip_01.mp4` through `clip_10.mp4`) of professional three-cushion carom billiards shots in `/workspace/`.

## Table Geometry, Rail Labels & Normalized Coordinate

Every video is captured from a **locked-off, dead-vertical overhead camera** cropped tightly to the playing surface and rails (`592×322`, `30 fps`, no audio, no scoreboard, no faces). Across all 10 clips, the calibrated inner cushion-nose rectangle in pixel coordinates `(x, y)` is:

- `x_nose ∈ [25.5, 567.0]` (width `541.5 px`, left to right; 8 diamond intervals)
- `y_nose ∈ [25.5, 297.5]` (height `272.0 px`, top to bottom; 4 diamond intervals)

```
                   T  (Top long rail: y = 25.5; c3_pos 0.0 -> 1.0 left to right)
     ┌─────────────────────────────────────────────────────────────────────────┐
     │                                                                         │
  L  │                                                                         │  R
(x=  │                            playing cloth                                │(x=
25.5 │                                                                         │567.0
0→1  │                                                                         │0→1
T→B) │                                                                         │T→B)
     └─────────────────────────────────────────────────────────────────────────┘
                   B  (Bottom long rail: y = 297.5; c3_pos 0.0 -> 1.0 left to right)
```

In every clip:
- There are three balls: **white** (always the **cue ball** struck by the player), **yellow**, and **red**.
- Each clip starts strictly on the overhead view showing the shot setup/stroke and ends **strictly before the white cue ball contacts its first cushion** (around `130–140 ms` / `4` frames prior to first rail impact). Depending on the shot, the first object-ball collision (when present) may occur either shortly before or shortly after truncation, while some shots hit a cushion first.

## Your Task

For each clip `clip_01` through `clip_10`, analyze the cue stroke, cue-tip English/follow/draw spin, object-ball collision (when present), and post-collision cloth roll to jointly predict:

1. **`cushions`**: the **exact ordered sequence of the first 3 cushions** contacted by the **white cue ball**, as a 3-element JSON array drawn from `["T", "B", "L", "R"]` (adjacent repeats are impossible on a real cushion bounce; non-adjacent repeats such as `["T", "B", "T"]` are valid).
2. **`c3_pos`**: the **normalized impact position** along the **3rd cushion** (`cushions[2]`), defined as:
   - `(x_impact - 25.5) / (567.0 - 25.5)` if `cushions[2]` is `"T"` or `"B"` (`0.0` = left corner, `1.0` = right corner),
   - `(y_impact - 25.5) / (297.5 - 25.5)` if `cushions[2]` is `"L"` or `"R"` (`0.0` = top corner, `1.0` = bottom corner),
   clamped to `[0.0, 1.0]`.

The ground-truth `c3_pos` is measured by intersecting the sub-frame incoming and outgoing white-ball centerlines at the 3rd-cushion contact plane (verified mean incoming-vs-outgoing discrepancy `0.0036`, max `0.0090`).

## Output Format

Write your final answer to `/workspace/answer.json` with a single top-level `"predictions"` object mapping each of `"clip_01"`–`"clip_10"` to an object containing exactly `"cushions"` and `"c3_pos"`.

Illustrative format example (placeholder values, not the answer):

```json
{
  "predictions": {
    "clip_01": { "cushions": ["T", "R", "B"], "c3_pos": 0.42 },
    "clip_02": { "cushions": ["L", "B", "R"], "c3_pos": 0.65 },
    "clip_03": { "cushions": ["B", "L", "T"], "c3_pos": 0.30 },
    "clip_04": { "cushions": ["R", "T", "L"], "c3_pos": 0.55 },
    "clip_05": { "cushions": ["T", "B", "L"], "c3_pos": 0.48 },
    "clip_06": { "cushions": ["B", "R", "T"], "c3_pos": 0.72 },
    "clip_07": { "cushions": ["L", "T", "B"], "c3_pos": 0.25 },
    "clip_08": { "cushions": ["T", "L", "B"], "c3_pos": 0.80 },
    "clip_09": { "cushions": ["B", "T", "R"], "c3_pos": 0.35 },
    "clip_10": { "cushions": ["L", "T", "R"], "c3_pos": 0.60 }
  }
}
```

## Scoring

Exact strict all-or-nothing reward: **`1`** only if the JSON is valid and **all 10/10 clips** satisfy **both**:
1. `cushions` matches the exact ordered 3-cushion sequence, **and**
2. `|c3_pos - gt_c3_pos| <= 0.05` (`±0.4` diamond / `±27 px` on long rails `T`/`B`; `±0.2` diamond / `±13.6 px` on short rails `L`/`R`).

Otherwise **`0`**.
