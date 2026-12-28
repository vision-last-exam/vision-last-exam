# The four-season turnout register

The task tests **D06 Transportation & Aerospace** and **II. Hyper-Capacity**. The same archive has three distinct kinds of identity. The near and far panels must come from one exposure, exposures from different passes must show the same physical turnout, and the running rails must retain their route identity when their horizontal order changes.

- [Worked solution and visual landmarks for all 17 groups](../solution/derivation.md)
- [Source manifest, reference reconstruction and measurement sensitivity](validation/README.md)
- [Two completed Harbor trials and verifier replays](astra-xhigh/README.md). The fresh 4 px trial missed one crossing. The earlier 10 px trial passed.
- [Earlier pilot with the prose-only output specification](pilot/README.md)
- [Attribution and license](../NOTICE)

## What makes the task different

The train in [trans-rail-speed-001](https://github.com/vision-last-exam/vision-last-exam/tree/main/tasks/trans-rail-speed-001) provides a speed measurement. Here every requested feature is visible in the inspection views. In [game-jigsaw-reconstruct-001](https://github.com/vision-last-exam/vision-last-exam/tree/main/tasks/game-jigsaw-reconstruct-001), restoring the pieces determines the requested locations and orientations. In this task, even a perfect reconstruction of each exposure still leaves the cross-season association and route survey unresolved. Two switches in one yard can share the same buildings and background.

The related [retinal vessel task](https://github.com/vision-last-exam/vision-last-exam/pull/345) supplies crossings and root maps. Here a solver must first reconstruct the exposures, separate adjacent physical sites, find the crossing on the specified approach and distinguish rail roles across it.

## Solvability reason

Compare the texture and track geometry on either side of the missing strip under both orientations and horizontal shifts, then enforce one use of each lower panel to recover a unique minimum for the stated matching cost. Group the restored photographs by branch layout and trackside landmarks, and inspect the exposed blade tips across passes to read the gap. Follow both inner rails through their X, identify the routes beyond it and use the neighboring scanlines to measure all four centers in route order. The closest adjacent centers are 20.29 px apart, and the largest pretrial interpolation changes of 4.50 px horizontally and 3.61 px at a crossing are within the inclusive 8 px and 4 px limits.

## Evidence and scope

The 98 PNGs are grayscale crops of real NRK frames released in [L4R_NLB v1.0](https://zenodo.org/records/14260575). The original files establish pair membership. Recorded transformations establish orientation, and synchronized passes plus visible track layouts identify the sites. Published track and switch annotations establish the measurement reference. The author scripts build it independently of the model's answer. The published positions are research annotations, with no separate switch-machine log.

A uniform random pairing alone succeeds with probability 1/49!, before considering reflections, grouping or geometry. A filename and query-only control scores zero. Its same-suffix matches recover none of the 49 pairs. The best of three SIFT similarities yields 24/49 correct nearest neighbors on the F panels. Combining each similarity with three linkage rules recovers zero whole groups in each run. The panel algorithm, in contrast, recovers all pairs and orientations under eight of its nine settings. Related descriptors helped select cuts for visible continuity, so this last check is specific to the supplied set.

Across 85 sections a reader must distinguish guard rails and neighboring track, compensate for snow and changing light, and maintain left and right route labels through the X. The camera-side cuts alone have 49 opportunities to exchange the two inner rails. There is no timed human study. The current trial recovered all discrete associations and rail readings but missed one crossing by 0.20 px beyond tolerance.

## Local verification

From the task root, use Python 3.11 and the Dockerfile dependencies. The checks do not invoke a model or require network access. The grader and its regression tests use only the standard library.

```sh
python -I -B authoring/validation/test_grader.py
python -I -B authoring/validation/replay.py
python -I -B authoring/validation/sensitivity.py
python -I -B authoring/validation/no_pixels.py
python -I -B authoring/validation/panels.py
python -I -B authoring/validation/baseline.py
```

The [oracle](../solution/solve.py) uses image matching, local crossing fits and visual measurements made on the public panels. The independent ruler reading has a maximum error of 7 px. The largest crossing error is sqrt(13) px. The crossing limit was revised after an earlier trial, so comparisons with previously submitted answers are retrospective. Only `environment/assets/` is copied into the participant workspace.
