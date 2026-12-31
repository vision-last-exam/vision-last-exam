## Task

A 500-piece rectangular jigsaw is laid out face up. Determine where each of 30 specified pieces belongs in the completed picture, and which clockwise quarter-turn brings it from its loose orientation into its final orientation.

## Inputs

- /workspace/input.mp4 shows the pieces being laid out. The last frame is the reference pose.
- /workspace/pieces.png is the clean, native-resolution still from the same instant.
- /workspace/targets.json gives each ID and an interior point (x, y) in pixels in pieces.png. The top-left pixel is (0, 0). x increases rightwards and y downwards.
- /workspace/index.png shows the same points numbered for convenience. Use the clean image to inspect any detail covered by the numbers.

## Requirements

Use only these files and local computation. Do not look up an external image, video or product. The completed picture is portrait, with any printed lettering reading upright and normally from left to right. Do not mirror the pieces.

## Output Format

Write /workspace/answer.json as a JSON object with a single key "pieces" containing an array of 30 objects. Each object must have exactly four integer fields.

- "id" is the target number from 1 through 30, used once each, in any order.
- "row" runs from 1 at the top to 25 at the bottom of the completed picture.
- "col" runs from 1 at the left to 20 at the right. No two targets may share a cell.
- "rotation" is 0, 90, 180 or 270 degrees CLOCKWISE applied to the loose piece as seen in pieces.png to fit the upright board. Ignore the small tilt of the piece on the table and perspective. Use the nearest quarter-turn. For example, if the edge currently facing right must face down, report 90.

The cell is determined by the piece body, excluding the tabs.

Use UTF-8 JSON without a byte order mark, no duplicate keys, and a maximum file size of 64 KiB.

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "pieces": [
    {"id": <int>, "row": <int>, "col": <int>, "rotation": <0|90|180|270>}
  ]
}
```

## Scoring

Score is 1 only for all 30 exact placements and rotations. Incomplete, malformed or otherwise incorrect answers score 0.
