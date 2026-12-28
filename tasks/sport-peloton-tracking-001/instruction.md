# Follow the same riders through two checkpoints

## Workspace

In `/workspace/peloton.mp4`, you are given a **silent nadir-view aerial drone recording** (`960x540 @ 25.0 fps`, `501` frames = `20.04 s`, 0-indexed frames `0` through `500`, no audio) capturing a controlled mass-cycling peloton moving counterclockwise around a circular concrete track.

In `/workspace/seeds.json`, you are given:
- `track_center`: approximate pixel center `[cx, cy]` of the circular track,
- `riders`: exact `frame 0` `[x, y]` initial pixel centers for **14 seeded cyclists** (`rider_01` through `rider_14`, origin `(0, 0)` at top-left, `x` right, `y` down).

Over the 501 frames, the 14 seeded riders travel approximately `956` to `1,536` pixels (`0.64` to `1.15` laps). Riders pass between direct sunlight and deep shade and can ride side by side or overtake one another. Three additional cyclists are visible in the footage but are unseeded. Use the same rider-center convention as the initial points, not a wheel or a cast shadow.

## Task

Track each of the 14 seeded cyclists (`rider_01` through `rider_14`) from frame `0` through frame `500` and report every rider's pixel position at **two checkpoints**:
- `mid_center`: `[x, y]` at frame `250`, and
- `final_center`: `[x, y]` at frame `500`.

## Output Format

Write `/workspace/answer.json` as a regular UTF-8 JSON file of at most 1 MiB.

Rules:
- Top-level JSON object must contain only the key `"riders"`, mapping exact keys `"rider_01"` through `"rider_14"` (14 keys).
- Each rider object must contain exact keys `"mid_center"` and `"final_center"`, each a 2-element finite numeric `[x, y]` list inside `[0, 960] x [0, 540]`.
- Standard JSON only (no booleans as numbers, no `NaN`/`Infinity`, no duplicate or whitespace-colliding keys).

## Verification Criteria

Reward is `1` if and only if for **every** seeded rider (`rider_01` through `rider_14`) at **both** frame `250` (`mid_center`) and frame `500` (`final_center`):
1. The reported position is within `22.0` pixels Euclidean distance of that rider's reference center (inclusive, exact comparison before rounding), **and**
2. The reported position is **strictly closer** in Euclidean distance to that rider's own reference center than to any other seeded rider's reference center at that checkpoint (making all 14 acceptance regions pairwise disjoint at each checkpoint).

Only these 28 keyed checkpoint positions are scored, not intermediate frames. Otherwise reward is `0`.
