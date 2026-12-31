## Task

Estimate the aircraft's cumulative signed heading change (in degrees, relative to `t = 0` seconds) at the following five timestamps in the video: `8`, `11`, `15`, `18`, and `26` seconds.

## Inputs

- Input video: `/workspace/input.mp4`

## Requirements

Use unwrapped continuous degrees with standard compass sign convention:
- Positive (`+`): net clockwise (right) heading change relative to `t = 0`
- Negative (`-`): net counter-clockwise (left) heading change relative to `t = 0`

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "heading_changes_deg": {
    "8": <number>,
    "11": <number>,
    "15": <number>,
    "18": <number>,
    "26": <number>
  }
}
```

Example format:

```json
{
  "heading_changes_deg": {
    "8": 25,
    "11": 60,
    "15": -40,
    "18": -10,
    "26": 45
  }
}
```

## Scoring

The verifier assigns a binary reward of `0` or `1`.
