A historical embroidered silk tapestry panel has been divided into a 5×5 grid of 25 square fragments (`frag_01.jpg` through `frag_25.jpg`), each mounted individually on an opaque neutral linen conservation backing. Every fragment has suffered irregular edge erosion along all four sides, leaving a missing gap between adjacent pieces so that fragment silhouettes do not interlock by contour shape. Each loose fragment (except the single fixed anchor) has been independently rotated by a multiple of 90 degrees (`0`, `90`, `180`, or `270`).

### Workspace Files

- `/workspace/fragments/frag_01.jpg` … `/workspace/fragments/frag_25.jpg`: Native-resolution (`352×352`) images of all 25 loose fragments.
- `/workspace/overview.jpg`: A numbered contact sheet showing all 25 loose fragments for convenience. Use the native-resolution images in `/workspace/fragments/` to inspect fine embroidery details.

### Fixed Anchor

- Fragment `frag_06` (`id = 6`) is fixed in the completed panel at `row = 0`, `col = 0`, `rotation = 0` (top-left cell, already upright).

### Task

Reconstruct the complete 5×5 tapestry panel by determining the exact grid cell `(row, col)` and clockwise quarter-turn `rotation` for all 25 fragments (`id = 1` through `25`, including the anchor `id = 6`).

- Use only the files in `/workspace/` and local computation. Do not look up external images, catalogs, or websites.
- Do not mirror or flip any fragment.
- `row` is an integer from `0` (top row) to `4` (bottom row).
- `col` is an integer from `0` (leftmost column) to `4` (rightmost column).
- Every `(row, col)` cell in `{0..4} × {0..4}` must be assigned to exactly one fragment `id` in `{1..25}` (strict 1-to-1 bijection).
- `rotation` is `0`, `90`, `180`, or `270`: the number of degrees **CLOCKWISE** applied to the loose image `frag_XX.jpg` to bring it into its upright orientation on the completed panel.
  - For example, if the edge currently facing right in `frag_XX.jpg` must face down in the completed panel, report `rotation = 90`.
  - If the fragment is upside down, report `rotation = 180`.
  - If the edge currently facing left in `frag_XX.jpg` must face down in the completed panel, report `rotation = 270`.
  - Equivalently, in Python/Pillow, `Image.open(path).rotate(-rotation)` yields the upright fragment.

### Output Format

Write a UTF-8 JSON file (no byte order mark, no duplicate keys, no `NaN`/`Infinity`, maximum size 64 KiB) to `/workspace/answer.json` with this exact schema:

```json
{
  "pieces": [
    {"id": <int>, "row": <int>, "col": <int>, "rotation": <0|90|180|270>}
  ]
}
```

Include all 25 entries for `id` `1` through `25` (in any order), with the fixed anchor `{"id": 6, "row": 0, "col": 0, "rotation": 0}`.

Scoring is strictly binary: `reward = 1` if and only if all 25 fragments match their exact ground-truth `(row, col, rotation)`. Missing, extra, duplicate, out-of-range, non-integer, or otherwise malformed submissions score `0`.
