# Full-Lap Mass-Cycling Peloton Zero-Swap Multi-Rider Tracking

## Workspace

In `/workspace/peloton.mp4`, you are given a **silent nadir-view aerial drone recording** (`960x540 @ 25.0 fps`, `501` frames = `20.04 s`, 0-indexed frames `0` through `500`, no audio) capturing a controlled mass-cycling peloton racing counterclockwise around a circular concrete track.

In `/workspace/seeds.json`, you are given:
- `track_center`: approximate pixel center `[cx, cy]` of the circular track,
- `riders`: exact `frame 0` `[x, y]` initial pixel centroids for **14 seeded cyclists** (`rider_01` through `rider_14`, origin `(0, 0)` at top-left, `x` right, `y` down).

Over the 501 frames, each rider travels ~1,200 to 1,800 pixels (~0.85 to 1.35 full laps), repeatedly passing through sharp sunlit-to-building-shadow transitions, dappled tree shadows, strong cast bicycle shadows, and close wheel-to-wheel pack overtakes (with 3 additional unseeded riders also racing in the pack).

## Task

Track all 14 seeded cyclists (`rider_01` through `rider_14`) continuously from frame `0` through frame `500` without shadow lock-on or identity swaps onto neighboring cyclists, and report every rider's pixel position at **two checkpoints**:
- `mid_center`: `[x, y]` at frame `250`, and
- `final_center`: `[x, y]` at frame `500`.

## Output Format

Write `/workspace/answer.json` with the exact structure:

```json
{
  "riders": {
    "rider_01": {
      "mid_center": [512.0, 95.5],
      "final_center": [310.5, 412.0]
    },
    "rider_02": {
      "mid_center": [480.0, 102.0],
      "final_center": [295.0, 398.5]
    }
  }
}
```

Rules:
- Top-level JSON object must contain only the key `"riders"`, mapping exact keys `"rider_01"` through `"rider_14"` (14 keys).
- Each rider object must contain exact keys `"mid_center"` and `"final_center"`, each a 2-element finite numeric `[x, y]` list inside `[0, 960] x [0, 540]`.
- Standard JSON only (no `NaN`/`Infinity`, no duplicate keys).

## Verification Criteria

Your submission receives reward `1` if and only if every one of the 14 seeded riders matches the official trajectory ground truth within `25.0` pixels at **both** frame `250` (`mid_center`) and frame `500` (`final_center`) — all 28 checkpoints passing with zero swaps.
