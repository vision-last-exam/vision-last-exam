# Zero-Swap Tracking of Plastic Rearrangements in a Cyclically Sheared Soft Granular Layer

## Workspace

In `/workspace/clips/`, you are given **3 silent overhead laboratory videos** (`clips/cycle_01.mp4` through `clips/cycle_03.mp4`, `640x440 @ 30 fps`, no audio) of a quasi-2D layer of **`~528` identical neon-yellow soft granular disks** (`~11` pixels in diameter) subjected to cyclic shear and vibration inside a shear apparatus.

In `/workspace/seeds.json`, you are given the exact **frame-0 center `[x, y]`** (in pixels, `0 <= x < 640`, `0 <= y < 440`) of **12 target disks per clip** (`disk_01` through `disk_12`, `36` disks total) that undergo substantial **non-affine plastic rearrangements** and void-collapse flows during the shear cycle.

Because all `~528` disks have identical appearance and are densely packed (~11 px center-to-center spacing), global affine wall extrapolation fails by `12–130+` pixels and any single neighbor-exchange (`T1`) swap shifts a track by `~11` pixels.

## Task

Track **every seeded disk** (`disk_01` through `disk_12` in each clip) continuously from **frame 0** to the **final frame** of its clip without neighbor swaps, and report its final center `[x, y]` on the final frame.

## Output Format

Write your final answer to `/workspace/answer.json` as strict UTF-8 JSON containing **only** the top-level key `"cycles"`, mapping `"cycle_01"` through `"cycle_03"` each to an object mapping `"disk_01"` through `"disk_12"` to its predicted final `[x, y]` coordinates (`0 <= x < 640`, `0 <= y < 440`). Reject duplicate or whitespace-colliding keys, `NaN`, and `Infinity`.

Illustrative schema example (placeholder values only):

```json
{
  "cycles": {
    "cycle_01": {
      "disk_01": [214.5, 182.0],
      "disk_02": [348.0, 291.5]
    }
  }
}
```

## Scoring

- Binary reward (`1` or `0`).
- Every seeded disk across all 3 clips (`36` disks total) must satisfy `hypot(x_pred - x_gt, y_pred - y_gt) <= 4.5` pixels on the final frame (strictly less than half a particle radius; exact unrounded inclusive threshold).
- Any single neighbor swap, error `> 4.5` pixels, extra/missing key, or invalid JSON yields reward `0`.
