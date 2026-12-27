# Zero-Swap Multi-Cell Motility Tracking in Clinical Phase-Contrast Microscopy

## Workspace

In `/workspace/clips/`, you are given **4 silent clinical phase-contrast optical microscopy videos** (`clips/sample_01.mp4` through `clips/sample_04.mp4`, `1280x1024` at `60 fps`, `200` frames each = `frame 0` through `frame 199`, no audio) recorded from four clinical andrology samples containing between `89` and `260` motile and immotile cells per field of view.

In `/workspace/seeds.json`, you are given the exact **frame-0 head center `[x, y]`** (in pixels, `0 <= x < 1280`, `0 <= y < 1024`) for a set of `26` progressively swimming target cells (`cell_01`, `cell_02`, ...) across the four clips.

During each 200-frame recording, the seeded cells swim rapidly (`~65` to `480` pixels net displacement) with high-frequency lateral head oscillation while crossing closely past numerous identical-appearance swimming and stationary neighboring cells.

## Task

Track **every seeded cell** continuously from **frame 0** to the **final frame (frame 199)** without identity swaps, and report its final head center `[x, y]` on **frame 199**.

## Output Format

Write your final answer to `/workspace/answer.json` as strict UTF-8 JSON containing **only** the top-level key `"samples"`, mapping `"sample_01"` through `"sample_04"` each to an object mapping every seeded cell ID (`"cell_01"`, ...) from `/workspace/seeds.json` to its predicted final `[x, y]` coordinate pair on frame 199 (`0 <= x < 1280`, `0 <= y < 1024`). Reject duplicate or whitespace-colliding keys, `NaN`, and `Infinity`.

Illustrative schema example (placeholder values only):

```json
{
  "samples": {
    "sample_01": {
      "cell_01": [412.5, 628.0],
      "cell_02": [895.0, 214.5]
    }
  }
}
```

## Scoring

- Binary reward (`1` or `0`).
- Every seeded cell across all 4 samples (`26` cells total) must satisfy `hypot(x_pred - x_gt, y_pred - y_gt) <= 18.0` pixels on frame 199 (exact unrounded inclusive threshold).
- Any single identity swap, missed cell, error `> 18.0` pixels, extra/missing key, or invalid JSON yields reward `0`.
