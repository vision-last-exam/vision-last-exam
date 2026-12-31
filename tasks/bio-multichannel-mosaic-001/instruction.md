You are given **three upright three-channel corner seed patches** (`/workspace/boards/B1_seed_r0c0.png`, `/workspace/boards/B2_seed_r0c0.png`, and `/workspace/boards/B3_seed_r0c0.png`, each `224x224` RGB PNG where `R = F-actin`, `G = beta-tubulin`, `B = DAPI nuclear DNA`) and **45 shuffled, single-channel, dihedrally transformed free tiles** (`/workspace/tiles/T01.png` through `/workspace/tiles/T45.png`, each `224x224` 8-bit grayscale PNG).

### Exact Borderless Grid & Dihedral Geometry
1. **Three `4x4` Grids & `(0, 0)` Corner Seeds (No Perimeter Frame):**
   Three independent `960x960` confluent MCF-7 fluorescence microscopy fields (`B1`, `B2`, and `B3`, drawn from three distinct compound-profiling plates) were each partitioned into a `4x4` grid (`rows 0..3` top-to-bottom, `cols 0..3` left-to-right) of `240x240` cells.
   From every `240x240` cell `(board_id, row, col)`, an `8`-pixel margin was trimmed off all four sides, leaving the central `224x224` patch spanning `y in [240*row + 8, 240*row + 232)` and `x in [240*col + 8, 240*col + 232)` — creating a **`16`-pixel blind kerf** between every pair of 4-adjacent patches across which multi-cellular epithelial sheets, cytoskeletal bundles, and severed nuclei continue.
   Only the top-left corner patch `(row = 0, col = 0)` of each board is provided in its true upright RGB orientation (`B1_seed_r0c0.png`, `B2_seed_r0c0.png`, `B3_seed_r0c0.png`) to anchor each board's coordinate origin and orientation.

2. **Orthogonal Single-Channel Stripping & Forward `D_4` Transform:**
   For each of the remaining `45` non-seed cells (`(row, col) != (0, 0)` across `B1`, `B2`, `B3`), **only one undisclosed fluorescence channel** (`R`, `G`, or `B`, independently percentile-normalized per patch) was retained as an 8-bit grayscale image `U` via an aperiodic proper graph 3-coloring (4-adjacent non-seed cells never share the same channel, with no fixed `(row + col) % 3` algebraic rule).
   Each observed tile `T` in `/workspace/tiles/T01.png`–`T45.png` was generated from `U` by:
   - Step 1: If `mirrored == true`, flip `U` horizontally left-to-right (`M = U[:, ::-1]`); if `mirrored == false`, keep `M = U`.
   - Step 2: Rotate `M` **clockwise** by `rot_cw_deg` in `{0, 90, 180, 270}` degrees to obtain `T`.

### Task & Bijective Scoring (`{0, 1}`)
Reconstruct the placement and `D_4` orientation of all `45` free tiles (`T01` through `T45`). A tile `T01`–`T45` is counted as matched if and only if its predicted `board_id`, `row`, `col`, `mirrored` (`true`/`false`), and `rot_cw_deg` (`0`, `90`, `180`, or `270`) all match ground truth.

A submission passes (**`reward = 1`**) if and only if:
- All `45` tile records are schema-valid and their `(board_id, row, col)` triples form a **strict 1-to-1 bijection** onto the `45` non-seed grid cells `({"B1", "B2", "B3"} x {0, 1, 2, 3} x {0, 1, 2, 3}) \ {("B1", 0, 0), ("B2", 0, 0), ("B3", 0, 0)}` (non-bijective slot assignments receive `reward = 0`), **and**
- **At least `36` of the `45` free tiles** (`>= 36 / 45`) are simultaneously matched in full `(board_id, row, col, mirrored, rot_cw_deg)` pose (`reward = 0` otherwise).

### Output Schema (`/workspace/answer.json`)
Write `/workspace/answer.json` as UTF-8 JSON containing only `"predictions"` mapping all `45` keys `"T01"` through `"T45"` (synthetic placeholder values shown below):

```json
{
  "predictions": {
    "T01": {
      "board_id": "B1",
      "row": 0,
      "col": 1,
      "mirrored": false,
      "rot_cw_deg": 0
    },
    "T02": {
      "board_id": "B3",
      "row": 2,
      "col": 3,
      "mirrored": true,
      "rot_cw_deg": 90
    }
  }
}
```
*(Include all 45 keys `"T01"` through `"T45"`; do not include duplicate keys, extra fields, `null`, `NaN`, or `Infinity`.)*
