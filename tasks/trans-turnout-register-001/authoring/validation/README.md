# Reconstructing the turnout register

## Origin and selection

The images come from [L4R_NLB v1.0](https://doi.org/10.5281/zenodo.14260575), published by Carsten Thomas, Tina Hiebert and Philipp Fritz Jass at HTW Berlin. [NRK](https://nrkbeta.no/2013/01/15/nordlandsbanen-minute-by-minute-season-by-season/) filmed the four railway journeys from the cab and synchronized the passes by location. See the [attribution and license](../../NOTICE).

The [manifest](records.json) identifies each original PNG and annotation by archive and member path. It records the facing fork and two track IDs, the crop boxes, survey rows and randomized presentation. The season codes 1 through 4 refer to summer, winter, fall and spring. Each retained frame index refers to one physical turnout in this selection. The approach, adjacent track layout and fixed equipment were checked across passes. A frame index on its own cannot distinguish multiple turnouts visible in a yard.

All 49 exposures are real photographs. For each exposure, the original 1920 × 1080 pixels were converted to grayscale using Pillow mode L, then cropped into a 430 × 225 upper panel and a 432 × 298 lower panel. Each box includes its top and left edges and excludes its bottom and right edges. The gap spans 17 original rows. The two sets of filenames were independently shuffled using Python's `secrets.SystemRandom`. A separate random bit per exposure reflected 26 of the lower panels horizontally. The manifest fixes these choices so the rebuild needs no random seed. Writing fresh arrays to PNG strips metadata. The rebuild writes panels in filename order and assigns one modification time to all public inputs.

[Rail point excerpts](rail_points.json) preserve the selected switch and the two original track records from each published annotation. The [paper](https://www.mdpi.com/2306-5729/10/12/210) describes the annotation process and the tool's automation features. The dataset provides no per-point guarantee of exclusively manual entry. The reference uses these published records. No generative model supplied the images or replacement rail labels.

## Run the checks

From the task root, the following commands use the included excerpts and public panels. The first reconstructs the reference before reading the grading key. The second replays the pilot horizontal coordinates under several interpolation rules. For the 49 frame matches and the check against all candidate switch boxes, see the [synchronized video audit](../gps_sync/README.md).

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

## How the limits compare with image measurements

Use the [worked solution](derivation.md) as the practical benchmark for the pass limits. It reads the public panels and reaches a maximum Euclidean error of √13 = 3.60555 px on 49 crossings and a maximum horizontal error of 7 px on 340 rail centers. The inclusive limits of 4 px and 8 px leave 0.39445 px and 1 px of headroom, respectively. These margins describe this solution on these images. [Trial history](../astra-xhigh/README.md) records the versions evaluated.

The reference coordinates are integer pixel centers. PCHIP gives continuous positions, which are rounded once when building the key. The verifier compares the submitted coordinates directly with this fixed key, preserving decimal precision. Rounding an individual reference coordinate can move it by up to 0.5 px, or up to √0.5 px in two dimensions. That quantization is only one contribution to measurement uncertainty.

Run the following check from the task root. It recomputes the solution from the panels and compares existing readings. It makes no model calls.

```sh
python -I -B authoring/validation/observation_error.py
```

### Crossing uncertainty

The X is inferred from visible rail segments on either side of a physical gap. Its position depends on how each inner rail is traced. The worked solution combines two local fits with a visual mark. Against the integer key, its median, 95th percentile and maximum distances are 1.414, 2.931 and 3.606 px. All 49 are within 4 px.

To isolate sensitivity to lateral tracing error, translate each inner PCHIP curve horizontally by either +d or −d and intersect the two displaced curves locally. The four sign combinations per image cover both a shared shift and opposing shifts. Each row below uses 49 × 4 = 196 cases. The second column measures motion from the original continuous intersection. The third includes the effect of using the rounded grading key.

| d per rail (px) | Largest motion (px) | Largest distance to key (px) | Outside 4 px |
| ---: | ---: | ---: | ---: |
| 0.5 | 0.82633 | 1.29970 | 0 |
| 1.0 | 1.68148 | 2.05782 | 0 |
| 1.5 | 2.57173 | 2.90366 | 0 |
| 2.0 | 3.46133 | 3.79322 | 0 |
| 2.5 | 4.35036 | 4.68220 | 10 |

The 4 px limit covers all tested shifts through 2 px per rail, including pixel quantization. At 2.5 px some cases fail. The sweep tests a specific error model. Changes in local slope, selecting a guard rail and larger errors in snow remain possible. The image-based solution provides the direct evidence of attainable accuracy. The perturbation sizes are scenarios, not measured error bounds.

### Rail-center uncertainty

The [archived readings](rail_readings.csv) contain four estimates per coordinate, indexed by photo, scanline and route role. The first used local profiles and a projected-gauge adjustment. The second used the enlarged ruler in the worked solution. The third adjusted manual marks using local ridges. The fourth used a separate enlarged ruler reading. They share the same crossing estimates and count as four rail measurements only. The script checks that the second column of estimates matches the executable solution everywhere.

| Reading | Median absolute error (px) | 95th percentile (px) | Maximum (px) | Within 8 px |
| --- | ---: | ---: | ---: | ---: |
| Profile | 1.0 | 3.0 | 9.0 | 339/340 |
| Ruler used in solution | 1.0 | 4.0 | 7.0 | 340/340 |
| Ridge | 0.9 | 3.7 | 13.1 | 338/340 |
| Repeat ruler | 1.0 | 3.0 | 8.0 | 340/340 |

The 8 px limit covers both complete ruler readings. The profile and ridge methods miss the left route's right rail in F09 at row 184. The ridge method also misses that rail in F49 at row 153. These observations show where localization is difficult. They do not establish a population error rate.

At the 85 measured sections, the minimum separation after rounding is 20 px. Two adjacent acceptance intervals span 8 px on each side and still leave at least 4 px between them. A route swap therefore cannot be hidden by the tolerance. For discrete choices, each lower view must be used once. The [assignment check](panels.py) measures the cost increase for the best alternative pairing and orientation. [Site checks](../gps_sync/README.md) address nearby switches separately.

### A boundary case

For F34 the continuous PCHIP intersection is (202.11121, 70.33616). The stored pixel center is (202, 70). The [current submission](../astra-xhigh/current/answer.json) at (201.1, 74.1) is 4.19762 px from the key and 3.89731 px from the continuous point. With continuous crossing references all 49 of its crossings would pass. This is a sensitivity check on an archived answer. The reported score uses the same integer key for all photographs.

## Sensitivity of the earlier pilot failure

The only miss in the [earlier pilot](../pilot/README.md) under the frozen rule is F09, row 184, the left route's right rail. Its local controls are (79, 167), (109, 177), (136, 189) and (158, 205). The submitted x was 117. PCHIP gives 126.04447, rounded to 126, so the accepted interval starts at 118.

The [authors' spline implementation](https://github.com/railway-perception-htw-berlin/Labels4Rails/blob/9ca3ff85e8e72e234c23b43067eb23d3eb5c1063/src/labels4rails/utils/geometry/image_splines.py) uses centripetal Catmull–Rom with exponent 0.5. The audit evaluates the continuous curve at the requested scanline before rasterization. It gives 126.15618 at the disputed point. Both cubic rules pass 339 of the 340 readings, and the largest difference between their unrounded predictions is 2.445 px. These checks share the same source controls.

A straight segment gives 124.75, rounded to 125. Under that alternative all 340 horizontal readings would pass, with 117 exactly on the boundary. The script also reports uniform and chordal parameterizations as sensitivity tests. In particular, the chordal variant is sensitive to the one-row helper points at the endpoints and passes only 335 readings. These alternatives leave the grading key unchanged.
