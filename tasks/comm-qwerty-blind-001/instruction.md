## Task

Decode the exact sequence of English words typed on the keyboard in the silent video.

## Inputs

- Input video: `/workspace/input.mp4`

## Requirements

Return the decoded sequence in order.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "text": "<English words separated by single spaces>"
}
```

## Scoring

Case, punctuation, and extra whitespace are ignored during evaluation.
