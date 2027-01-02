# Multi-Swine Persistent Identity Tracking Across Active Pen Crossings

## Overview

You are given **two strictly disjoint silent overhead livestock barn videos** and exact start/end torso coordinates under `/workspace/`:

- `/workspace/clip_a.mp4`: `286` frames (`800x500`, `10 fps`, `28.6 s`), daytime RGB view of an open orange-slatted pen with **`17` marked visually unmarked pigs** (`S01`..`S17` at frame `0` -> `E01`..`E17` at frame `285`).
- `/workspace/clip_b.mp4`: `620` frames (`800x482`, `10 fps`, `62.0 s`), nighttime monochrome infrared view of a concrete-slatted pen with **`13` marked visually unmarked pigs** (`S01`..`S13` at frame `0` -> `E01`..`E13` at frame `619`).
- `/workspace/markers.json`: Exact pixel `(x, y)` torso centers (`center_xy`) for every start marker (`start_markers` at `frame 0`) and every independently shuffled end marker (`end_markers` at `frame N-1`) in both clips.

Every marked pig remains continuously inside the pen from frame `0` through frame `N-1` (unmarked background/resting pigs along the pen walls may also be present and should not be confused with the marked targets). Because all individuals in each pen are visually unmarked and nearly identical in color and size (and completely monochromatic in `clip_b`), recovering the start-to-end identities requires continuous spatiotemporal tracking across flank contacts, turns, and crossings.

## Output Format

Write your final answer as valid JSON to `/workspace/answer.json` with top-level keys `"clip_a"` and `"clip_b"`, each mapping every start ID (`"S01"`..`"S_k"`) bijectively to its corresponding end ID (`"E01"`..`"E_k"`):

```json
{
  "clip_a": {
    "S01": "<end_id>",
    "S02": "<end_id>",
    "S03": "<end_id>"
  },
  "clip_b": {
    "S01": "<end_id>",
    "S02": "<end_id>",
    "S03": "<end_id>"
  }
}
```

(Provide all `17` entries for `"clip_a"` and all `13` entries for `"clip_b"`.)

## Evaluation Criteria

- `/workspace/answer.json` must be valid JSON with no duplicate keys and no extra top-level or nested keys.
- `"clip_a"` must be a complete 17-to-17 bijection (`S01..S17` -> `E01..E17`) and `"clip_b"` must be a complete 13-to-13 bijection (`S01..S13` -> `E01..E13`).
- Scoring is strict binary (`1` if and only if all `30/30` start-to-end identities match ground truth exactly, otherwise `0`).
