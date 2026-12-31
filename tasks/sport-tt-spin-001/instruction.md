## Task

For each serve, determine whether the vertical spin component is `"topspin"` or `"backspin"`.

## Inputs

The video shows eight table tennis serves (`Serve 1` through `Serve 8`).

- Input video: `/workspace/input.mp4`

## Requirements

Give one spin classification per serve.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "serves": {
    "1": "<topspin|backspin>",
    "2": "<topspin|backspin>",
    "3": "<topspin|backspin>",
    "4": "<topspin|backspin>",
    "5": "<topspin|backspin>",
    "6": "<topspin|backspin>",
    "7": "<topspin|backspin>",
    "8": "<topspin|backspin>"
  }
}
```

Example format:

```json
{
  "serves": {
    "1": "topspin",
    "2": "backspin",
    "3": "backspin",
    "4": "topspin",
    "5": "topspin",
    "6": "backspin",
    "7": "topspin",
    "8": "backspin"
  }
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
