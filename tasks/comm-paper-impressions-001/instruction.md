## Task

Using only the silent videos in `/workspace/`, recover what was written on the sheets that left the impressions. Read each page from top to bottom. Use the original handwritten line breaks and skip empty lines.

## Inputs

The input videos are in `/workspace/`.

## Requirements

| Key | Video | Required value |
| --- | --- | --- |
| `A` | `A.mp4` | An array of strings. For each line, take its first two characters after skipping punctuation and spaces. |
| `B` | `B1.mp4`, `B2.mp4` | One array for both views. For each line, return a pair of strings containing its first and last words, in that order. |
| `C` | `C.mp4` | An array of digit strings for the vertical calculation in the lower left. Copy every row containing digits, including intermediate rows. Omit operators and rules. Keep only the digits actually written. |
| `D` | `D.mp4` | A pair of strings for the leftmost fraction in the opening line of the first numbered entry. Copy the numerator first and the denominator second. Use plain text with `^` for powers. Preserve the expression as written. |

Use JSON arrays for all pairs. Transcribe in the original script.

## Output Format

Write one UTF-8 JSON object to `/workspace/answer.json` with exactly these four keys.

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "A": ["<string>", "..."],
  "B": [["<word1>", "<word2>"], "..."],
  "C": ["<string>", "..."],
  "D": ["<string>", "..."]
}
```

## Scoring

For A and B, punctuation, case and whitespace are ignored. For D, spacing and optional parentheses around a single function argument are ignored. Every entry and its position must match for a score of 1. Otherwise the score is 0.
