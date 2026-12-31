## Task

Transcribe the chronological sequence of musical notes plucked on the guitar in the silent video.

## Inputs

- Input video: `/workspace/input.mp4`

## Requirements

Formatting rules:
- `events` is a chronological list of pluck events from start to end of the video.
- Each event is a non-empty list of scientific pitch names played on that pluck (1 note for a single-string pluck; multiple notes sorted from lowest to highest pitch if multiple strings are plucked together).
- Use standard scientific pitch notation (e.g., `E2`, `F3`, `A#3` or `Bb3`, `C4`, `D4`, `F4`). Enharmonic equivalents (such as `A#3` and `Bb3`) are treated as identical.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "events": [
    ["<note>", ...],
    ...
  ]
}
```

Example format:

```json
{
  "events": [
    ["A3"],
    ["E3"],
    ["C4", "E4"]
  ]
}
```

## Scoring

The verifier assigns a binary reward of `0` or `1`.
