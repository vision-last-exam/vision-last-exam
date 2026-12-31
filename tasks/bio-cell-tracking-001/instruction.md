## Task

Track all 6 initial cells (`C1`–`C6`) continuously from `frame 0` through `frame 114` and report a pixel coordinate `[x, y]` lying inside each cell's body at two query frames:
1. **`frame_057`** (0-indexed frame `57`, `t = 5.7 s`)
2. **`frame_114`** (0-indexed final frame `114`, `t = 11.4 s`)

## Inputs

You are given a live-cell phase-contrast microscopy time-lapse video `/workspace/input.mp4` (`696×520`, `10 fps`, `115` contiguous frames indexed `0` through `114`, total duration `11.5 s`, silent) capturing migrating and deforming U373 glioblastoma-astrocytoma cells in vitro.

In the initial frame (`frame 0`), 6 target cells (`C1` through `C6`) are labeled in `/workspace/frame_000_labeled.png` at the following initial pixel centroids (`x` rightward in `[0, 695]`, `y` downward in `[0, 519]`):
- `C1`: `[76.5, 108.4]`
- `C2`: `[169.8, 67.4]`
- `C3`: `[267.9, 169.6]`
- `C4`: `[371.6, 370.9]`
- `C5`: `[246.5, 437.3]`
- `C6`: `[527.1, 341.2]`

- Input video: `/workspace/input.mp4`
- Initial labeled reference frame: `/workspace/frame_000_labeled.png`

## Requirements

Over the 115 frames, these translucent, halo-rimmed cells migrate across the field of view, extend pseudopodia, dramatically deform (and round up), pass close to neighboring cells, and an additional unlabeled distractor cell enters from the lower-left boundary mid-sequence.

## Output Format

- Output file: `/workspace/answer.json`

Write `/workspace/answer.json` with this exact JSON schema:

```json
{
  "frame_057": {
    "C1": [x, y],
    "C2": [x, y],
    "C3": [x, y],
    "C4": [x, y],
    "C5": [x, y],
    "C6": [x, y]
  },
  "frame_114": {
    "C1": [x, y],
    "C2": [x, y],
    "C3": [x, y],
    "C4": [x, y],
    "C5": [x, y],
    "C6": [x, y]
  }
}
```

## Scoring

All 12 points must pass. Each coordinate is rounded to the nearest integer (ties to even). The resulting pixel must be in bounds and within 10 pixels, by Euclidean distance, of a pixel in the specified cell's mask at the requested frame.
