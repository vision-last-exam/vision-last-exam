## Task

Determine the 3x3 sticker color grid of the **bottom face (`D`)** of the 3x3 Rubik's cube at the end of the video.

## Inputs

- Input video: `/workspace/input.mp4`

## Requirements

**Reading Order (Bottom Face `D`):**
At the end of the video, the cube is held upright facing the camera with its top face (`U`) facing upward, front face (`F`) facing the camera, left face (`L`) on the left, right face (`R`) on the right, back face (`B`) facing away, and bottom face (`D`) facing downward.

Report the bottom face (`D`) as viewed directly after tilting the cube upward by 90° toward you (bringing the front face upward to the top and the bottom face directly into view, keeping left on the left and right on the right):
- Row 0 is the row closest to the front face (`F`), ordered left-to-right (col 0 on the left, col 2 on the right).
- Row 1 is the middle row, ordered left-to-right.
- Row 2 is the row closest to the back face (`B`), ordered left-to-right.

- `grid` must be a 3x3 two-dimensional array of single-letter uppercase color codes:
  - `"W"` = White
  - `"Y"` = Yellow
  - `"R"` = Red
  - `"O"` = Orange
  - `"G"` = Green
  - `"B"` = Blue

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "grid": [
    [r0c0, r0c1, r0c2],
    [r1c0, r1c1, r1c2],
    [r2c0, r2c1, r2c2]
  ]
}
```

Example format:

```json
{
  "grid": [
    ["W", "R", "B"],
    ["O", "G", "Y"],
    ["R", "W", "G"]
  ]
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
