## Task

The silent video contains a hidden 6-character uppercase alphanumeric string moving within dynamic background noise. Read the string from left to right.

## Inputs

- Input video: `/workspace/input.mp4`

## Requirements

Read the six characters from left to right.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "code": "<6-character uppercase alphanumeric string>"
}
```

Example format:

```json
{
  "code": "A3B8C2"
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
