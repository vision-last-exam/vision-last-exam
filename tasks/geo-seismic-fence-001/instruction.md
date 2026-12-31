# 3D Seismic Fence-to-Interior Time-Slice Matching

You are given 12 enclosing **3D reflection seismic fence diagrams** (`/workspace/fence_01.png` through `/workspace/fence_12.png`) and 24 candidate **interior horizontal time-slices** (`/workspace/slice_A.png` through `/workspace/slice_X.png`).

## Geometry & Pixel Layout

Each fence diagram corresponds to a disjoint `128 x 128 x 128` 3D seismic sub-volume rescaled from the pre-clipped 8-bit marine reflection amplitude survey, with coordinates:
- `x` in `0..127` (West to East)
- `y` in `0..127` (North to South)
- `t` in `0..127` (vertical two-way travel time / depth, top to bottom)

Each `/workspace/fence_XX.png` is a lossless `352 x 400` 8-bit grayscale PNG containing the four outer vertical walls pasted at **native 1:1 voxel resolution** with zero resampling and zero overlay on the seismic pixels (panel borders and 1-pixel `t*` ticks sit strictly outside the data boxes). All four walls of a given block share a single joint linear z-score normalization (`mean = 128, std = 48`, clipped to `[0, 255]`), preserving relative amplitudes and exact shared corner traces (`N[t, 0] == W[t, 0]`, `N[t, 127] == E[t, 0]`, `S[t, 0] == W[t, 127]`, `S[t, 127] == E[t, 127]`):

- **North wall `N` (`y = 0`)**: horizontal axis = `x` (`0..127`), vertical axis = `t` (`0..127`), top-left corner at pixel `(x=24, y=52)` (`cols 24..151`, `rows 52..179`).
- **South wall `S` (`y = 127`)**: horizontal axis = `x` (`0..127`), vertical axis = `t` (`0..127`), top-left corner at pixel `(x=200, y=52)` (`cols 200..327`, `rows 52..179`).
- **West wall `W` (`x = 0`)**: horizontal axis = `y` (`0..127`), vertical axis = `t` (`0..127`), top-left corner at pixel `(x=24, y=248)` (`cols 24..151`, `rows 248..375`).
- **East wall `E` (`x = 127`)**: horizontal axis = `y` (`0..127`), vertical axis = `t` (`0..127`), top-left corner at pixel `(x=200, y=248)` (`cols 200..327`, `rows 248..375`).

The target depth is **`t* = 64`** (exact local row index `64` within each `128 x 128` wall, marked by the 1-pixel external `t*` ticks at canvas rows `116` for `N`/`S` and `312` for `W`/`E`).

Each candidate `/workspace/slice_X.png` is a raw `56 x 56` 8-bit grayscale PNG showing an interior horizontal slice cropped strictly to **`x in 36..91` (columns `0..55`, West to East)** and **`y in 36..91` (rows `0..55`, North to South)** — leaving a **36-voxel blind margin on all four sides** (zero shared pixels with the outer walls). Each candidate slice is independently z-score normalized (`mean = 128, std = 48`, clipped to `[0, 255]`).

## Task

Determine the unique interior horizontal time-slice at exact target depth **`t* = 64`** belonging to each of the 12 seismic blocks:
- Exactly **12** of the 24 candidates (`slice_A` .. `slice_X`) are the true interior slices at `t* = 64`, one per fence (**strictly injective**: no candidate may be assigned to two fences).
- The remaining **12** candidates are **off-depth decoys** extracted from the exact same interior `[36:92, 36:92]` footprint of these 12 blocks at depths different from `t* = 64`.

## Output Format

Write a single UTF-8 JSON object to `/workspace/answer.json` mapping every fence ID (`fence_01` through `fence_12`) to its matched candidate ID (`slice_A` through `slice_X`, without `.png` extension).

Example format (synthetic placeholders only):

```json
{
  "fence_01": "<slice_id>",
  "fence_02": "<slice_id>"
}
```

## Grading Criteria (Exact Binary Match)

- `/workspace/answer.json` must be valid strict UTF-8 JSON (no duplicate object keys, no `NaN`/`Infinity`/`-Infinity`, no leading/trailing whitespace inside keys or values).
- Root value must be a JSON object with the **exact** 12 keys `fence_01` through `fence_12` (no missing keys, no extra keys).
- Every value must be a string in `slice_A` through `slice_X` (exact case, no `.png` suffix), and all 12 values must be pairwise distinct.
- Reward is **`1`** if and only if all 12 fence-to-slice mappings match ground truth exactly, and **`0`** otherwise.
