# Measure the horizontal repeat period of a real jacquard textile

`/workspace/textile.png` is a real 3400×2341 lossless scan of a historical jacquard-loom woven textile (Violet and Columbine, 1883). The floral pattern repeats across the width. Identify two horizontally adjacent copies of the same repeating motif in the same pattern row and measure the horizontal translation (in pixels) from one copy to the next identical copy.

Write `/workspace/answer.json`:

```json
{"repeat_dx": <number>}
```

Rules:

- `repeat_dx` is the positive horizontal pixel period (x-coordinate difference) between adjacent identical pattern repeats across the textile width, measured in the image's pixel coordinate system.
- Use a finite number (integer or float); no extra top-level keys.
- Matching uses a ±25 pixel tolerance.
