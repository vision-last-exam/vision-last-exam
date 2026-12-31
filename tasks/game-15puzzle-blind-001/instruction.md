## Task

Determine the final 4x4 board configuration of the 15-puzzle at the end of the video.

## Inputs

- Input video: `/workspace/input.mp4`

## Requirements

- `grid` must be a 4x4 two-dimensional array of integers representing the 16 cells ordered top-to-bottom (rows 0–3) and left-to-right (columns 0–3).
- Use integers `1` through `15` for the numbered tiles and `0` for the empty slot.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "grid": [
    [r0c0, r0c1, r0c2, r0c3],
    [r1c0, r1c1, r1c2, r1c3],
    [r2c0, r2c1, r2c2, r2c3],
    [r3c0, r3c1, r3c2, r3c3]
  ]
}
```

Example format:

```json
{
  "grid": [
    [1, 2, 3, 4],
    [5, 6, 7, 8],
    [9, 10, 11, 12],
    [13, 14, 15, 0]
  ]
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
