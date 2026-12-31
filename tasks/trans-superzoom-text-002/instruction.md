## Task

Watch the silent, uniformly downsampled continuous zoom in `/workspace/input.mp4`. Recover the full aircraft registration printed on the side of the fuselage, behind the cabin and ahead of the tail. Use only the visual evidence in the clip. Include the hyphen as printed. Do not give the aircraft model, a flight number or a list of alternatives.

## Inputs

Video: `/workspace/input.mp4`

## Requirements

Include the hyphen as printed.

## Output Format

Write a JSON object to `/workspace/answer.json` with exactly one field:

```json
{"text": "<FULL_REGISTRATION>"}
```

## Scoring

The score is 1 for an exact match after converting to uppercase and removing whitespace, and 0 otherwise. Punctuation counts.
