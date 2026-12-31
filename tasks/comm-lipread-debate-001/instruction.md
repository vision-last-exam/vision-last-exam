## Task

Transcribe the Mandarin Chinese speech spoken in the silent video.

## Inputs

- Input video: `/workspace/input.mp4`

## Requirements

Return the transcription as a single string.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "transcript": "<Simplified Chinese text>"
}
```

## Scoring

Punctuation and whitespace are ignored during evaluation.
