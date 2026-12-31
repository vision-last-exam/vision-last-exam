## Task

Estimate the rider's heart rate from facial video during active recovery after strenuous cycling.

## Inputs

The silent file `/workspace/input.mp4` contains six separate 9-second clips of the same rider at 60 frames per second. The clips are presented out of chronological order. Each is a continuous shot. Use only this file. Do not look up the rider, the source video or external recordings.

| Clip | File time in seconds | Frame range, zero-based |
|---|---|---|
| A | [0, 9) | [0, 540) |
| B | [9, 18) | [540, 1080) |
| C | [18, 27) | [1080, 1620) |
| D | [27, 36) | [1620, 2160) |
| E | [36, 45) | [2160, 2700) |
| F | [45, 54) | [2700, 3240) |

## Requirements

For each clip, estimate the mean heart rate in beats per minute (BPM) reported by an independent chest-strap monitor. The reference is the arithmetic mean of the nine displayed readings at 0.5, 1.5, ..., 8.5 seconds relative to the start of that clip, rounded to one decimal place. You may use the entire clip for each estimate. The target is heart rate, not pedaling cadence, breathing rate or a change between clips.

## Output Format

All intervals include the start and exclude the end. Write exactly one JSON object to `/workspace/answer.json`. Replace the six placeholders with finite nonnegative numbers, without units.

```json
{"bpm": {"A": <number>, "B": <number>, "C": <number>, "D": <number>, "E": <number>, "F": <number>}}
```

## Scoring

The score is 1 if every absolute error is at most 3 BPM and the mean absolute error over all six clips is at most 2 BPM. Otherwise the score is 0.
