## Task

Transcribe everything the writer wrote, in the original order and script.

## Inputs

Use only the video and its synchronized audio at /workspace/input.mp4.

## Requirements

Keep the original order and script.

## Output Format

Write one UTF-8 JSON object to /workspace/answer.json with exactly one key, "text". Its value must be a single string containing the transcription.

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "text": "<transcription>"
}
```

## Scoring

Punctuation and whitespace are ignored. Every other character must match in order, including letter case. Only a complete match scores 1.
