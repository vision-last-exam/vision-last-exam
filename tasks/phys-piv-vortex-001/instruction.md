# Dense Particle Image Velocimetry (PIV) Velocity, Vorticity, and Vortex-Core Inversion

## Objective

`/workspace` contains five consecutive tracer-particle image pairs (`flow_01` through `flow_05`) captured from distinct fluid flow regimes, together with `/workspace/queries.json`. Each pair consists of two lossless 256×256 grayscale PNG frames (`flow_XX_t0.png` and `flow_XX_t1.png`) recording dense suspended tracer particles across one frame interval.

Your task is to invert the dense 2D Eulerian velocity displacement field $(u(x, y), v(x, y))$ for each image pair and write the quantitative results to `/workspace/answer.json`.

## Coordinate and Physical Conventions

All measurements must strictly follow image coordinates:

1. **Axes**: $+x$ points right (column index $0 \dots 255$) and $+y$ points down (row index $0 \dots 255$).
2. **Displacement $(u, v)$**: Units are pixels per frame (`px/frame`). A tracer particle located at $(x, y)$ in `frame_t0` is advected to $(x + u(x, y), y + v(x, y))$ in `frame_t1`.
3. **Vorticity $\omega_z$**: Out-of-plane vorticity is defined in image coordinates as
   $$\omega_z(x, y) = \frac{\partial v}{\partial x} - \frac{\partial u}{\partial y}$$
   in units of $\text{frame}^{-1}$, computed from the recovered continuous velocity field at the resolved vortex scale.
4. **Circulation Sign**:
   - `"cw"` (visual clockwise rotation on the image) corresponds to $\omega_z > 0$.
   - `"ccw"` (visual counter-clockwise rotation on the image) corresponds to $\omega_z < 0$.
5. **ROI Mean Speed**: For a specified rectangular region of interest `vortex_roi = {x_min, x_max, y_min, y_max}` (inclusive pixel indices), `roi_mean_speed` is the spatial mean of local flow speed $\sqrt{u(x, y)^2 + v(x, y)^2}$ over all integer pixels $(x, y)$ with $x_{\min} \le x \le x_{\max}$ and $y_{\min} \le y \le y_{\max}$.

## Required Quantities

Read `/workspace/queries.json`, which lists the five flows (`flow_01` .. `flow_05`), their image filenames, nine interior velocity query coordinates (`p01` .. `p09`) per flow (45 velocity queries in total), and a `vortex_roi` per flow.

For each flow, compute:
- `vectors`: the sub-pixel velocity vector `(u, v)` at every listed query coordinate `(x, y)` (`p01` .. `p09`).
- `dominant_vortex`: inside `vortex_roi`, locate the pixel coordinates `(x_core, y_core)` maximizing $|\omega_z(x, y)|$ and report its `circulation_sign` (`"cw"` or `"ccw"`).
- `roi_mean_speed`: the mean flow speed $\langle \sqrt{u^2 + v^2} \rangle$ over all pixels in `vortex_roi`.

Across all five flows, report:
- `fastest_flow_id`: the `flow_id` with the largest `roi_mean_speed`.
- `cw_flow_ids`: the lexicographically sorted list of `flow_id` strings whose `dominant_vortex.circulation_sign` is `"cw"`.

## Output Format

Write a valid UTF-8 JSON file to `/workspace/answer.json` with no duplicate keys and no `NaN`/`Infinity` values, matching the exact schema below (numbers shown are illustrative placeholders only):

```json
{
  "flows": [
    {
      "flow_id": "flow_01",
      "vectors": [
        {"point_id": "p01", "x": 60, "y": 60, "u": 0.1234, "v": -0.5678}
      ],
      "dominant_vortex": {
        "x_core": 120.0,
        "y_core": 95.0,
        "circulation_sign": "cw"
      },
      "roi_mean_speed": 0.85
    }
  ],
  "fastest_flow_id": "flow_02",
  "cw_flow_ids": ["flow_01"]
}
```

Ensure all five flows (`flow_01` .. `flow_05`) and all nine query points per flow (`p01` .. `p09`) are present with exact matching `flow_id`, `point_id`, `x`, and `y` values from `/workspace/queries.json`.
