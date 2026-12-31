## Task

Identify the three face-down mahjong tiles at the following positions along the **bottom-left wall** (running diagonally from the left corner down-right to the bottom corner of the table), where the 17 two-tile stacks are indexed from `1` (leftmost stack, at the left corner) to `17` (rightmost stack, at the bottom corner):

1. Stack `10` from the left end (`8th` stack from the bottom-corner end), **top** tile
2. Stack `12` from the left end (`6th` stack from the bottom-corner end), **bottom** tile
3. Stack `13` from the left end (`5th` stack from the bottom-corner end), **top** tile

## Inputs

At the end of the video, all 136 mahjong tiles have been manually shuffled face-down and stacked into four two-layer walls of 17 stacks each around the center compass.

- Input video: `/workspace/input.mp4`

## Requirements

Use standard MPSZ Riichi mahjong tile codes:
- Characters (Manzu): `1m`–`9m` (red five: `0m`)
- Dots (Pinzu): `1p`–`9p` (red five: `0p`)
- Bamboo (Souzu): `1s`–`9s` (red five: `0s`)
- Honors (Jihai): `1z` (East), `2z` (South), `3z` (West), `4z` (North), `5z` (White Dragon), `6z` (Green Dragon), `7z` (Red Dragon)

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "tiles": ["<tile_1>", "<tile_2>", "<tile_3>"]
}
```

Example format:

```json
{
  "tiles": ["3m", "7s", "1z"]
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
