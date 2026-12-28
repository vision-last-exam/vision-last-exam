# Orbital Satellite Airfield Micro-Metrology & Multi-Engine Airframe Inspection

You are given **15 real pan-sharpened WorldView-3 commercial satellite airfield tiles** (`512 × 512` pixels each, lossless PNG) in `/workspace/assets/tiles/tile_01.png` through `/workspace/assets/tiles/tile_15.png`. Each tile depicts a distinct airport apron/ramp with multiple complete, unclipped fixed-wing aircraft (every aircraft present in a tile lies completely inside the `512 × 512` frame).

Because the tiles are sampled on an equal-degree geographic grid (EPSG:4326), the horizontal (`x`) and vertical (`y`) ground sample distances in meters per pixel differ by latitude (up to `~2.35×` at high-latitude airfields). The exact calibrated per-axis scales for every tile are provided in `/workspace/assets/tile_scales.json` (`tiles.<tile_id>.m_per_px_x` and `tiles.<tile_id>.m_per_px_y`). For any aircraft whose two wingtips lie at pixel coordinates `(x1, y1)` and `(x2, y2)`, its physical wingspan in meters is:

$$\text{wingspan\_m} = \sqrt{\big((x_2 - x_1)\cdot \text{m\_per\_px\_x}\big)^2 + \big((y_2 - y_1)\cdot \text{m\_per\_px\_y}\big)^2}$$

For visual convention reference, `/workspace/assets/references/reference_overview.png` (and individual crops `ref_4eng_straight.png`, `ref_2eng_swept.png`, `ref_delta.png`, `ref_small_straight.png`) illustrates the four key visual morphologies: four-engine underwing nacelles, swept-wing twinjets, triangular delta-wing combat aircraft (distinct from swept wings), and small straight-wing propeller aircraft.

## Objective

Inspect every tile `tile_01` through `tile_15` at zoomed native pixel resolution and decode all five physical properties for each airfield tile:
1. `aircraft_count` (integer): exact total count of fixed-wing aircraft present on the tile.
2. `swept_wing_count` (integer): exact count of **swept-wing** aircraft on the tile (backward-swept airliner, business-jet, or transport wings with distinct separation between main wings and aft horizontal stabilizer; strictly **exclude** straight/unswept wings and triangular delta wings).
3. `has_four_engine` (boolean): `true` if at least one **4-engine** aircraft (four distinct wing-mounted engine nacelles/propellers, e.g., C-130, C-17, A340, B747, KC-135) is present on the tile; `false` otherwise. Note that several tiles contain large 2-engine aircraft without 4-engine aircraft, so size alone does not determine engine count. The exact number of `true` tiles is undisclosed.
4. `smallest_aircraft_point` (`[x, y]`): pixel coordinate (`0 <= x < 512` rightward, `0 <= y < 512` downward) on the aircraft with the **smallest physical wingspan in meters** (computed using `/workspace/assets/tile_scales.json`, not raw unscaled pixels). If multiple aircraft tie closely for smallest physical wingspan, clicking any aircraft within `max(1.5 m, 12%)` of the minimum physical wingspan is accepted.
5. `wingspan_ratio` (number `>= 1.0`): physical ratio `max_wingspan_m / min_wingspan_m` between the largest-wingspan aircraft and the smallest-wingspan aircraft in the tile, computed in physical meters using `m_per_px_x` and `m_per_px_y` from `/workspace/assets/tile_scales.json`.

## Output Format

Write your final answer to `/workspace/answer.json` using the exact JSON schema below (illustrative synthetic placeholder values only):

```json
{
  "tiles": {
    "tile_01": {
      "aircraft_count": 5,
      "swept_wing_count": 2,
      "has_four_engine": false,
      "smallest_aircraft_point": [120, 340],
      "wingspan_ratio": 2.1
    },
    "tile_02": {
      "aircraft_count": 8,
      "swept_wing_count": 1,
      "has_four_engine": false,
      "smallest_aircraft_point": [410, 95],
      "wingspan_ratio": 1.9
    }
  }
}
```

## Evaluation Criteria

Your submission receives `reward = 1` if and only if **all 15 tiles pass all 5 checks** (75 checks total, strict binary `{0, 1}`):
- `/workspace/answer.json` is valid UTF-8 JSON with no duplicate keys at any level.
- Top-level object has exact key `"tiles"` mapping exact keys `tile_01` .. `tile_15` (no missing, extra, or whitespace-colliding keys).
- Each tile entry has exact keys `aircraft_count`, `swept_wing_count`, `has_four_engine`, `smallest_aircraft_point`, `wingspan_ratio`.
- `aircraft_count` and `swept_wing_count` are strict JSON integers (not booleans or floats) matching ground truth exactly.
- `has_four_engine` is a strict JSON boolean matching ground truth.
- `smallest_aircraft_point` is `[x, y]` of finite numbers with `0 <= x < 512` and `0 <= y < 512`, landing inside or within `<= 15.0` pixels (inclusive, Euclidean distance to bounding box) of a ground-truth minimum-wingspan aircraft.
- `wingspan_ratio` is a finite number `>= 1.0` satisfying `|pred - gt| <= max(0.25, 0.15 * gt)` (inclusive).
