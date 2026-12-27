A 3200 × 1000 RGB PNG is a synthetic scan of a 35 mm motion-picture film strip carrying a unilateral variable-area optical soundtrack. The film has sprocket holes, frame lines, grain and minor scratches; the soundtrack area itself encodes six digits as six isolated pure-tone bursts.

- Input image: `/workspace/soundtrack_scan.png`
- Output file: `/workspace/answer.json`

## Soundtrack geometry and signal model

Use pixel coordinates with `x` increasing left-to-right and `y` increasing downward; pixel centres are at `(x + 0.5, y + 0.5)`. The soundtrack region occupies the columns `x ∈ [260, 2852)` and rows `y ∈ [240, 760)`.

Inside the soundtrack region, pixels above the boundary are clear (near-white) and pixels below it are opaque (near-black). The boundary is

\[
y_b(t)=500+95\,s(t)\quad\text{(pixels from the top of the image),}
\]

where the audio signal `s(t)` is a dimensionless waveform in `[-1, 1]` and `s(t) = 0` outside the tone bursts. Thus the height of the clear area above the boundary varies with the signal; the opaque region below is solid black.

The film moves from left to right at a scan scale of `3600` pixels per second, with `t = 0` at the left edge of the soundtrack region (`x = 260`):

\[
t=\frac{x+0.5-260}{3600}\ \text{seconds}.
\]

The signal contains six non-overlapping tone bursts of duration `0.10 s`, beginning at

\[
t_i = 0.02 + 0.12\,i\ \text{seconds},\qquad i=0,1,\ldots,5.
\]

Elsewhere `s(t)=0`. Inside burst `i`, the signal is a pure sine tone,

\[
s(t)=\sin\!\left(2\pi f_i\,(t-t_i)\right),\qquad t_i\le t<t_i+0.10,
\]

where the burst frequency `f_i` is one of ten calibration tones. Each tone maps to one digit:

| Frequency (Hz) | 70 | 95 | 125 | 160 | 200 | 245 | 295 | 350 | 410 | 475 |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| Digit | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |

Reading the six bursts in temporal order gives the six-digit code. The scan includes film grain and mild scratches, so measure the boundary rather than relying on single-pixel values.

## Output and scoring

Write a JSON object to `/workspace/answer.json` with exactly one field:

```json
{
  "code": "<six-digit code>"
}
```

Scoring is binary: `1` if and only if the submitted string, after removing whitespace, consists of exactly six digits and equals the encoded six-digit code; malformed JSON, extra keys, non-string values, or incorrect codes score `0`.