## Task

Transcribe the exact chronological sequence of musical notes played on the erhu in the silent video, using scientific pitch notation (e.g., `D4`, `F#4`, `A4`).

## Inputs

- Input video: `/workspace/input.mp4`

## Requirements

Use standard scientific pitch notation where middle C is `C4` and accidentals use `#` or `b`.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "notes": ["<pitch1>", "<pitch2>", "..."]
}
```

## Scoring

The verifier assigns a binary reward of `0` or `1`.
