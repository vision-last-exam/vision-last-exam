# Individual Identity Tracking in Dense Zebrafish Schools

## Workspace

In `/workspace/`, you are given:

- `clips/tank_01.mp4` through `clips/tank_05.mp4`: five silent overhead grayscale laboratory tank recordings at `30 fps` (`150` to `240` frames per clip; `800x810` or `788x780` pixels) showing groups of visually identical juvenile zebrafish swimming freely and crossing paths over a bright arena floor.
- `seeds.json`: the frame-`0` body centroid pixel coordinates `[x, y]` (`x` rightward from left edge `0`, `y` downward from top edge `0`) for every individual fish in each clip (`44` individuals total: `F01`–`F10` in the four 10-fish clips and `F01`–`F04` in the 4-fish clip).

## Task

For every clip `tank_01` through `tank_05` and every seeded fish ID in `seeds.json`, track that exact individual continuously from frame `0` through all close approaches, body-over-body overlaps, and wall turns to the **final frame** of that clip (frame `N - 1`, where `N` is the total frame count of the clip), and report its final-frame body centroid `[x, y]` in pixel coordinates.

Because all individuals within a tank are visually near-identical and repeatedly merge into overlapping silhouettes during crossings, maintaining exact individual identity without swaps is essential.

## Output Format

Write your final answer to `/workspace/answer.json` as strict UTF-8 JSON with **only** the top-level key `"clips"`. Every clip ID (`tank_01`..`tank_05`) and every fish ID present in `seeds.json` must appear exactly once, with no missing, extra, duplicate, or whitespace-colliding keys. Each value must be a two-element list `[x, y]` of finite numbers within the clip's pixel bounds `0 <= x < width` and `0 <= y < height` (booleans, `null`, `NaN`, and `Infinity` are invalid).

Illustrative schema example (placeholder values only):

```json
{
  "clips": {
    "tank_01": {
      "F01": [120.5, 240.0],
      "F02": [310.2, 415.8]
    }
  }
}
```

## Scoring

- Binary reward (`1` or `0`).
- Every one of the `44` individuals across all `5` clips must satisfy `hypot(x_pred - x_gt, y_pred - y_gt) <= 18.0` pixels (exact unrounded inclusive threshold) on the clip's final frame.
- Any identity swap, missing or extra key, out-of-bounds coordinate, or malformed JSON yields reward `0`.
