# geo-runoff-gauge-001

D05 · III. Super-Decoding. Outline the drainage areas of eight stream gauges on five aerial photographs of bare, dissected hills.

## Solvability

Sunlight shows the shape of the ground. The sun stands at the top in A, at the lower right in B, on the left in C, at the bottom in D and on the right in E. Slopes that face it are pale and slopes that face away are dark, so the order of pale and dark tells a ridge from a valley.

Follow the channel up from the gauge and note every side valley that joins it. Then draw the crest around all of them, from one bank of the gauge to the other. Where a crest runs along the light and leaves no edge, it lies between the heads of the gullies on its two sides.

`evidence/A.jpg` to `E.jpg` show each photo beside a shaded relief map. Gauge 1 is outlined in yellow and gauge 2 in light blue. Dark blue lines are streams that drain at least 5 ha.

## Ground truth

`build_assets.py` samples USGS 3DEP elevation on a 2 m grid over a 4.4 km square. Flow follows the steepest descent to one of eight neighbours. Flats follow the spill path from depression filling. Each virtual gauge uses the cell with the largest upstream area among cells within 12 m. Its catchment includes all cells draining through it. An 11 m morphological opening removes narrow strips. Only elevation and gauge positions determine the outlines.

Areas are measured on the elevation grid before removing narrow strips.

| Gauge | Area | Outline | Moved | Slid | Match | Weak | Below 1 m | Below 2 m | Brightness alone |
|---|---|---|---|---|---|---|---|---|---|
| A1 | 100 ha | 6.0 km | 14% | 7% | 0.84 | 0 m | 55 m | 115 m | 100% |
| A2 | 61 ha | 3.8 km | 17% | 39% | 0.85 | 0 m | 55 m | 70 m | 100% |
| B1 | 105 ha | 5.8 km | 6% | 17% | 0.82 | 0 m | 55 m | 110 m | 100% |
| B2 | 32 ha | 2.7 km | 7% | 13% | 0.86 | 0 m | 35 m | 40 m | 100% |
| C1 | 36 ha | 3.3 km | 7% | 22% | 0.88 | 0 m | 40 m | 75 m | 100% |
| C2 | 39 ha | 3.5 km | 6% | 27% | 0.88 | 0 m | 55 m | 65 m | 100% |
| D1 | 51 ha | 3.7 km | 11% | 37% | 0.75 | 0 m | 80 m | 165 m | 100% |
| E1 | 46 ha | 3.0 km | 5% | 19% | 0.85 | 29 m | 55 m | 70 m | 100% |
| Limit | – | – | ≤ 25% | ≤ 40% | ≥ 0.60 | ≤ 40 m | ≤ 80 m | ≤ 170 m | > 50% |

- **Moved** is the largest fraction of a 60 m disc that changes sides under two levels of smoothing or added noise of 0.3, 0.5 or 1 m.
- **Slid** is the same share when the gauge moves 20 m or 40 m up or down its channel.
- **Match** is the median correlation along the outline between the photo and the shading predicted from the elevation, in windows of about 80 m. **Weak** is the longest stretch where correlation is below 0.30. Such stretches may cover at most 2% of the sampled boundary.
- **Below 1 m** and **Below 2 m** are the longest stretches where the ground falls by less than that within 15 to 35 m of the outline, on the side where it falls less. The 60 m around the gauge are left out.
- **Brightness alone** is the largest wrong share of such a circle for an area drained on a surface made from the brightness of the photo. The best of 96 combinations of light direction, blur and damping is picked with the key.

All catchments lie within their photos. None contains a depression deeper than 0.3 m over at least 400 m².

The sensitivity checks use 1 m masks. Scoring compares the final polygons on a 5 m grid. Each 60 m disc contains 441 samples, of which at most 220 may differ. The largest error fraction for the simplified reference outlines is 7.94%.

Run from the task root to download the elevation data and repeat all checks:

```sh
python3 authoring/build_assets.py --check tests/gt.json
```

## Files

- `areas.csv` lists centres, rotations, gauges and source tiles. `--fetch FOLDER` rebuilds the photos and `--write FILE` the key.
- `solution/solve.sh` holds the reference outlines, simplified to within 9 m.
- `NOTICE` credits USDA NAIP and USGS 3DEP and lists the changes to the imagery.
