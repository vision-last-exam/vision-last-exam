## Task

**Measure retinal fluid across five OCT volumes**

Estimate the reference segmentation from the scans. **Fluid (FLU)** combines intraretinal and subretinal fluid. Do not count vitreous, shadows or solid subretinal material as fluid. One labeled pixel in one slice counts as one voxel.

## Inputs

Use the images under `/workspace/assets/vol_01/` through `/workspace/assets/vol_05/`. Each directory contains 19 consecutive grayscale B-scans, `slice_00.png` through `slice_18.png`. Treat each directory as a separate volume. Use the native grid: `z` is the file index (0–18), `x` increases rightward (0–1023) and `y` downward (0–495), starting at the top-left pixel. Do not register or resample the slices, interpolate gaps or convert to physical units.

## Requirements

### Per-volume measurements

For every volume, report exactly these six fields:

- `central_slice_has_fluid`: true if at least one FLU pixel occurs on `slice_09.png` itself, regardless of other slices.
- `has_epiretinal_membrane`: true if the epiretinal membrane (ERM, label 12, along the inner retinal surface) occupies **at least 15,000 voxels** summed over all 19 slices.
- `has_subretinal_material`: true if subretinal material (SRM, label 1, distinct from fluid) occupies **at least 15,000 voxels** summed over all 19 slices. These two thresholds define substantial involvement for this task, not clinical diagnoses.
- `peak_fluid_slice`: the integer `z` with the most FLU pixels across all pockets combined. Use the earliest slice in a tie. The absolute error must be **≤ 1 slice**, and the submitted index must be in 0–18.
- `fluid_point_xy`: an integer pair `[x, y]` identifying fluid on **your submitted peak slice**. The point must be in bounds and within **3 pixels** of a reference FLU pixel on that same slice: `(x-u)^2 + (y-v)^2 ≤ 9` for some FLU pixel `[u, v]`. An empty slice cannot yield a hit, even if its index is within tolerance.
- `max_axial_fluid_span_px`: the longest uninterrupted run of FLU pixels down a single column, maximizing over **all** fixed `(z, x)` pairs. Count both endpoints; a gap ends a run. Report an integer from 1 to 496. Absolute error must be **≤ 6 pixels**.

### Two independent rankings

Rank all five volume IDs from largest to smallest for each criterion:

- `ranking_by_total_3d_fluid_desc`: number of FLU voxels in the entire volume.
- `ranking_by_largest_3d_pocket_desc`: number of voxels in the largest single 26-connected FLU component. Two distinct FLU voxels are neighbors if their indices differ by at most one in each of `z`, `y` and `x`, including diagonals across adjacent slices. Connectivity is transitive.

Both arrays must match exactly, with every ID appearing once. Break exact ties by ascending volume ID. Do not submit voxel counts.

## Output Format

Write a regular UTF-8 JSON file `/workspace/answer.json` (at most 1 MiB). Its only top-level keys are `volumes` and the two ranking names above. `volumes` is an object keyed by `vol_01`, `vol_02`, `vol_03`, `vol_04`, `vol_05`. The following is a **fictional example of one volume's value**, not a complete submission:

```json
{
  "central_slice_has_fluid": true,
  "has_epiretinal_membrane": true,
  "has_subretinal_material": true,
  "peak_fluid_slice": 14,
  "fluid_point_xy": [410, 212],
  "max_axial_fluid_span_px": 43
}
```

Use JSON booleans for flags and integer literals for all numbers (no decimals or exponents). Object keys must be exact, without duplicates, surrounding whitespace or extra fields.

## Scoring

The score is **1** only if all flags, both rankings and every measurement pass; otherwise it is **0**. All tolerances are inclusive, without rounding.
