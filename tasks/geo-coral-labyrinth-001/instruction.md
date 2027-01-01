Each of the 10 silent videos (`/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`) records a real X-ray computed tomography (CT) shallow axial peel through the solid carbonate interior of a reef-building meandroid brain coral drill core (*Diploria labyrinthiformis* and *Pseudodiploria strigosa*, Bermuda reef platform, `~45 mm` core diameter, rigidly aligned along the vertical growth axis on a uniform `0.25 mm` isotropic voxel grid, GE Medical Systems CT `BONE` reconstruction). Brighter pixels denote dense calcified aragonite thecal walls and septal ridges; darker pixels denote porous endothecal corallite valleys and horizontal dissepiment chambers.

Every video is standardized to `448x384`, `6.0 fps`, `37` frames (`6.17 s`), showing a centered `34.0 mm` circular interior axial aperture (`340x340 px`, `1:1` physical aspect ratio at `10.0 px/mm`, strictly inside the solid coral skeleton with all outer core-barrel edges excluded) framed by uniform dark margins. Red triangular markers (`▸` left, `◂` right) in the dark margins mark the exact horizontal meridional cut plane `y = 0` running **Left** (`x = -15.0 mm`) to **Right** (`x = +15.0 mm`). From frame `0` to frame `36`, the axial plane peels smoothly downward through only a **`9.00 mm` shallow slab** (`d = 0.00 mm` to `d = 9.00 mm`, `0.25 mm/frame`). Everything deeper than `9.00 mm`—including a **`20.00 mm` unobserved solid-coral blind wall** (`d = 9.00–29.00 mm`, `80` hidden isotropic slices) and the deep lower core—remains hidden.

The 18 candidate images (`/workspace/section_A.png` through `/workspace/section_R.png`) are standardized orthogonal vertical meridional X-ray CT cross-sections (`360x360`, 8-bit grayscale, canonical histogram-normalized, `1:1` physical aspect ratio at `12.0 px/mm`, zero labels or outer core edges) sliced vertically along `y = 0`. Each image spans the central **`30.0 mm` width** (`x = -15.0 mm` to `+15.0 mm`, matching the exact **Left-to-Right** video orientation) and **`30.0 mm` depth** from `d = 29.00 mm` (top edge) to `d = 59.00 mm` (bottom edge), strictly beneath the `20.00 mm` blind wall. Exactly 10 of the 18 images are the true deep meridional cross-sections of `/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`; the other 8 are unused real deep cross-sections from strictly disjoint Bermuda brain coral colonies in the same CT archive (spanning converging V-cups/Y-saddles, sweeping curved oblique ribbons, and high-curvature arches/meander loops).

For each clip, integrate the 3D morphogenesis revealed during the `9.00 mm` shallow axial peel—3D lateral drift `(dx/dd, dy/dd)` and curvature of meandering aragonite thecal walls, nearby off-plane meander bends (`y != 0`) migrating toward or retreating from `y = 0`, and valley-pinch or bifurcation geometry—to infer which hidden deep meridional cross-section (`section_A` through `section_R`) belongs to that coral core. Every clip maps to a distinct cross-section (strict injection; no reuse).

- Input videos: `/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`
- Candidate deep cross-sections: `/workspace/section_A.png` through `/workspace/section_R.png`
- Output file: `/workspace/answer.json`

Write a single UTF-8 JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "matches": {
    "clip_01": "<section_A..section_R>",
    "clip_02": "<section_A..section_R>",
    "clip_03": "<section_A..section_R>",
    "clip_04": "<section_A..section_R>",
    "clip_05": "<section_A..section_R>",
    "clip_06": "<section_A..section_R>",
    "clip_07": "<section_A..section_R>",
    "clip_08": "<section_A..section_R>",
    "clip_09": "<section_A..section_R>",
    "clip_10": "<section_A..section_R>"
  }
}
```

Grading rules:
- The top-level JSON object must contain only `"matches"`, mapping exact keys `clip_01` through `clip_10` (no missing, extra, duplicate, or whitespace-padded keys) to canonical section IDs `section_A` through `section_R` (strings with no leading/trailing whitespace).
- Strict injection required: all 10 assigned section IDs must be distinct (reusing any ID earns `0`); 8 decoy sections stay unassigned.
- Non-standard JSON constants (`NaN`, `Infinity`, `-Infinity`) and malformed JSON are rejected.
- All-or-nothing binary grading: reward is `1` iff all 10 matches equal ground truth; otherwise `0`.
