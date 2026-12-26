Estimate the vehicle's instantaneous speed (in km/h) at the following five timestamps in the video: `2`, `5`, `7`, `9`, and `12` seconds. Use elapsed time from the beginning of the file.

- Input video: `/workspace/input.mp4`
- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "speeds_kmh": {
    "2": <number>,
    "5": <number>,
    "7": <number>,
    "9": <number>,
    "12": <number>
  }
}
```

Each value must be a non-negative number representing the estimated speed in km/h at that timestamp.

All five estimated speeds must be within 5% of their respective reference speeds, inclusive.
