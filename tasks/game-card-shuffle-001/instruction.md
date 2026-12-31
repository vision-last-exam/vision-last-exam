## Task

Identify the three face-down playing cards placed on the table at the end of the video, ordered from left to right.

## Inputs

- Input video: `/workspace/input.mp4`

## Requirements

Use standard card codes combining rank and suit:
- Ranks: `A`, `2`, `3`, `4`, `5`, `6`, `7`, `8`, `9`, `10`, `J`, `Q`, `K`
- Suits: `S` (Spades), `H` (Hearts), `D` (Diamonds), `C` (Clubs)

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "cards": ["<left>", "<middle>", "<right>"]
}
```

Example format:

```json
{
  "cards": ["AS", "10H", "KD"]
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
