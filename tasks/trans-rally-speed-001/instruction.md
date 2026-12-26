Estimate the vehicle's instantaneous speed (in km/h) at the following five timestamps in the video: `4`, `9`, `16`, `21`, and `24` seconds. The video contains two segments with a cut at 13 seconds. Use elapsed time from the beginning of the file for both segments.

- Input video: `/workspace/input.mp4`
- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "speeds_kmh": {
    "4": <number>,
    "9": <number>,
    "16": <number>,
    "21": <number>,
    "24": <number>
  }
}
```

Each value must be a non-negative number representing the estimated speed in km/h at that timestamp.

All five estimated speeds must be within 5% of their respective reference speeds, inclusive.
