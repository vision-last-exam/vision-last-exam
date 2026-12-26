The video `/workspace/input.mp4` (`960×540`, `30 fps`, `64.5 s`, with `48 kHz` audio) contains 6 real-time unedited field recordings (`Clip 1` through `Clip 6`) of distant blasts, structural demolitions, and a volcanic eruption, each preceded by a brief title card.

For each of the 6 clips, estimate the distance `distance_m` (in meters) from the camera to the explosion/eruption source.

- Input video: `/workspace/input.mp4`
- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "distances_m": {
    "clip_1": <number>,
    "clip_2": <number>,
    "clip_3": <number>,
    "clip_4": <number>,
    "clip_5": <number>,
    "clip_6": <number>
  }
}
```

Reference distance uses acoustic propagation speed `340 m/s` from the visible event onset to the arriving shockwave. To earn reward `1`, all six predictions must satisfy `|pred - d| <= max(35.0, 0.05 * d)` meters (inclusive); otherwise reward is `0`.
