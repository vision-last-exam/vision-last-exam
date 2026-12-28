# The vanishing neighbor

D03 Life Sciences & Agri-Food · II. Hyper-Capacity · 32 fluorescence micrographs

A time-lapse movie comes with two unlinked tables. Each of 544 cells has one anonymous point in the movie. Each pair of IDs has three consecutive measurements of the squared distance **between the two cells**, with no timestamp. Reconnect these tables and follow the membranes around 22 focal cells. The answer covers 303 distinct cells, 66 rings and 392 triples.

## Solvability reason

Follow the anonymous marks forward and backward using moving fluorescent ridges and dark interiors. The possible integer displacement vectors between two cells are constrained by the sum of their squared components. Compare these vectors with image-derived relative positions and motion at each potential start, then match the records so that each mark is used once. For each focal cell, follow the shared boundary of each pair of consecutive neighbors to its other junction and verify it in three frames per window.

### Why exact grading is justified

The grader compares cell IDs, junction triples and integer record starts. Pixel coordinates are intermediate estimates. A start is the index of the first of three recorded distances, so the time between exposures introduces no rounding uncertainty in the requested answer. The solver never has to date a biological transition between frames.

**Localization error.** After inference, `identity_audit.py` compares each estimated position with the unrounded centroids of all 2,014 persistent cells in the corrected maps for that frame. Across 2,511 distinct cell-frame observations in the query windows, even the largest error was smaller than the shortest distance to a competing centroid in each reconstruction.

| Reconstruction | Largest distance to correct centroid (px) | Smallest distance to another centroid (px) | Smallest within-observation lead (px) |
|---|---:|---:|---:|
| Reference | 3.48 | 3.96 | 2.88 |
| Marker watershed | 3.45 | 4.31 | 3.58 |

The last column subtracts the distance to the correct centroid from the distance to the nearest competitor **for the same observation**, then takes the minimum. These measurements check identity after matching. They do not set a pixel tolerance or establish which cells touch.

**Faint boundaries.** A short membrane can be hard to distinguish from a single junction in one image. The corrected maps show the same ring throughout each three-frame window, with all checked paths at least three pixels long in at least two frames per window. In the watershed reconstruction, 1,935 of the 1,960 adjacency checks had support in all three images and the other 25 in two. This counts five checks per triple, including repeated edges. Both reconstructions recovered all 66 complete rings from the public inputs.

**Record starts.** The reference score has a unique optimum over ordered pairs and all 30 possible starts when each point is used once. Five elimination passes on the corrected tracks independently fix the same 272 records. Both reconstructions recovered all 22 focal IDs and the exact start for each of the 303 participants. These checks support exact matching for this movie and the selected windows.

## Why the extra endpoint matters

