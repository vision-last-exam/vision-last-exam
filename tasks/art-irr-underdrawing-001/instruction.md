# Cross-Spectral Painting Underdrawing Registration (`art-irr-underdrawing-001`)

## Overview
You are given four visible-light RGB conservation photographs of historical paintings in `/workspace/panels/` (`panel_01.png` through `panel_04.png`) and 20 anonymized circular near-infrared reflectography (IRR, 900–1700 nm) detail captures in `/workspace/queries/` (`query_01.png` through `query_20.png`, each `192 × 192` pixels, with pixels outside the circular aperture of radius `90.0` pixels around `(95.5, 95.5)` masked to `0`).

Because near-infrared radiation penetrates surface varnish and many mineral pigments while being strongly absorbed by carbon-based underdrawings and subsurface layers, local intensity contrast can invert or reveal structural strokes that differ substantially in brightness from the visible RGB surface. Each IRR detail capture was acquired from one of the four panels at an unknown location, magnification (`scale`), in-plane rotation (`rotation_deg`), and possible optical lateral inversion (`mirrored`).

## Coordinate Convention
For a given panel image `panel` (`0`-indexed pixel coordinates `(px, py)`, with `x` rightward and `y` downward), a point `(px, py)` on the panel maps to a `192 × 192` query pixel `(qx, qy)` centered at `(95.5, 95.5)` via:

```
theta = radians(rotation_deg)
u = scale * ( cos(theta) * (px - center_x) + sin(theta) * (py - center_y))
v = scale * (-sin(theta) * (px - center_x) + cos(theta) * (py - center_y))
if mirrored:
    u = -u
qx = 95.5 + u
qy = 95.5 + v
```

Two labeled reference examples (`ref_01.png` with `mirrored: false` and `ref_02.png` with `mirrored: true`) and their exact parameters are provided in `/workspace/reference/ref_01.png`, `/workspace/reference/ref_02.png`, and `/workspace/reference/ref_annotation.json` so you can verify your geometric convention.

## Task
For each of the 20 query images `query_01.png` through `query_20.png`, determine:
- `panel`: source panel filename (`"panel_01.png"`, `"panel_02.png"`, `"panel_03.png"`, or `"panel_04.png"`),
- `center_x`, `center_y`: query aperture center in the source panel's pixel coordinates,
- `rotation_deg`: in-plane rotation angle in `[0, 360)` degrees,
- `scale`: query-pixels-per-panel-pixel magnification factor,
- `mirrored`: boolean (`true` or `false`) indicating whether the query is laterally inverted (`u -> -u`).

## Output Format
Write a single JSON file to `/workspace/answer.json` using the exact schema below (synthetic placeholder values shown):

```json
{
  "queries": {
    "query_01.png": {
      "panel": "panel_01.png",
      "center_x": 0.0,
      "center_y": 0.0,
      "rotation_deg": 0.0,
      "scale": 1.0,
      "mirrored": false
    }
  }
}
```

Include all 20 keys `"query_01.png"` through `"query_20.png"`. A submission passes (`reward = 1`) if and only if all 20 queries match exact `panel` and `mirrored`, Euclidean center error `<= 10.0` px, circular rotation error `<= 4.0` degrees, and absolute `scale` error `<= 0.08`.
