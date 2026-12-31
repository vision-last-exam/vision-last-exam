## Task

The video shows 6 pouring clips (`Pour 1` through `Pour 6`) with the receiving vessel interior and scale masked out. For each clip, estimate the total mass of water poured during the clip, in grams (`g`).

## Inputs

- Input video: `/workspace/input.mp4`

## Requirements

Each value must be a non-negative number representing the estimated total mass of water poured (in grams) during that clip.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "pours_g": {
    "1": <number>,
    "2": <number>,
    "3": <number>,
    "4": <number>,
    "5": <number>,
    "6": <number>
  }
}
```

Example format:

```json
{
  "pours_g": {
    "1": 80.0,
    "2": 45.0,
    "3": 60.0,
    "4": 50.0,
    "5": 70.0,
    "6": 40.0
  }
}
```

## Scoring

For each of the six pours, the absolute relative error is the absolute difference between the predicted and measured masses divided by the measured mass. To pass, no error may exceed 15% and the arithmetic mean of the six errors must not exceed 10%.
