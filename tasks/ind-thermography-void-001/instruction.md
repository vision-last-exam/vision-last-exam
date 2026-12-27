A synthetic silent pulsed flash thermography video of an opaque 140.0 mm × 100.0 mm steel plate is given.

- Input video: `/workspace/input.mp4` (`1100 × 760`, `15 fps`, `225` frames, frame `f = 0..224`, no audio).
- Output file: `/workspace/answer.json`

The plate is 8.00 mm thick, thermally insulated on its back face, and has thermal diffusivity α = 4.00 mm²/s. A uniform flash heats its front surface at t = 0. Frame `f` was recorded at time

\[
t_f = 0.50 + \frac{f}{15}\ \text{seconds}
\]

after the flash. Four circular adiabatic flat-bottom holes (air gaps) lie below the imaged front surface. Their lateral centres `(x, y)`, radii `r` (between 4 and 7 mm), and top depths `d` below the front surface (between 1 and 6 mm) are unknown. There are exactly four defects.

The data follow the flash-thermography diffusion model. For a uniformly flashed slab of thickness `L` with insulated faces, the surface temperature rise is proportional to `θ(L² / (α t))`, where

\[
\theta(u)=1+2\sum_{k=1}^{\infty}e^{-k^2u}.
\]

A buried adiabatic gap at depth `d` locally replaces `L` by `d`. Including lateral heat spreading, the surface temperature rise is

\[
T(x,y,t)=T_\infty(t)\left[\theta\!\left(\frac{L^2}{\alpha t}\right)
+\sum_{i=1}^{4}\left(\theta\!\left(\frac{d_i^2}{\alpha t}\right)-\theta\!\left(\frac{L^2}{\alpha t}\right)\right)
\left(G_{\sigma(t)} * \mathbf{1}_{\mathrm{disk}_i}\right)(x,y)\right],
\]

where `T∞(t) ∝ t^(−1/2)`, `σ(t) = sqrt(2 α t)`, `G_σ` is a 2-D Gaussian kernel of standard deviation `σ`, and `1_disk_i` is the indicator of defect `i`'s circular disk of radius `r_i` centred at `(x_i, y_i)` (distances in mm). Small sensor noise is present.

The video frames are false-colour thermal images. In every frame the vertical colour bar at the right occupies the pixel rectangle `x ∈ [1010, 1054)`, `y ∈ [110, 590)` and maps linearly from `0` to `10` K temperature rise (bottom `0`, top `10`; ticks every `2` K). The camera is fixed: the plate occupies the pixel rectangle `x ∈ [120, 960)`, `y ∈ [80, 680)` (0-based pixel coordinates), with

\[
x_{\mathrm{mm}} = \frac{p_x - 120}{6}, \qquad
y_{\mathrm{mm}} = \frac{p_y - 80}{6}
\]

(6 pixels per mm; `x` rightwards, `y` downwards from the top-left corner of the plate). Printed rulers around the plate show the same 0–140 mm and 0–100 mm axes.

Recover the four defects. Write a JSON object to `/workspace/answer.json` with the exact schema:

```json
{
  "defects": [
    {"x_mm": <number>, "y_mm": <number>, "depth_mm": <number>},
    {"x_mm": <number>, "y_mm": <number>, "depth_mm": <number>},
    {"x_mm": <number>, "y_mm": <number>, "depth_mm": <number>},
    {"x_mm": <number>, "y_mm": <number>, "depth_mm": <number>}
  ]
}
```

The four entries must be sorted by strictly increasing `depth_mm`. Scoring is binary (`1` if and only if all four entries match the hidden values under order-preserving matching). For each matched pair the predicted centre must lie within `3.0 mm` Euclidean distance and the predicted depth within `0.5 mm` absolute error; coordinates must be finite numbers within the plate bounds. Missing/extra fields, extra defects, unsorted entries, duplicate JSON keys, or non-finite values score `0`.