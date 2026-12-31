## Task

Recover the exact English words written during the video based on the visible motion of the pen barrel and hand.

## Inputs

- Input video: `/workspace/input.mp4`

## Requirements

Keep the words in their original order.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "text": "<English words>"
}
```

## Scoring

Case, punctuation, and extra whitespace are ignored during evaluation.
