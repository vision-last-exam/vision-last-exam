# Recover a hidden two-zone light trace

A hand sweeps a short wand of colored blocks past the illuminated visor of a robot. An inspection camera kept only a side view of the scene. Recover **which way the wand passed, when its red middle block crossed row 100, and the loss of blue light in each half of the visor at every exposure**.

## Recordings

Both silent files are 320 × 272 at 30 fps. Split them into blocks of 24 consecutive frames. There are no separators or reversed clips. Use zero-based rows, columns and local frames throughout.

- `/workspace/receiver.mp4` contains four calibration blocks followed by 16 shuffled queries. The black region is a fixed mask. The hand, wand and illuminated visor are outside the retained area. Only the shoulder, part of the robot arm and torso, and some background remain in view. Look for weak changes of color and reflections. The robot arm can move independently.
- `/workspace/calibration.mp4` gives the direct view of the **same exposures** for the four calibration blocks only. Its crop starts 160 columns to the right and 184 rows above the receiver crop. Both are crops of one original exposure. Each block contains one transit. The four calibration transits in order are down at local frame 7, up at 8, down at 13 and up at 12.
- Query IDs are `01` through `16`. For query number k (1–16), the first frame in the receiver file is `24 × (k + 3)`.

## Measurements in the missing direct view

Use 8-bit RGB values on the original image scale. The reference comes from the decoded direct view before export. The calibration video uses the same crop and color conversion as its hidden counterparts.

**Transit.** In rows 0–259, find pixels with R > 160, R − B > 70 and R − G > 55. Ignore frames with fewer than 50 such pixels. The crossing frame is the one whose mean qualifying row is closest to 100, with ties going to the earlier frame. Increasing row through the crossing means `down`, decreasing row means `up`.

**Light loss.** The two detector rectangles both cover columns 64–239 inclusive. The upper one covers rows 0–107 and the lower one rows 108–215. For each rectangle separately,

1. In each frame t, calculate Q(t) by summing `max(B − R, 0)` over its pixels. Subtract in signed arithmetic.
2. Let Q₀ be the median of the six Q values at frames 0, 1, 2, 21, 22, 23. Average the middle two values.
3. The reference loss in parts per thousand is `L(t) = 1000 × max(0, 1 − Q(t)/Q₀)`. This measures recorded blue contrast. No absolute radiance calibration is needed.

## Answer and scoring

Write `/workspace/answer.json` as a regular UTF-8 JSON file of at most 65,536 bytes. Replace the placeholders below and include exactly one record per query. Each array has 24 integers in frame order, including the quiet frames.

```json
{
  "passes": {
    "<two-digit ID>": {
      "direction": "<direction>",
      "frame": <integer>,
      "upper": [<24 integers>],
      "lower": [<24 integers>]
    }
  }
}
```

Use only these fields, exact case, local frame indices 0–23, and integer estimates 0–1000 for both arrays. Duplicate, missing, extra or whitespace-padded keys, booleans, floats, nonstandard constants and malformed answers score 0.

For each query let E be the sum of squared errors `(estimate − L)²` over both rectangles and all 24 frames, and let T be the corresponding sum of `L²`. References are not rounded. Reward is 1 only when all of the following hold, and 0 otherwise.

- All 16 directions are correct and each crossing frame is within two frames of its reference, inclusive.
- For every query, `E ≤ 0.36 × T` (relative Euclidean error at most 60%).
- Across the 16 queries, `sum(E) ≤ 0.16 × sum(T)` (joint relative Euclidean error at most 40%).
