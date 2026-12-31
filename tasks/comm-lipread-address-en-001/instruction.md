## Task

Transcribe the English speech spoken in the silent video.

## Inputs

- Input video: `/workspace/input.mp4`

## Requirements

Return the transcription as a single string.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "transcript": "<English text>"
}
```

## Scoring

Case and extra whitespace are ignored. Hyphens and slashes separate words. Other punctuation is removed.
