## Task

Transcribe the exact sequence of musical notes played in the silent piano video, in chronological order.

## Inputs

- Input video: `/workspace/input.mp4`

## Requirements

Use standard scientific pitch notation on a standard 88-key piano (`A0` to `C8`), where middle C is `C4` and accidentals use `#` or `b` (for example, `C4`, `F#4`, `Bb4`).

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
