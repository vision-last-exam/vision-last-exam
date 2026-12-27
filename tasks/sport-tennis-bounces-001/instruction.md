# Spatiotemporal Localization of Tennis Ball Court Bounces in Broadcast Rallies

## Workspace

In `/workspace/clips/`, you are given **8 silent professional tennis broadcast rally clips** (`clips/rally_01.mp4` through `clips/rally_08.mp4`, `1280x720` at `30 fps`, no audio) filmed from stationary court-level broadcast cameras across multiple tournament surfaces (clay, green hardcourt, and blue hardcourt).

During each rally, the small fast-moving tennis ball (`~4` to `12` pixels wide) travels repeatedly across the net, bouncing on the court surface and being struck by players' rackets.

## Task

For every rally clip (`rally_01` through `rally_08`), detect **every court bounce** — the exact moment the tennis ball strikes the court surface and rebounds upward — and report:

- `frame`: 0-indexed integer frame index (`0 <= frame < N_frames`) of the bounce impact;
- `center`: `[x, y]` pixel coordinates (`0 <= x < 1280`, `0 <= y < 720`, `x` rightward, `y` downward) of the ball's impact point on the court.

**Important:** Report **only court bounces** where the ball impacts the court surface. Do **not** report racket strikes (player hits), ball tosses, shadows, moving players, or stadium signage.

## Output Format

Write your final answer to `/workspace/answer.json` as strict UTF-8 JSON containing **only** the top-level key `"rallies"`, mapping `"rally_01"` through `"rally_10"` each to a list of court-bounce event objects. Each event object must contain **only** `"frame"` (strict integer) and `"center"` (two-element list `[x, y]` of finite numbers within `[0, 1280) x [0, 720)`). Reject duplicate or whitespace-colliding keys, `NaN`, and `Infinity`.

Illustrative schema example (placeholder values only):

```json
{
  "rallies": {
    "rally_01": [
      {"frame": 34, "center": [682.5, 224.0]},
      {"frame": 79, "center": [514.0, 468.5]}
    ]
  }
}
```

## Scoring

- Binary reward (`1` or `0`).
- Within every rally (`rally_01` through `rally_08`), submitted bounces are matched 1-to-1 against the ground-truth court bounces.
- A submitted event matches a reference court bounce iff `|frame_pred - frame_gt| <= 3` frames AND `hypot(x_pred - x_gt, y_pred - y_gt) <= 32.0` pixels (exact unrounded inclusive thresholds).
- Exact 1-to-1 bijection (`0` false positives and `0` false negatives) is required across **all 8 rallies**. Any missed bounce, false positive (such as a racket strike), extra/missing key, or invalid JSON yields reward `0`.
