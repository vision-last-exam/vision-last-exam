Estimate the vehicle's instantaneous speed (in km/h) at the following five timestamps in the video: `5`, `10`, `15`, `23`, and `26` seconds.

- Input video: `/workspace/input.mp4`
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

Each value must be a non-negative number representing the estimated speed in km/h at that timestamp.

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

All five estimated speeds must be within 5% of their respective reference speeds, inclusive.
