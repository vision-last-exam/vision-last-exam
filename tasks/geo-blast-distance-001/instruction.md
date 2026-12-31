## Task

For each of the 5 clips, estimate the distance `distance_m` (in meters) from the camera to the explosion/eruption source.

## Inputs

The video `/workspace/input.mp4` (`960×540`, `30 fps`, `58.3 s`, with `48 kHz` audio) contains 5 real-time field recordings (`Clip 1` through `Clip 5`) of distant blasts, structural demolitions, and a volcanic eruption, each preceded by a brief title card.

- Input video: `/workspace/input.mp4`

## Requirements

Report one distance in meters per clip.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "distances_m": {
    "clip_1": <number>,
    "clip_2": <number>,
    "clip_3": <number>,
    "clip_4": <number>,
    "clip_5": <number>
  }
}
```

## Scoring

The verifier assigns a binary reward of `0` or `1`.
