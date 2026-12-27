A 1800 × 1200 RGB macro photograph shows a synthetic silk jacquard fabric woven from identical-colour warp and weft yarns. A local change of weave structure inside a small central block records a six-digit registry code in binary-coded decimal (BCD); the pattern is invisible in average colour and can only be recovered from the local float direction (warp-faced versus weft-faced).

- Input image: `/workspace/jacquard.png`
- Output file: `/workspace/answer.json`

## Fabric and weave model

The fabric is a square grid of threads with pitch `12` pixels in both directions: warp threads run vertically and weft threads run horizontally. Using zero-based pixel indices `(x, y)` (`x` rightward, `y` downward), pixel `(x, y)` belongs to warp thread

\[
i=\left\lfloor x/12\right\rfloor
\]

and weft thread

\[
j=\left\lfloor y/12\right\rfloor.
\]

At every warp–weft crossing, one yarn passes over the other:

- **warp-faced** crossing: the warp yarn is on top, producing a local vertical ridge/highlight running along `y`;
- **weft-faced** crossing: the weft yarn is on top, producing a local horizontal ridge/highlight running along `x`.

Warp and weft yarns have the same teal colour and similar brightness; only the directional shading of the floats differs. Outside the data block, the fabric uses a plain-weave base in which crossings alternate: warp-faced when `i + j` is even, weft-faced when `i + j` is odd. Mild silk sheen variation, yarn-tint variation and fibre noise are present across the image.

## BCD data block

The registry data block is a grid of `6` columns × `4` rows of `36 × 36`-pixel cells. Its top-left corner is at pixel `(x = 792, y = 528)` and it extends to `(x = 1008, y = 672)`. Each cell covers exactly `3` warps × `3` wefts (three consecutive thread columns `i` and three consecutive thread rows `j`).

- Columns `c = 0..5`, from left to right, correspond to the six code digits from left to right.
- Rows `r = 0..3`, from top to bottom, correspond to the four BCD bits of a digit in most-significant-bit-first order: row `0` is the `8` bit, row `1` the `4` bit, row `2` the `2` bit, row `3` the `1` bit.
- If a cell's bit is `1`, all `3 × 3` crossings in that cell are warp-faced (warp floats over).
- If a cell's bit is `0`, all `3 × 3` crossings in that cell are weft-faced (weft floats over).
- The cell structure overrides the plain-weave base locally; each of the four bits in a column forms one decimal digit `0–9`.

Reading the six columns from left to right gives the six-digit code.

## Output and scoring

Write a JSON object to `/workspace/answer.json` with exactly one field:

```json
{
  "code": "<six-digit code>"
}
```

Scoring is binary: `1` if and only if the submitted string, after removing whitespace, consists of exactly six digits and equals the encoded six-digit code; malformed JSON, extra keys, non-string values, or incorrect codes score `0`.