The [original cell-tracking task](https://github.com/vision-last-exam/vision-last-exam/tree/main/tasks/bio-cell-tracking-001) asks for points in six cell bodies. [PR 253](https://github.com/vision-last-exam/vision-last-exam/pull/253) includes division, extrusion and net edge changes across an observation gap. Here 13 focal cells change their direct neighbors, **six retain their direct neighbors while a far endpoint changes**, and three remain stable. In one case the entire local graph returns to its initial state. A difference of endpoint graphs misses this event. An accurate assignment of all cell centers still leaves the membrane graph undetermined.

### Locations for human review

The locations are approximate focal centers at the middle frame of each window. Read the full three-frame interval around each time. Trace the relevant membrane away from the focal cell to its next three-way junction.

| Probe | Frames and pixel coordinates | Check |
|---|---|---|
| Q19 | 02 (206,475), 20 (212,469), 25 (215,467) | The boundary of C0194 and C0528 ends at C0277, then C0263, then C0277 again. The immediate neighbors of A are identical across the three windows. |
| Q01 | 05 (221,364), 13 (227,362), 30 (237,358) | The endpoint beyond C0122 and C0323 switches first. C0323 subsequently loses contact with A. |
| Q02 | 02 (529,402), 07 (524,399), 25 (523,393) | Two different outward boundaries change their far endpoints despite constant direct neighbors. |
| Q14 | 02 (225,270), 07 (230,268), 29 (231,268) | Two direct neighbors disappear from the ring. |

## Independent record and selection

Natalie A. Dye and Marko Popovic deposited [time-lapse microscopy and manually corrected tracking data](https://doi.org/10.5281/zenodo.22760592) for Drosophila wing disc epithelia. Spinning-disc confocal images of E-cadherin-GFP mark the apical junctions. The task uses the deposited surface projections and the corresponding TissueAnalyzer label maps. The annotations refer to the same movie and are independent of the benchmark algorithms. They are not a separate physical measurement. See [the study](https://doi.org/10.7554/eLife.57964) and `NOTICE` for attribution and the CC BY 4.0 terms. The question concerns only visible projected contacts, including early observations during adaptation.

Use movie 4, `Ecd_20150608_P1.zip`, under `Segmentation`, folders ending in `_000` through `_031`. For each time t copy that folder's `original.png` to `SOURCE/E{t}.png` and `tracked_cells_resized.tif` to `SOURCE/E{t}.tif`, with t written without leading zeros. The distributed PNGs preserve the original image data stream. Ancillary chunks were removed and all decoded pixels checked against the deposited files.

## Selection and independent evidence

Only the correspondence and times have been withheld. All observations are computed from the deposited cells. The 544 marks span frames 00–27 with 17 to 20 observations per frame. From 2,014 persistent tracks we kept all 303 participants and 241 surrounding cells. The participant regions and windows were fixed before the distance task. We selected pairs with local competitors and screened for reliable global recovery. Six unstable background tracks were removed from the earlier pool of 550. This is in-sample curation. The two reconstructions below were used during development and are separate from the [blind trial](trial.md).

1. `extract.py` reads each RGB identity and its interior centroid. It rounds each coordinate to the nearest integer with ties to even and falls back to a nearest interior pixel if needed. A supporting membrane pixel has different cell interiors on opposite sides along a row or column.
2. `topology.py` requires a closed cycle around the focal cell and a unique opposite cell across every outgoing membrane. Separately, `geometry.py` traces each shared membrane in the labels, requiring one unbranched path with the expected two three-way endpoints and no extra focal junction.
3. `panel.json` fixes the regions and windows. Each value in `records.json` gives the deposited RGB identity, record start, anonymous mark frame and zero-based point index. `pair_ids.json` fixes the ordered pairs. `catalog.py` computes every position and measurement from the same rounded coordinates.
4. `build.py` reconstructs the answers from the deposited maps and checks 198 focal-frame observations, covering 1,176 triples. `evidence.json` records minimum axial support and path lengths including endpoints. Sixteen observations have a shortest path of two pixels. In every window at least two frames have all checked paths three or more pixels long.

### Exact check against the source

`audit_support.py` starts with the anonymous points. It locates each one on the deposited image labels and enumerates every allowed ordered pair and start time. Only after matching does it compare against the manifest. The 575,144 possible assignments to a pair and time yield 450 exact matches for the 272 records. Of the 224 records needed for the answer, 82 have more than one exact match in isolation.

| Exact matches for one record | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Number of records | 166 | 65 | 26 | 8 | 1 | 3 | 3 |

A record with one surviving possibility must take it. Remove its two points from all other records and repeat. The five passes fix 166, 81, 22, 2 and 1 records respectively, without a conflict or an unused point. This proves uniqueness given the source tracks.

For example, in Q06 the record for C0075 and C0510 has values 288, 288 and 290. Seven ordered pairs and start times reproduce these numbers exactly. Five alternatives lose a point on the first pass. The remaining rival uses the points assigned to C0325 and C0472 at a proposed start of 27. Both points are taken on pass two, forcing the correct pair at frame 25 on pass three.

## Recovering the answer from the public inputs

Neither method uses the deposited tracks, the ID manifest or the answer key at inference. Both match every pair, including the 48 records with no graded participant. They recover **all 272 ordered pairs with their dates**, then use the assigned names in the contact graph. A record in isolation selects an incorrect pair or time in 103 cases for the first method and 102 for the second. Of the 224 records needed for grading, 83 and 86 are locally misidentified respectively. Every probe involves at least one such record in each method.

The reference estimates motion in both directions by patch correlation and recenters each mark on the dark cell interior. Geodesic partitions using additional seeds for unmarked interiors yield centroid estimates. For a proposed pair of tracks and a start, find the nearest integer vector with each required squared length. Constrain its horizontal component in the first frame only. Score the differences from estimated relative positions and changes in relative position from optical motion. Select exactly one candidate per record and use every point once by binary linear optimization.

The second implementation was developed with a methodological brief and no key. It uses watershed regions, a robust temporal fit and the probabilities of nearby integer coordinates for each endpoint. It scores a relative displacement by combining the rounding distributions of both cells. The assignment uses the same one-use constraint. Both reconstructions check the perimeter and the outgoing membranes across three frames, using different segmentations and aggregation rules.

### Checking every pair and time under the reference score

`full_cover.py` reads the reference observations, the proposed assignment and the public distance log. It covers both orders of every pair of distinct marks at all 30 starts for all records, or **2,410,398,720 hypotheses**. It extends the reference score to reversed hypotheses by enforcing a positive horizontal displacement of at least eight pixels in the initial frame. Each frame uses its nearest legal integer vector as in the reference method.

All cost terms are nonnegative. A score at most 6.7001 requires the initial separation to be within `sqrt(0.4 * (exp(6.7001) - 1))` pixels of a legal vector of length at most 96. Range search followed by rejection on partial cost retains 151,249 possibilities within this bound. The program also checks agreement with the competitive entries in the original shortlist.

The program finds a nonnegative price per point. Add the two prices to each candidate cost. Every full assignment uses every point once, so all totals increase by the same amount. After pricing, the largest selected cost is below 4.680. Each retained alternative exceeds its own record's selected cost by more than 0.19999. Each rejected alternative already cost over 6.7001 before pricing. Any different assignment, including any change of date, must therefore cost more. This proves uniqueness under the stated score on these visual estimates. It does not establish invertibility of the microscopy process.

### Sensitivity and shortcuts

`stability.py` repeats the price check on the shortlists. `flow_control.py` varies the motion weight and increases the number of candidates. Margins are in each estimator's own cost units.

| Method | Kept per record | Local errors | Worst rank of correct match | Global errors | Minimum adjusted margin |
|---|---:|---:|---:|---:|---:|
| Reference, motion weight 0.50 | 45 | 103 | 23 | 0 | 0.231 |
| Weight 0.35 | 72 | 104 | 28 | 0 | 0.200 |
| Weight 0.65 | 72 | 104 | 22 | 0 | 0.250 |
| Second method | 48 | 102 | 13 | 0 | 0.376 |

Using just the three scalar distances between estimated centers and nearest-neighbor retrieval produces 268 and 270 local errors respectively. Even the best 64 such matches omit the truth for 195 and 189 records respectively. Thus a scalar distance comparison loses useful directional information.

One more control retains the integer-vector score but replaces segmented centers with raw tracks and computes motion by differencing those tracks. Default scikit-image iterative Lucas–Kanade flow propagated from each anchor loses the correct pair or time from the top 72 for 106 of the 224 records needed for grading. Recentered patch tracking alone loses 70. In those cases even an ideal optimizer confined to those candidate lists would fail.

| Contact reconstruction | Correct focal IDs | Exact rings | Exact queries | Reward |
|---|---:|---:|---:|---:|
| IDs and anonymous points paired in list order, static triangulation, all starts zero | 0/22 | 0/66 | 0/22 | 0 |
| True starts and focal IDs, Delaunay meshes of all persistent centers per frame | 22/22 | 29/66 | 4/22 | 0 |
| True starts, focal IDs and endpoint rings, copy the first ring into the middle | 22/22 | 52/66 | 8/22 | 0 |
| Tracking, assignment and geodesic partition | 22/22 | 66/66 | 22/22 | 1 |
| Separate tracking, assignment and marker watershed | 22/22 | 66/66 | 22/22 | 1 |

With true markers for every persistent cell at every frame, correct starts and focal identities, watershed with Gaussian smoothing of 0, 0.8 and 1.3 pixels recovers 65, 66 and 63 rings. This privileged control checks whether a membrane can be read once all tracks are known. A uniform guess for just one focal ID among 544 succeeds with probability 1/544. Scoring requires every probe to be correct, up to the stated ordering symmetries.

## Reproduction

Run from the task directory with Python 3.11. The Dockerfile pins the reference dependencies. For additional author checks we used scikit-image 0.20.0, NumPy 1.24.2, SciPy 1.14 and Pillow 10. Use an empty directory OUT outside the task. The two inference programs and the full association certificate need only the public inputs. The evaluator, stability check and controls read the answer or the record manifest after inference. The example copies the assets because the reference writes its answer to the input directory.

```sh
mkdir -p OUT
cp -R environment/assets OUT/input
python -I -B solution/solve.py OUT/input --archive OUT/reference
python -I -B authoring/independent.py environment/assets --output OUT/secondary.json --archive OUT/secondary
python -I -B tests/evaluate.py --gt tests/gt.json --pred OUT/input/answer.json --reward OUT/primary.txt --report OUT/primary-report.json
python -I -B tests/evaluate.py --gt tests/gt.json --pred OUT/secondary.json --reward OUT/secondary.txt --report OUT/secondary-report.json
python -I -B authoring/full_cover.py OUT
python -B authoring/stability.py OUT
python -B authoring/flow_control.py OUT
python -B authoring/track_control.py OUT
```

For the following checks supply the original projections and label maps in SOURCE as described above.

```sh
python -B authoring/build.py SOURCE OUT/rebuilt
python -B authoring/baselines.py SOURCE OUT/controls
python -B authoring/watershed_ablation.py SOURCE OUT/markers
python -B authoring/identity_audit.py SOURCE OUT
python -B authoring/audit_support.py SOURCE OUT
```
