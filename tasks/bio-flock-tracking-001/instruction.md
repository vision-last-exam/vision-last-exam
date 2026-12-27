# Dense Collective-Flock Individual Sheep Identity Tracking from Aerial Drone Video

## Workspace

In `/workspace/clips/`, you are given **4 silent nadir-view drone surveillance recordings** (`clips/flock_01.mp4` through `clips/flock_04.mp4`, `720x540 @ 9.0 fps`, `37` to `66` frames each, no audio) capturing a tightly packed flock of 45 to 47 visually identical sheep streaming down a fenced pasture corridor.

In `/workspace/seeds.json`, you are given for each clip (`flock_01` through `flock_04`):
- `num_frames`: total number of frames `N` (0-indexed `0 .. N - 1`);
- `sheep`: a list of seeded individual sheep (`29` total across all 4 clips), each specifying:
  - `sheep_id` (e.g. `"sheep_01"`),
  - `init_center`: `[x, y]` centroid at frame `0`,
  - `init_box`: `[x, y, w, h]` bounding box at frame `0` (top-left `(x, y)`, width `w`, height `h`; origin `(0, 0)` at top-left, `x` right, `y` down).

## Task

Track every seeded sheep from frame `0` through the final frame (`N - 1`) without drifting onto the textured ground or swapping identity onto neighboring shoulder-to-shoulder flockmates, and report each sheep's final `[x, y]` center position at frame `N - 1`.

## Output Format

Write `/workspace/answer.json` with the exact structure:

```json
{
  "clips": {
    "flock_01": {
      "sheep_01": [412.5, 468.0],
      "sheep_02": [356.0, 441.5]
    },
    "flock_02": {
      "sheep_01": [290.5, 495.0]
    }
  }
}
```

Rules:
- Top-level JSON object must contain only the key `"clips"`, mapping exact clip IDs `"flock_01"` through `"flock_04"`.
- Each clip object must map every seeded `sheep_id` listed in `/workspace/seeds.json` for that clip (no missing or extra IDs) to a 2-element numeric `[x, y]` list inside `[0, 720] x [0, 540]`.
- Standard JSON only (no `NaN`/`Infinity`, no duplicate keys).

## Verification Criteria

Your submission receives reward `1` if and only if every one of the `29` seeded sheep across all 4 clips has its predicted final `[x, y]` position within `24.0` pixels of the human MOT ground-truth centroid at frame `N - 1` AND inside that sheep's `8`-pixel-padded ground-truth bounding box.
