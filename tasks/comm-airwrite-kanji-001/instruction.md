## Task

Recover all five characters in presentation order. The footage has already been horizontally flipped so that left and right correspond to the writer's directions. Follow the fingertip over time and distinguish strokes from the motion between strokes. Use only the supplied video.

## Inputs

Watch the silent video at /workspace/input.mp4. It contains five independent clips separated by brief dark screens. In each clip the performer writes one Han character (kanji) in the air with an index finger. The characters do not form a phrase.

## Requirements

Keep the five characters in presentation order.

## Output Format

Write a single UTF-8 JSON object to /workspace/answer.json with exactly one key, "text". Its value must be one string containing the five characters in order. Do not include numbers, punctuation, readings or explanations.

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "text": "<five-character string>"
}
```

## Scoring

Japanese character forms and their corresponding standard simplified or traditional Chinese forms are accepted. Whitespace is ignored. All five must match in order for a score of 1. Any other answer scores 0.
