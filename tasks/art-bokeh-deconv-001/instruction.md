Two synthetic 1600 × 1200 RGB images simulate night-street photographs of the same scene from the same viewpoint, shot with two different polygonal camera apertures. A bright lightbox sign in the background carries a six-character code, but in both photographs the sign is far out of focus and its characters are smeared into overlapping bokeh blobs. A dark metal railing in the foreground is in focus.

- Input images: `/workspace/bokeh_1.png` and `/workspace/bokeh_2.png`
- Output file: `/workspace/answer.json`

## Imaging model

For each photograph the defocused background scene `S` is linearly convolved with that photograph's normalized aperture point-spread function (PSF) `K`:

\[
I(x,y)=\sum_{(\Delta x,\Delta y)} K(\Delta x,\Delta y)\,S(x-\Delta x,\,y-\Delta y)+\text{noise},
\]

while the dark foreground railing is sharp and was composited after defocus. Mild sensor noise is present.

Each PSF is a regular `N`-gon aperture whose vertices, in image pixel coordinates (`x` rightward, `y` downward, origin at the top-left pixel), are

\[
v_k = R\left(\cos(\phi + 2\pi k/N),\ \sin(\phi + 2\pi k/N)\right),\qquad k=0,\ldots,N-1.
\]

For integer pixel offsets `(\Delta x, \Delta y)`, `K(\Delta x, \Delta y)` is the fraction of the unit pixel square centred at `(\Delta x, \Delta y)` lying inside that convex polygon (antialiased polygon mask), normalized so that `K` sums to `1`.

The two photographs use:

| Image | Blades `N` | Circumradius `R` (pixels) | Rotation `φ` |
| :--- | :-: | :-: | :-: |
| `/workspace/bokeh_1.png` | `7` | `42` | `10°` |
| `/workspace/bokeh_2.png` | `5` | `32` | `36°` |

## Scene

The lightbox sign occupies the rectangle `x ∈ [400, 1200)`, `y ∈ [470, 730)` in both images. Its panel is bright and carries six dark, large, blocky characters (uppercase letters `A–Z` and digits `0–9`) on a single horizontal line, drawn in a 3 × 5 cell display style. The background is heavily defocused with polygonal bokeh; the sign's characters are not legible without inverting the known PSF.

## Output and scoring

Write a JSON object to `/workspace/answer.json` with exactly one field:

```json
{
  "code": "<six-character code>"
}
```

Scoring is binary: `1` if and only if the submitted string equals the lightbox's six-character code after removing whitespace and converting to uppercase; malformed JSON, extra keys, non-string values, or wrong codes score `0`.