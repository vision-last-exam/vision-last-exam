Estimate the aircraft's cumulative signed heading change (in degrees, relative to `t = 0` seconds) at the following five timestamps in the video: `8`, `11`, `15`, `18`, and `26` seconds.

- Input video: `/workspace/input.mp4`
- Output file: `/workspace/answer.json`

Use unwrapped continuous degrees with standard compass sign convention:
- Positive (`+`): net clockwise (right) heading change relative to `t = 0`
- Negative (`-`): net counter-clockwise (left) heading change relative to `t = 0`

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

Each of the five unwrapped heading changes must be within 10 degrees of its reference, inclusive.
