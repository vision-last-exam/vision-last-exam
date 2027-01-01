Each of the 6 synthetic mobile chat screenshots contains exactly one message bubble obscured by a block-average mosaic and then JPEG-compressed. Recover the exact hidden text in each pixelated bubble.

- Input images: `/workspace/chat_01.jpg` .. `/workspace/chat_06.jpg`
- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "answers": {
    "chat_01": "<hidden text>",
    "chat_02": "<hidden text>",
    "chat_03": "<hidden text>",
    "chat_04": "<hidden text>",
    "chat_05": "<hidden text>",
    "chat_06": "<hidden text>"
  }
}
```

Only leading and trailing whitespace is ignored. Every other character must match, including letter case, spaces and punctuation; Simplified and Traditional Chinese characters are not interchangeable. Only a complete match on all 6 screenshots scores 1.

The top-level object must contain only `answers`. Its mapping must contain exactly
one key for each screenshot; `chat_XX.jpg` is accepted instead of `chat_XX`, but
submitting both spellings for one screenshot is invalid. Extra keys, duplicate
JSON keys at any level, missing entries, non-string values, invalid UTF-8, and
non-standard JSON constants (`NaN`, `Infinity`, `-Infinity`) score 0. A UTF-8 BOM
is accepted. Do not insert invisible characters or normalize the visible text.
