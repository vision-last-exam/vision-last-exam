A 1800 × 1200 RGB PNG is a synthetic scan of an offset-printed geometric poster. The poster is built from four amplitude-modulated (AM) round-dot halftone separations: cyan, magenta, yellow and black. A six-digit code is embedded in the yellow separation with no change in local average ink coverage — only the yellow screen angle differs between `0` and `1` cells of a dot-matrix glyph block.

- Input image: `/workspace/poster.png`
- Output file: `/workspace/answer.json`

## Halftone model

Pixel coordinates are `(x + 0.5, y + 0.5)` for pixel indices `(x, y)`; `x` increases rightward and `y` downward.

Each separation is an ideal round-dot AM halftone with screen pitch `P = 8` pixels, screen angle `θ`, and local ink coverage `c ∈ [0, 1]`. In rotated screen coordinates

\[
u=\frac{(x+0.5)\cos\theta+(y+0.5)\sin\theta}{P},\qquad
v=\frac{-(x+0.5)\sin\theta+(y+0.5)\cos\theta}{P},
\]

a round dot of area fraction `c` is centred at every integer lattice point `(u, v) ∈ Z²`; its radius in pixels is

\[
r = P\sqrt{c/\pi},
\]

and the dot is present where the distance (in pixels) to the nearest integer lattice point is at most `r` (with a slight antialiased edge). The dot pattern is periodic with the same coverage in every cell of a separation, so changing the screen angle changes the high-frequency dot arrangement but not the local mean colour.

The separations use fixed screen angles except for the yellow code block:

- cyan: `θ_C = 15°` everywhere;
- magenta: `θ_M = 75°` everywhere;
- black: `θ_K = 45°` everywhere;
- yellow: `θ_Y = 0°` by default, switching to `30°` only in the `1` cells of the code block described below.

The print uses idealized subtractive process inks over a lightly textured paper with grain: for local coverage maps `C, M, Y, K ∈ [0, 1]`,

\[
R = R_{\text{paper}}(1-0.88C)(1-0.85K),
\]
\[
G = G_{\text{paper}}(1-0.85M)(1-0.85K),
\]
\[
B = B_{\text{paper}}(1-0.88Y)(1-0.85K).
\]

## Hidden code block

The yellow-angle code block is a regular grid of `23` columns × `5` rows of `32 × 32`-pixel cells. Its top-left cell starts at pixel `(x = 532, y = 520)` and the block extends to `(x = 1268, y = 680)` (columns `0..22`, rows `0..4`, with `x` increasing rightward and row `0` at the top).

The six digits are written left to right. Digit `k` (`k = 0..5`) occupies columns `4k, 4k+1, 4k+2`; column `4k+3` (between adjacent digits) is a blank separator made entirely of `0` cells. Inside the glyph columns, each `32 × 32` cell is a binary cell:

- bit `0`: yellow separation uses screen angle `0°`;
- bit `1`: yellow separation uses screen angle `30°`.

Both bit values use the same yellow coverage `c = 0.28` (and the panel's cyan, magenta and black coverages are constant across the whole block and panel), so the code is invisible in local averages and only appears in the yellow dot orientation.

The digits use the following `3 × 5` bitmap font (`1` = bit `1` / `30°`, `0` = bit `0` / `0°`; each row printed left to right, row 0 at the top):

```text
0: 111 101 101 101 111
1: 010 110 010 010 111
2: 111 001 111 100 111
3: 111 001 111 001 111
4: 101 101 111 001 001
5: 111 100 111 001 111
6: 111 100 111 101 111
7: 111 001 010 010 010
8: 111 101 111 101 111
9: 111 101 111 001 111
```

Each row above lists the 5 bitmap rows of that digit in order from top to bottom, and each bitmap row lists its 3 left-to-right bits.

Reading the six decoded digits in order gives the code.

## Output and scoring

Write a JSON object to `/workspace/answer.json` with exactly one field:

```json
{
  "code": "<six-digit code>"
}
```

Scoring is binary: `1` if and only if the submitted string, after removing whitespace, consists of exactly six digits and equals the embedded six-digit code; malformed JSON, extra keys, non-string values, or incorrect codes score `0`.