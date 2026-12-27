A synthetic silent 800 × 600 video (500 fps, 0.50 s) simulates a high-speed camera recording a static vintage CRT title card being scanned line by line. A six-character archive code is printed on the title card, but every video frame captures only a thin horizontal band of the screen at a different moment of the CRT scan, warped by the CRT glass.

- Input video: `/workspace/crt_scan.mp4` (800 × 600, 500 fps, 0.50 s, 250 frames, no audio)
- Output file: `/workspace/answer.json`

## Display and scan model

The flat display canvas is 640 × 480 pixels. Canvas pixel `(u, v)` (`u = 0..639`, `v = 0..479`) has its centre at continuous coordinates `(u + 0.5, v + 0.5)`, and sits on the virtual flat screen plane at

\[
s_x = 80 + u,\qquad s_y = 60 + v.
\]

The CRT optical mapping introduces radial barrel distortion centred at `(400, 300)`. With

\[
dx = s_x - 400,\qquad dy = s_y - 300,\qquad r = \frac{\sqrt{dx^2+dy^2}}{400},
\]

a continuous flat-screen point `(s_x, s_y)` appears in the video image at continuous image coordinates

\[
x = 400 + dx\,(1 - 0.10\,r^2),\qquad y = 300 + dy\,(1 - 0.10\,r^2).
\]

Video image pixel `(ix, iy)` (`ix = 0..799`, `iy = 0..599`) has its centre at `(ix + 0.5, iy + 0.5)`.

The CRT scans the 640 × 480 flat screen linearly from top to bottom at a vertical scan frequency of 50 Hz. The camera runs at 500 fps with a global shutter and 1/500 s exposure. Consequently, in 0-indexed frame `f`, the illuminated region of the flat canvas is the 48-row horizontal band

\[
48\,(f \bmod 10) \le v < 48\,(f \bmod 10) + 48,
\]

and canvas rows outside that band emit no light (they are black). Frame `0` starts at the top of the screen. The title card is static across all 250 frames, so frames `0` through `9` together cover the entire canvas exactly once; later frames repeat the same ten scan phases with fresh sensor noise.

The title card contains geometric artwork and a six-character archive code made of uppercase letters `A–Z` and digits `0–9`, rendered as large bright block glyphs against the dark screen. The code is not fully contained in any single frame.

## Output and scoring

Write a JSON object to `/workspace/answer.json` with exactly one field:

```json
{
  "code": "<six-character code>"
}
```

Scoring is binary: `1` if and only if the submitted string equals the printed six-character code after removing whitespace and converting to uppercase; malformed JSON, extra keys, non-string values, or wrong codes score `0`.