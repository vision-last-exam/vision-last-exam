# The four-season turnout register

The task tests **D06 Transportation & Aerospace** and **II. Hyper-Capacity**. The same archive has three distinct kinds of identity. The near and far panels must come from one exposure, exposures from different passes must show the same physical turnout, and the running rails must retain their route identity when their horizontal order changes.

- [Worked solution and visual landmarks for all 17 groups](validation/derivation.md)
- [Synchronized video matches and visual checks for all 17 turnouts](gps_sync/README.md)
- [Source manifest, reference reconstruction and measurement sensitivity](validation/README.md)
- [Two completed Harbor trials and verifier replays](astra-xhigh/README.md). The fresh 4 px trial missed one crossing. The earlier 10 px trial passed.
- [Earlier pilot with the prose-only output specification](pilot/README.md)
- [Attribution and license](../NOTICE)

## What makes the task different

The train in [trans-rail-speed-001](https://github.com/vision-last-exam/vision-last-exam/tree/main/tasks/trans-rail-speed-001) provides a speed measurement. Here every requested feature is visible in the inspection views. In [game-jigsaw-reconstruct-001](https://github.com/vision-last-exam/vision-last-exam/tree/main/tasks/game-jigsaw-reconstruct-001), restoring the pieces determines the requested locations and orientations. In this task, even a perfect reconstruction of each exposure still leaves the cross-season association and route survey unresolved. Two switches in one yard can share the same buildings and background.

The related [retinal vessel task](https://github.com/vision-last-exam/vision-last-exam/pull/345) supplies crossings and root maps. Here a solver must first reconstruct the exposures, separate adjacent physical sites, find the crossing on the specified approach and distinguish rail roles across it.

## Solvability reason

Comparing rail edges across the missing strip under shifts and reflections yields a unique optimum under the documented one-to-one assignment cost. Follow the incoming track past trailing merges and compare fixed landmarks across passes, using the extra near X in F36 to distinguish it from F08 and the exposed blade tips to identify the gap. In each far panel, extend the two inner rail heads across the physical gap and trace both routes to the queried rows. The worked solution's maximum errors of 3.61 px at crossings and 7 px at rail centers fit within the respective 4 px and 8 px limits, and the closest rounded centers are 20 px apart, so adjacent acceptance intervals remain disjoint.

The [measurement audit](validation/README.md#how-the-limits-compare-with-image-measurements) includes four archived rail readings and a crossing perturbation study. All 196 cases with a 2 px shift per inner rail stayed within 4 px of the key. At 2.5 px, ten cases exceeded it.

## Evidence and scope

The 98 PNGs are grayscale crops of real NRK frames released in [L4R_NLB v1.0](https://zenodo.org/records/14260575). The source frames and recorded crop and reflection choices establish exposure identity and orientation. The [synchronized video audit](gps_sync/README.md) matched 49 source frames in a pool of 140 candidates and recovered all 17 groups by presentation frame. Inspection of the approaches and later frames distinguished adjacent switches. The selected facing-fork direction determines the gap side, and the published rail controls determine the scoring coordinates. No independent switch-machine telemetry was available.

A uniform random pairing alone succeeds with probability 1/49!, before considering reflections, grouping or geometry. A filename and query-only control scores zero. Its same-suffix matches recover none of the 49 pairs. The best of three SIFT similarities yields 24/49 correct nearest neighbors on the F panels. Combining each similarity with three linkage rules recovers zero whole groups in each run. The panel algorithm, in contrast, recovers all pairs and orientations under eight of its nine settings. Related descriptors helped select cuts for visible continuity, so this last check is specific to the supplied set.

Across 85 sections a reader must distinguish guard rails and neighboring track, compensate for snow and changing light, and maintain left and right route labels through the X. The camera-side cuts alone have 49 opportunities to exchange the two inner rails. There is no timed human study. The current trial recovered all discrete associations and rail readings but missed one crossing by 0.20 px beyond tolerance.

## Local verification

From the task root, use Python 3.11 and the Dockerfile dependencies. The checks do not invoke a model or require network access. The grader and its regression tests use only the standard library.

```sh
python -I -B authoring/gps_sync/verify_sites.py
python -I -B authoring/validation/observation_error.py
python -I -B authoring/validation/test_grader.py
python -I -B authoring/validation/replay.py
python -I -B authoring/validation/sensitivity.py
python -I -B authoring/validation/no_pixels.py
python -I -B authoring/validation/panels.py
python -I -B authoring/validation/baseline.py
```

The [worked solution](validation/derivation.md#which-measurements-are-recorded-in-the-solution) combines recorded image observations with executable matching and curve fitting. The [trial archive](astra-xhigh/README.md) distinguishes original scores from replays. Only `environment/assets/` is copied into the participant workspace.
