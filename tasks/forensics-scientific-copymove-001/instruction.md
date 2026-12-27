# Forensic Copy-Move Duplication Detection and Localization in Scientific Figures

## Workspace

In `/workspace/figures/`, you are given **30 metadata-stripped scientific research figures** (`figures/fig_01.png` through `figures/fig_30.png`, listed in `/workspace/manifest.json`) drawn from scanning electron microscopy (SEM), transmission electron microscopy (TEM), fluorescence microscopy, brightfield microscopy, H&E histopathology, and gel/Western-blot assays.

Each figure is either:
- **Authentic (`"forged": false`)**: contains no intra-image copy-move duplication, or
- **Forged (`"forged": true`)**: contains a **single copy-move duplication event** in which one biological, nanoparticle, tissue, or gel feature (covering ~1% to ~10% of the figure area) was copied from one location and pasted elsewhere within the same figure (with possible translation, slight rotation, or intensity blending).

## Task

Examine all 30 figures (`fig_01` through `fig_30`) and determine:
1. Whether each figure is authentic (`"forged": false`) or contains a copy-move duplication (`"forged": true`), and
2. For every forged figure, the pixel coordinates `[[x1, y1], [x2, y2]]` of the **two duplicated region centers** (the source region and its pasted copy, in either order; origin `(0, 0)` at top-left, `x` right, `y` down).

## Output Format

Write `/workspace/answer.json` with the exact structure:

```json
{
  "figures": {
    "fig_01": {
      "forged": true,
      "regions": [[142.5, 218.0], [389.2, 411.5]]
    },
    "fig_02": {
      "forged": false,
      "regions": []
    }
  }
}
```

Rules:
- Top-level JSON object must contain only the key `"figures"`, mapping every figure ID `"fig_01"` through `"fig_30"` (exact 30 keys).
- For every figure:
  - `"forged"` must be a JSON boolean (`true` or `false`).
  - `"regions"` must be `[]` when `"forged"` is `false`, and a list of **exact 2** `[x, y]` numeric pairs within the image dimensions `[0, width] x [0, height]` when `"forged"` is `true`.
- Standard JSON only (no `NaN`/`Infinity`, no duplicate keys).

## Verification Criteria

Your submission receives reward `1` if and only if:
1. All 30 figures are classified correctly (`0` false positives and `0` false negatives on `"forged"`), and
2. For every forged figure, the two reported `[x, y]` region centers match the two distinct ground-truth duplicated components 1-to-1 such that each point lies within `35.0` pixels of its component's ground-truth centroid and inside that component's `10`-pixel-padded bounding box.
