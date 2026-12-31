## Task

Predict the final outcome of each of the 8 snooker shots shown in the video (`Shot 1` through `Shot 8`). Each shot clip is truncated shortly after impact.

## Inputs

- Input video: `/workspace/input.mp4`

## Requirements

For each shot, classify whether an object ball is potted into one of the six pockets (in the video's upright table orientation) or no object ball is potted (`miss`).

Each element must be one of the following 7 labels:
- `top_left` (upper-left corner pocket)
- `top_right` (upper-right corner pocket)
- `middle_left` (left side/middle pocket)
- `middle_right` (right side/middle pocket)
- `bottom_left` (lower-left corner pocket)
- `bottom_right` (lower-right corner pocket)
- `miss` (no object ball potted)

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "outcomes": [
    "<shot_1>",
    "<shot_2>",
    "<shot_3>",
    "<shot_4>",
    "<shot_5>",
    "<shot_6>",
    "<shot_7>",
    "<shot_8>"
  ]
}
```

Example format:

```json
{
  "outcomes": [
    "top_left",
    "miss",
    "bottom_right",
    "middle_left",
    "miss",
    "top_right",
    "miss",
    "bottom_left"
  ]
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
