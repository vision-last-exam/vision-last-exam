## Task

Estimate the vehicle's instantaneous speed (in km/h) at the following five timestamps in the video: `5`, `10`, `15`, `23`, and `26` seconds.

## Inputs

- Input video: `/workspace/input.mp4`

## Requirements

Each value must be a non-negative number representing the estimated speed in km/h at that timestamp.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "speeds_kmh": {
    "5": <number>,
    "10": <number>,
    "15": <number>,
    "23": <number>,
    "26": <number>
  }
}
```

Example format:

```json
{
  "speeds_kmh": {
    "5": 250,
    "10": 120,
    "15": 200,
    "23": 140,
    "26": 180
  }
}
```

## Scoring

The verifier assigns a binary reward of `0` or `1`.
