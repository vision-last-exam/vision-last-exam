## Task

For each of the 6 boards, determine:
1. `defect_type`: the exact defect class present on that board;
2. `centers_xy`: a list of `[x, y]` pixel coordinates (origin top-left) giving the center of every defect instance on that board.

## Inputs

The directory `/workspace/` contains 6 ultra-high-resolution industrial macro photographs of manufactured printed circuit boards (`board_1.jpg` through `board_6.jpg`, resolution `~2500–3056 px`).

- Input images: `/workspace/board_1.jpg` .. `/workspace/board_6.jpg`

## Requirements

Each board contains **3 to 5 microscopic manufacturing defects** belonging to exactly **one** of the 6 standard PCB defect classes (with all 6 classes appearing once across the 6 boards):
- `"missing_hole"`: A drill hole missing from a solder pad
- `"mouse_bite"`: Small jagged notches bitten out of a copper trace edge
- `"open_circuit"`: A hairline break/gap interrupting a continuous copper trace
- `"short"`: An unintended copper bridge shorting two adjacent traces
- `"spur"`: A tiny sharp copper protrusion jutting out from a trace edge
- `"spurious_copper"`: Isolated stray flecks/islands of unwanted copper between traces

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "boards": {
    "board_1": {"defect_type": "<class>", "centers_xy": [[x1, y1], ...]},
    "board_2": {"defect_type": "<class>", "centers_xy": [[x1, y1], ...]},
    "board_3": {"defect_type": "<class>", "centers_xy": [[x1, y1], ...]},
    "board_4": {"defect_type": "<class>", "centers_xy": [[x1, y1], ...]},
    "board_5": {"defect_type": "<class>", "centers_xy": [[x1, y1], ...]},
    "board_6": {"defect_type": "<class>", "centers_xy": [[x1, y1], ...]}
  }
}
```

## Scoring

All six defect types must be correct and the pooled localization F1 must be at least 0.85.

Within each board, points are processed in submission order. A point can match an unmatched reference box if it lies inside or on the box expanded by 25 pixels on each side. For a box with origin `(x, y)` and size `(w, h)`, the inclusive ranges are `[x - 25, x + w + 25]` and `[y - 25, y + h + 25]`. Among eligible boxes, the nearest center by Euclidean distance wins (first in reference order on an exact tie). Each match consumes one box.

Pool matches (TP), unmatched points (FP), and unmatched boxes (FN) across all boards before computing `F1 = 2 TP / (2 TP + FP + FN)`.
