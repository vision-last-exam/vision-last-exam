## Task

Watch the entire silent video at /workspace/input.mp4. The performer presses the button of a retractable pen with their thumb to imitate a tune. What tune are they playing?

## Inputs

Video: `/workspace/input.mp4`

## Requirements

Use the timing of the presses, gaps and repeated phrases in the video alone. Some presses are briefly out of frame. Give your single best identification. You do not need to count the clicks or transcribe the rhythm.

## Output Format

Write a UTF-8 JSON object to /workspace/answer.json with exactly one key, "title". Replace the placeholder in the following example with one song title in English or Chinese.

```json
{
  "title": "<one song title>"
}
```

## Scoring

The score is 1 if the full title matches the performer's intended tune or an accepted alternative title, and 0 otherwise. Capitalization, spacing, full-width variants and common title punctuation are ignored. A character, game or franchise name alone, a list of guesses, explanations and extra fields do not qualify. Use only the supplied video.
