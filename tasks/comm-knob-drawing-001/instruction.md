The silent, computer-rendered video `/workspace/input.mp4` shows two hands drawing on a mechanical drawing toy with two knobs. The screen is covered. Recover the five characters that were drawn, in drawing order.

- Input video: `/workspace/input.mp4`
- Output file: `/workspace/answer.json`

**How the toy works**

- The left knob moves the stylus horizontally. Turning it clockwise moves the stylus right.
- The right knob moves the stylus vertically. Turning it clockwise moves the stylus up.
- The stylus never lifts, so the whole drawing is one continuous line. It may retrace parts of a character.
- A horizontal joining line runs below the characters. Each character is reached from this line by a short vertical stroke, and left by another. Joining strokes are not part of any character.

**Characters**

The five characters are all different and come from this set: `C E F H J K L M N P T U W X Z 3 4 5 6 7 9`. They are drawn as block letters and digits, from left to right.

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "text": "<five characters>"
}
```

Case and whitespace are ignored. All five characters must be correct and in order.
