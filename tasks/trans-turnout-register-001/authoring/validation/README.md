# Reconstructing the turnout register

## Origin and selection

The images come from [L4R_NLB v1.0](https://doi.org/10.5281/zenodo.14260575), published by Carsten Thomas, Tina Hiebert and Philipp Fritz Jass at HTW Berlin. [NRK](https://nrkbeta.no/2013/01/15/nordlandsbanen-minute-by-minute-season-by-season/) filmed the four railway journeys from the cab and synchronized the passes by location. See the [attribution and license](../../NOTICE).

The [manifest](records.json) identifies each original PNG and annotation by archive and member path. It records the facing fork and two track IDs, the crop boxes, survey rows and randomized presentation. The season codes 1 through 4 refer to summer, winter, fall and spring. Each retained frame index refers to one physical turnout in this selection. The approach, adjacent track layout and fixed equipment were checked across passes. A frame index on its own cannot distinguish multiple turnouts visible in a yard.

All 49 exposures are real photographs. For each exposure, the original 1920 × 1080 pixels were converted to grayscale using Pillow mode L, then cropped into a 430 × 225 upper panel and a 432 × 298 lower panel. Each box includes its top and left edges and excludes its bottom and right edges. The gap spans 17 original rows. The two sets of filenames were independently shuffled using Python's `secrets.SystemRandom`. A separate random bit per exposure reflected 26 of the lower panels horizontally. The manifest fixes these choices so the rebuild needs no random seed. Writing fresh arrays to PNG strips metadata. The rebuild writes panels in filename order and assigns one modification time to all public inputs.

[Rail point excerpts](rail_points.json) preserve the selected switch and the two original track records from each published annotation. The [paper](https://www.mdpi.com/2306-5729/10/12/210) describes the annotation process and the tool's automation features. The dataset provides no per-point guarantee of exclusively manual entry. The reference uses these published records. No generative model supplied the images or replacement rail labels.

## Run the checks

From the task root, the following commands use the included excerpts and public panels. The first reconstructs the reference before reading the grading key. The second replays the pilot horizontal coordinates under several interpolation rules.

```sh
python -I -B authoring/validation/replay.py
python -I -B authoring/validation/sensitivity.py
```

For the complete rebuild, extract the four seasonal ZIP files from the linked Zenodo version into a common directory. Only the 49 PNGs and 49 annotation files listed in the manifest are needed. The argument to `--source` is the parent of the four `L4R_NLB_*` directories. The script never downloads files.

```sh
python -I -B authoring/validation/replay.py --source /path/to/extracted
```

The full check reads the originals, reconstructs the images and labels, then compares all 98 decoded crops, the original annotation excerpts, the 85 survey rows and the grading key. The default output is temporary. Add `--output /path/to/new-folder` to keep a copy of the reconstructed `environment/assets/` and `tests/gt.json` outside this task. The destination must be new. Run without `-O` to keep the assertions enabled.

With Python 3.11.8, NumPy 1.26.4, SciPy 1.14.0 and Pillow 10.2.0 linked to zlib 1.2.13, all 98 PNGs were byte-identical to the task assets. A second build with SciPy 1.13.1 and Pillow 11.3.0 linked to zlib-ng reproduced all pixels and labels with different PNG compression. Pixel agreement is mandatory. The byte comparison is reported separately.

## Where the reference comes from

1. Each lower panel belongs to its original exposure. The stored reflection bit gives the inverse operation. For each chosen facing fork, the direction in the published switch record identifies the route followed by the train and the corresponding side with a visible blade gap. The selected observations agree within each group. There is no independent switch-machine log.
2. For each route, fit the two published rail centerlines as horizontal position versus scanline using shape-preserving cubic Hermite interpolation (PCHIP). At repeated scanlines, retain the last published control. Find the first intersection of the two inner centerlines when moving away from the near switch marker. Subtract the upper panel's crop origin and round to the nearest pixel.
3. At each frozen survey row, evaluate both rails of the left route and then both rails of the right route. The inner two reverse their horizontal order across the crossing. The 49 camera-side and 36 farther sections all have four supported trajectories. Thirteen farther sections were omitted because of uncertain support, snow or nearby trackwork.
4. Check the rail spacing, the marker in the restored near panel and alternative interpolation rules. The smallest adjacent spacing was 20.29 px. Relative to PCHIP, the largest horizontal change under the three pretrial checks was 4.50 px. The largest crossing shift after linear interpolation was 3.61 px. The allowed errors are 8 px horizontally and 4 px in crossing distance, both inclusive. The contrast check searches within six pixels of each known rail over a nine-row band. Its maximum ridge or trough shift of 5 px is conditional on that neighborhood.

## Sensitivity of the earlier pilot failure

The only miss in the [earlier pilot](../pilot/README.md) under the frozen rule is F09, row 184, the left route's right rail. Its local controls are (79, 167), (109, 177), (136, 189) and (158, 205). The submitted x was 117. PCHIP gives 126.04447, rounded to 126, so the accepted interval starts at 118.

The [authors' spline implementation](https://github.com/railway-perception-htw-berlin/Labels4Rails/blob/9ca3ff85e8e72e234c23b43067eb23d3eb5c1063/src/labels4rails/utils/geometry/image_splines.py) uses centripetal Catmull–Rom with exponent 0.5. The audit evaluates the continuous curve at the requested scanline before rasterization. It gives 126.15618 at the disputed point. Both cubic rules pass 339 of the 340 readings, and the largest difference between their unrounded predictions is 2.445 px. These checks share the same source controls.

A straight segment gives 124.75, rounded to 125. Under that alternative all 340 horizontal readings would pass, with 117 exactly on the boundary. The script also reports uniform and chordal parameterizations as sensitivity tests. In particular, the chordal variant is sensitive to the one-row helper points at the endpoints and passes only 335 readings. These alternatives leave the grading key unchanged.
