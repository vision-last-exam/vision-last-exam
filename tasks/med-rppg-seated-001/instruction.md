## Task

Estimate the seated speaker's heart rate from facial video during natural speech, head turns and changes of expression.

## Inputs

The silent file `/workspace/input.mp4` contains three separate clips of one seated person at 60 frames per second. Each clip lasts 10 seconds. The clips are out of chronological order. Use only this file. Do not search for the speaker, the source or related recordings.

| Clip | File time in seconds | Frame range, zero-based |
|---|---|---|
| A | [0, 10) | [0, 600) |
| B | [10, 20) | [600, 1200) |
| C | [20, 30) | [1200, 1800) |

## Requirements

For each clip, estimate the mean heart rate in beats per minute (BPM) reported by an independent chest-strap monitor. Each reference is the arithmetic mean of the ten on-screen readings at 0.5, 1.5, ..., 9.5 seconds from the start of that clip. The display has been cropped out. You may use the entire clip to estimate its mean.

## Output Format

All intervals include the start and exclude the end. Write exactly one JSON object to `/workspace/answer.json`. Replace the three placeholders with finite nonnegative numbers, without units.

```json
{"bpm": {"A": <number>, "B": <number>, "C": <number>}}
```

## Scoring

The score is 1 if each absolute error is at most 3 BPM and the mean absolute error across all three clips is at most 2 BPM. Otherwise the score is 0.
