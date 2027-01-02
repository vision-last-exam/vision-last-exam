# Eroded-Gap Landsat Glacier Moraine Mosaic Reassembly

## Overview

A `1800 x 1800` pixel false-color satellite scene of a piedmont glacier lobe was partitioned into a regular `5 x 5` grid of `360 x 360` cells (`row` in `0..4` top-to-bottom, `col` in `0..4` left-to-right). Before partitioning, the original satellite scene was resampled with non-integer Lanczos interpolation so no compression block grid persists across tiles.

To simulate missing inter-swath scan strips, a uniform **`14`-pixel border was eroded from all four sides of every cell**, leaving `25` tiles of size **`332 x 332` pixels** separated by **`28`-pixel missing gaps** between every horizontally or vertically adjacent pair of cells. Each non-anchor tile (`tile_02.png` through `tile_25.png`) was then randomly rotated by a multiple of `90` degrees and shuffled.

To remove global 4-fold rotational ambiguity, **`tile_01.png` is fixed as the upright top-left anchor** at `row = 0`, `col = 0`, `rotate_ccw_deg = 0`.

## Workspace Files

- `/workspace/tiles/tile_01.png` through `/workspace/tiles/tile_25.png` — `25` lossless RGB PNG tiles, each `332 x 332` pixels (`tile_01.png` is the upright `(0, 0)` anchor).

## Task

Recover the exact grid position `(row, col)` and counter-clockwise restoration rotation `rotate_ccw_deg` for all `25` tiles so that the full `5 x 5` glacier mosaic is reconstructed in its original orientation relative to anchor `tile_01.png`.

### Exact Conventions

- **Grid coordinates:** `row` is an integer in `{0, 1, 2, 3, 4}` (top-to-bottom) and `col` is an integer in `{0, 1, 2, 3, 4}` (left-to-right). All `25` `(row, col)` pairs must be unique (a bijection onto `{0..4} x {0..4}`).
- **Restoration rotation:** `rotate_ccw_deg` is an integer in `{0, 90, 180, 270}` specifying the counter-clockwise rotation needed to restore the tile to upright mosaic orientation, matching `numpy.rot90(img, rotate_ccw_deg // 90)` (i.e., `90` rotates the tile `90` degrees counter-clockwise, `180` rotates `180` degrees, and `270` rotates `90` degrees clockwise).
- **Anchor:** `tile_01.png` must be placed at `row = 0`, `col = 0`, `rotate_ccw_deg = 0`.

## Output Format

Write your final answer to `/workspace/answer.json` as a UTF-8 JSON object with a single top-level key `"placements"` mapping every filename `tile_01.png` through `tile_25.png` to an object with exact keys `"row"`, `"col"`, and `"rotate_ccw_deg"` (all JSON integers, not floats, strings, or booleans):

```json
{
  "placements": {
    "tile_01.png": {"row": 0, "col": 0, "rotate_ccw_deg": 0},
    "tile_02.png": {"row": <int>, "col": <int>, "rotate_ccw_deg": <int>}
  }
}
```

Include all `25` keys (`tile_01.png` .. `tile_25.png`) with no missing, extra, duplicate, or whitespace-colliding keys.

## Pass Rule

Binary pass/fail `{0, 1}`:
- `reward = 1` if and only if `/workspace/answer.json` is valid JSON matching the exact schema above and **all `25` of `25` tiles** match the ground-truth `(row, col, rotate_ccw_deg)` exactly.
- `reward = 0` otherwise.
