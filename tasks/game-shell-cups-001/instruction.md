# Real-World Three-Cup Shell-Game Object Permanence Tracking

## Workspace

In `/workspace/clips/`, you are given **30 silent real-world shell-game videos** (`clips/game_01.mp4` through `clips/game_30.mp4`, `640x480`, `30 fps`), filmed from an overhead table camera across two tabletop environments (light tabletop and dark tabletop).

In each recording:
1. A small red ball is placed on the table and concealed underneath one of three visually identical turquoise paper cups arranged in a horizontal row.
2. Human hands rapidly shuffle and swap the identical cups across the table multiple times, with crossings and hand occlusions.
3. The hands withdraw and all three cups come to rest in a horizontal row (`"left"`, `"center"`, and `"right"`, ordered from left to right in image `x` coordinates) before the video ends.

## Task

For every game (`game_01` through `game_30`), determine which of the three final resting cup positions — `"left"`, `"center"`, or `"right"` (from viewer's left to right in the final frame) — conceals the red ball.

## Output Format

Write your final answer to `/workspace/answer.json` as strict UTF-8 JSON containing **only** the top-level key `"games"`, mapping every game ID (`"game_01"` through `"game_30"`) to its exact string slot label (`"left"`, `"center"`, or `"right"`). Reject duplicate or whitespace-colliding keys, `NaN`, and `Infinity`.

Illustrative schema example (placeholder values only):

```json
{
  "games": {
    "game_01": "center",
    "game_02": "left"
  }
}
```

## Scoring

- Binary reward (`1` or `0`).
- Exact match is required on **all 30** games (`30/30`, `100%` accuracy). Any wrong prediction, missing/extra key, invalid slot label, or malformed JSON yields reward `0`.
