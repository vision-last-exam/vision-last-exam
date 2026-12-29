# SWIR Multi-Drone Persistent Tracking

Twelve silent monochrome short-wave infrared (SWIR) recordings captured from stationary ground-based cameras are in `/workspace`: `clip_01.mp4` through `clip_12.mp4`. Every clip has frame resolution `960x768` pixels (origin `(0, 0)` at top-left, `x` rightward in `[0, 960)`, `y` downward in `[0, 768)`) at `15.0` fps, with `T` zero-indexed frames `0, 1, ..., T - 1` (`T` varies by clip).

The recordings span morning, afternoon, and night SWIR imaging conditions with diverse backgrounds (clear dark sky, drifting bright clouds, high-ISO night grain, and wind-swayed bright tree canopies). Target drones vary widely in apparent size, speed (from nearly stationary hovering to fast multi-body-length jumps between consecutive frames), and contrast polarity (darker or brighter than the local background).

## Task

For each clip `clip_01` through `clip_12`, detect and track every **persistent multirotor drone** (quadcopter) that remains visible throughout the entire clip (present from frame `0` through frame `T - 1`) and report its bounding-box center `[x, y]` at three anchor frames:

- `start`: frame `0`
- `mid`: frame `T // 2` (integer floor division)
- `end`: frame `T - 1`

### Inclusion and Exclusion Rules

1. **Include only persistent multirotor drones:** Report every multirotor drone present across the full clip span (from frame `0` to frame `T - 1`). Maintain continuous track identity through close crossings and overlaps so that `start`, `mid`, and `end` in each entry belong to the same physical drone.
2. **Exclude fixed-wing aircraft (airplanes):** Some clips contain fixed-wing airplanes that cruise across the frame along smooth, straight linear trajectories (even if visible across the entire clip). Do **not** include airplanes.
3. **Exclude transient birds and background clutter:** Some clips contain birds entering or exiting mid-clip, darting briefly, or crossing near drones, as well as drifting clouds and wind-swayed foliage. Do **not** include birds, clouds, foliage, or static structures.
4. **Zero-drone clips:** A clip may contain zero qualifying multirotor drones (for example, containing only an airplane or swaying trees). For any such clip, report an empty list `[]`.

## Output Format

Write strictly valid UTF-8 JSON (at most 1 MiB, no comments, no `NaN`/`Infinity`, no duplicate or whitespace-colliding keys) to `/workspace/answer.json` with the exact schema:

```json
{
  "clips": {
    "clip_01": [
      {
        "start": [123.4, 234.5],
        "mid": [145.6, 256.7],
        "end": [167.8, 278.9]
      }
    ],
    "clip_02": [],
    "...": [],
    "clip_12": []
  }
}
```

Schema constraints:
- The top-level JSON object must contain only the key `"clips"`.
- `"clips"` must contain exact keys `"clip_01"` through `"clip_12"` (all 12 keys, no missing or extra keys).
- Each clip value must be a JSON array (order of drones within a clip does not matter).
- Each drone object must contain only the keys `"start"`, `"mid"`, and `"end"`.
- Each anchor value must be a 2-element JSON array `[x, y]` of finite numbers (not booleans or strings) satisfying `0 <= x < 960` and `0 <= y < 768`.

## Verification and Scoring

Scoring is strictly binary (`1` or `0`). Reward is `1` if and only if **every** clip (`clip_01` through `clip_12`) satisfies all of the following:
- Exact cardinality: the number of reported drones equals the exact ground-truth count (zero false positives and zero missed drones; zero-drone clips must be `[]`).
- Bijective track match with unambiguous anchor ownership: there exists a one-to-one assignment between reported drones and ground-truth drones such that for every matched pair, at **all three** anchor frames (`start` = frame `0`, `mid` = frame `T // 2`, `end` = frame `T - 1`):
  1. the Euclidean distance between the reported and ground-truth center is at most **`20.0` pixels (inclusive)**, and
  2. the reported anchor point is **strictly closer** (in Euclidean distance) to its matched ground-truth drone center than to any other ground-truth drone center in that clip at the same anchor frame.
