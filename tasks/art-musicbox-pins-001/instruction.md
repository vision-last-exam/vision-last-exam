Two synthetic 1600 × 1200 RGB images simulate photographs of a polished brass music-box pin cylinder against a dark background, captured from two opposite camera positions. Tiny bright cream-white pins stud the cylinder surface. Each pin specifies one comb tooth and one angular time slot; recovering the earliest six pins in time order yields a six-character hexadecimal code.

- Input images: `/workspace/musicbox_1.png` and `/workspace/musicbox_2.png`
- Output file: `/workspace/answer.json`

## Cylinder and pin geometry

World coordinates are in metres, with the cylinder axis along the `+x` axis through the origin. The cylinder has radius `R = 0.0450 m`, half-length `L = 0.0720 m` (so `-0.0720 <= x <= 0.0720`), and surface `y² + z² = R²`.

- The music-box comb has `16` teeth numbered `t = 1..16`, at axial positions
  \[
  x_t = (t - 8.5)\times 0.0080\ \text{m}.
  \]
- The angular time axis is divided into `48` slots `k = 0..47`, at angles
  \[
  \alpha_k = \frac{2\pi k}{48},
  \]
  measured around the `+x` axis from the `+y` direction toward `+z`.
- A pin at `(tooth t, time slot k)` is a bright circular stud of radius `1.2 mm` painted on the cylinder surface at
  \[
  P_{t,k} = \left(x_t,\ R\cos\alpha_k,\ R\sin\alpha_k\right).
  \]
  Each time slot contains at most one pin. Every pin lies in the interior of one of the two camera-facing halves (not on the silhouette), so it is visible in one of the two images. The brass surface has directional sheen streaks, slight shading variation and sensor noise; the pins are much brighter than the brass and background.

## Camera model

Both cameras are ideal pinholes with focal length `f = 1800` pixels, principal point `(800, 600)`, and image size `1600 × 1200`; pixel `(ix, iy)` has its centre at continuous image coordinates `(ix + 0.5, iy + 0.5)`.

Camera 1 (`musicbox_1.png`):

- centre `C1 = (0, 0, 0.300)`
- right `r1 = (1, 0, 0)`, down `d1 = (0, -1, 0)`, forward `f1 = (0, 0, -1)`

Camera 2 (`musicbox_2.png`):

- centre `C2 = (0, 0, -0.300)`
- right `r2 = (-1, 0, 0)`, down `d2 = (0, -1, 0)`, forward `f2 = (0, 0, 1)`

A visible world point `P` projects to

\[
u = 800 + f\,\frac{(P-C)\cdot r}{(P-C)\cdot f_w},\qquad
v = 600 + f\,\frac{(P-C)\cdot d}{(P-C)\cdot f_w}.
\]

Equivalently, the viewing ray for pixel centre `(u, v)` has direction

\[
D = f\,f_w + (u-800)\,r + (v-600)\,d,
\]

and the visible cylinder surface is the nearest positive ray intersection with `y² + z² = R²` satisfying `|x| <= L`. A pin is visible when its surface position is on that camera-facing surface (the other camera sees the opposite half of the cylinder).

## Code definition

For every visible pin, back-project its image centre to the cylinder surface to obtain its axial coordinate `x` and angle `alpha`:

- quantize `x` to the nearest comb tooth position `x_t` (`t = 1..16`);
- quantize `alpha` modulo `2π` to the nearest time slot `k = 0..47`.

Collect all pins from both images (merging duplicates), sort them by increasing time slot `k`, and take the earliest six pins. Each tooth number `t` maps to the hexadecimal character at one-based index `t` in `0123456789ABCDEF` (i.e. tooth `1 -> 0`, tooth `2 -> 1`, ..., tooth `10 -> 9`, tooth `11 -> A`, ..., tooth `16 -> F`). The six characters in time order form the code.

## Output and scoring

Write a JSON object to `/workspace/answer.json` with exactly one field:

```json
{
  "code": "<six hexadecimal characters>"
}
```

Scoring is binary: `1` if and only if the submitted string equals the six-character code after removing whitespace and converting to uppercase; malformed JSON, extra keys, non-string values, or wrong codes score `0`.