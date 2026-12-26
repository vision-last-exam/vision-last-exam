You are given fourteen `184x184` RGB circularly masked close-up photographs (aperture radius `86 px`, centered at `(92, 92)`, zero-padded outside the circle) of seven distinct physical interior `2x2` walnut-and-maple square intersections (`X`-junctions) on a real wooden chessboard:

- Seven labeled reference specimens: `/workspace/specimens/specimen_A.png` through `/workspace/specimens/specimen_G.png`
- Seven shuffled blind query views captured from different camera viewpoints/episodes and rotated by arbitrary continuous in-plane angles: `/workspace/queries/query_01.png` through `/workspace/queries/query_07.png`
- Asset manifest: `/workspace/manifest.json`
- Required output file: `/workspace/answer.json`

### Geometric & Visual Definitions

1. **Bijective Physical Junction Attribution (`matched_specimen`):**
   - Every image depicts only a pure interior `2x2` alternating dark-walnut / light-maple intersection (zero board borders, zero coordinate letters/numbers, zero chess pieces). Because all seven interior `X`-junctions share identical macroscopic seam geometry and exact `180°` macroscopic rotational symmetry, matching relies on microscopic walnut/maple woodgrain pores, fiber striations, and veneer micro-defects.
   - Each query view `query_01`..`query_07` corresponds bijectively (1-to-1) to exactly one physical junction specimen in `{"specimen_A", "specimen_B", "specimen_C", "specimen_D", "specimen_E", "specimen_F", "specimen_G"}`. Across all seven queries, `matched_specimen` must form a duplicate-free permutation of `specimen_A`..`specimen_G`.

2. **Continuous 360-Degree Clockwise Rotation Convention (`rotation_cw_deg`):**
   - Use standard image pixel coordinates with origin `(0, 0)` at the top-left corner, `+x` increasing rightwards, and `+y` increasing downwards.
   - For each query `query_0i` and its matched specimen `specimen_X`, `rotation_cw_deg` is the continuous **clockwise** in-plane rotation angle `theta` in `[0, 360)` degrees required to rotate `specimen_X` clockwise so that its woodgrain micro-texture and square seams align with `query_0i`.
   - Equivalently, if the 2D similarity transform mapping pixel coordinates `p_spec = [x_s, y_s]^T` in `specimen_X` onto corresponding coordinates `p_query = [x_q, y_q]^T` in `query_0i` is:
     `p_query = s * [[cos(theta), -sin(theta)], [sin(theta), cos(theta)]] * p_spec + t` (`s > 0`),
     then `rotation_cw_deg = atan2(sin(theta), cos(theta)) * (180 / pi) mod 360`.
   - Note that a `180°` rotation produces an identical dark/light macro-quadrant layout; you must break the `180°` symmetry using woodgrain micro-features to recover the true `[0, 360)` angle (an angle off by `180°` fails).
   - Circular angular error is evaluated modulo `360°` as:
     `err_deg = abs(((pred_deg - gt_deg + 180) mod 360) - 180)`.

### Output Schema & Binary Pass Criteria

Write UTF-8 JSON (without duplicate or whitespace-colliding keys, `<= 256 KiB`) to `/workspace/answer.json` matching this exact schema:

```json
{
  "queries": {
    "query_01": {
      "matched_specimen": "<specimen_A|specimen_B|specimen_C|specimen_D|specimen_E|specimen_F|specimen_G>",
      "rotation_cw_deg": <number>
    },
    "query_02": {
      "matched_specimen": "<specimen_A|specimen_B|specimen_C|specimen_D|specimen_E|specimen_F|specimen_G>",
      "rotation_cw_deg": <number>
    },
    "query_03": {
      "matched_specimen": "<specimen_A|specimen_B|specimen_C|specimen_D|specimen_E|specimen_F|specimen_G>",
      "rotation_cw_deg": <number>
    },
    "query_04": {
      "matched_specimen": "<specimen_A|specimen_B|specimen_C|specimen_D|specimen_E|specimen_F|specimen_G>",
      "rotation_cw_deg": <number>
    },
    "query_05": {
      "matched_specimen": "<specimen_A|specimen_B|specimen_C|specimen_D|specimen_E|specimen_F|specimen_G>",
      "rotation_cw_deg": <number>
    },
    "query_06": {
      "matched_specimen": "<specimen_A|specimen_B|specimen_C|specimen_D|specimen_E|specimen_F|specimen_G>",
      "rotation_cw_deg": <number>
    },
    "query_07": {
      "matched_specimen": "<specimen_A|specimen_B|specimen_C|specimen_D|specimen_E|specimen_F|specimen_G>",
      "rotation_cw_deg": <number>
    }
  }
}
```

Scoring is strictly binary (`{0, 1}`). Your submission scores `1` if and only if **all** of the following hold simultaneously (evaluated on unrounded floating-point comparisons with inclusive boundaries):
- All `7 / 7` queries `query_01`..`query_07` are present with exact `matched_specimen` (forming a valid 1-to-1 bijection over `specimen_A`..`specimen_G`);
- For every query `query_01`..`query_07`, the modulo-`360°` circular angular error satisfies `err_deg <= 6.0` degrees.
