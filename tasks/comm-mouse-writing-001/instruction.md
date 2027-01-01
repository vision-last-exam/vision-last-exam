What did the person write with the mouse in each round of `/workspace/input.mp4`?

The black title cards `round1`, `round2` and `round3` introduce three independent samples of English handwriting. The laptop screen is pixelated. The mouse draws a stroke while the left button is held down. Motion with the button released repositions the pointer. Use the mouse's movement on the red pad and the sounds of button presses and releases to reconstruct the writing.

Read each line from left to right and the lines from top to bottom. Give the words in order, using a space between words and in place of a line break. Use English letters only, with no punctuation.

Write one UTF-8 JSON object to `/workspace/answer.json` as a regular file of at most 4,096 bytes. Use each of the following keys exactly once, with a string value. Replace the placeholders with your transcriptions.

```json
{
  "round1": "<text>",
  "round2": "<text>",
  "round3": "<text>"
}
```

You earn **1** only if all three transcriptions match exactly in spelling, word boundaries and order. Grading ignores ASCII letter case, trims leading and trailing whitespace and treats each run of whitespace as a single space. A missing or invalid file, duplicate or extra keys, or any incorrect transcription earns **0**.
