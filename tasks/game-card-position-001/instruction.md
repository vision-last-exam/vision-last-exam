## Task

The jack of spades is shown near the start of /workspace/input.mp4. Where is that card in the 55-card deck after the last shuffle and all subsequent cuts in this silent video? The deck includes one advertising card. Count it like any other card.

## Inputs

Video: `/workspace/input.mp4`

## Requirements

Use the final stack with all printed pink backs facing up. Count the first card at your chosen end as 1.

- "front" starts at the top card, whose pink back is exposed, and counts down.
- "back" starts at the bottom card, whose face points out of the bottom of the stack, and counts up.

## Output Format

Write a single UTF-8 JSON object to /workspace/answer.json with exactly two keys. Set "from" to "front" or "back" and "position" to a JSON integer from 1 to 55. Choose either end.

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "from": "<front|back>",
  "position": <int>
}
```

## Scoring

An exact position from the chosen end scores 1.
