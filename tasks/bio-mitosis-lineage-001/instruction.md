You are given a 60-frame live-cell fluorescence microscopy time-lapse sequence of HeLa cell nuclei stably expressing H2B-GFP (histone H2B fused to green fluorescent protein) in `/workspace/frames/frame_000.png` through `/workspace/frames/frame_059.png` (`1100 × 700` lossless 8-bit grayscale PNGs, 0-indexed frames `0` through `59`).

The dense colony contains more than 70 nuclei at frame `0` and grows to over 130 nuclei by frame `59` through continuous cell migration and repeated mitotic divisions.

In `/workspace/queries.json`, `20` initial seed nuclei (`seed_01` through `seed_20`) are specified solely at frame `0` by their initial pixel centroid `[x, y]` and initial bounding box `[x_min, y_min, x_max, y_max]`, using standard image coordinates (`x` rightward in `[0, 1099]`, `y` downward in `[0, 699]`). All other nuclei in the field of view are unlabeled neighbors.

### Task

Track the complete lineage of each of the `20` initial seed nuclei (`seed_01` through `seed_20`) from `frame 0` through the final frame `frame 59`. All `20` queried lineages and all of their descendants remain inside the field of view through `frame 59`. Some seed nuclei do not divide during the sequence, some undergo a single mitotic division, and some undergo multiple divisions across two generations.

For each `seed_id`, report:
1. **`divided`** (`boolean`): `true` if the seed lineage undergoes at least one mitotic division during frames `1..59`, and `false` otherwise.
2. **`mitosis_frames`** (`list[int]`): ascending sorted list of 0-indexed mitosis onset frames for all divisions occurring within the lineage during frames `1..59` (empty list `[]` if `divided` is `false`; include multiplicity if two descendants of the same seed divide on the same frame). Following the Cell Tracking Challenge convention, the **mitosis onset frame** of a division is the first 0-indexed frame `t` (`1 <= t <= 59`) in which the dividing parent nucleus appears separated into two distinct daughter nuclei after appearing as a single parent nucleus in frame `t - 1`.
3. **`final_descendant_count`** (`int`): exact number of living tracked descendants belonging to the seed lineage in the final frame (`frame 59`).
4. **`final_centroids`** (`list[[float, float]]`): list of `[x, y]` pixel coordinates (in any order) of all living descendants of the seed lineage in `frame 59`, with length equal to `final_descendant_count`. Each predicted coordinate must lie inside the corresponding descendant nucleus in `frame 59`.

### Files

- Input frames: `/workspace/frames/frame_000.png` .. `/workspace/frames/frame_059.png`
- Initial seed specification (frame `0` only): `/workspace/queries.json`
- Required output file: `/workspace/answer.json`

### Output Schema

Write `/workspace/answer.json` as valid JSON (no `NaN`/`Infinity`, no duplicate keys) with this exact structure:

```json
{
  "lineages": {
    "seed_01": {
      "divided": false,
      "mitosis_frames": [],
      "final_descendant_count": 1,
      "final_centroids": [[x, y]]
    },
    "seed_02": {
      "divided": true,
      "mitosis_frames": [t1],
      "final_descendant_count": 2,
      "final_centroids": [[x1, y1], [x2, y2]]
    }
  }
}
```

Include all `20` keys (`seed_01` through `seed_20`) inside `"lineages"`, with no missing or extra keys.
