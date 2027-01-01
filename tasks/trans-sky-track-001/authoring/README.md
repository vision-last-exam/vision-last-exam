# Evidence for the missing observing log

This directory is for reviewers. Only the five data files and the track attribution are copied into the solver environment. The date and the sampling interval are given. The station, time of night, flight levels, frame correspondence and image calibration are withheld.

## Build the research inputs

Only the ODbL position table and its attribution ship in Git. At build time a separate stage fetches two published GMN timelapses and a pinned d3-celestial catalogue, verifies all three SHA-256 digests and produces the clips and CSV. The original downloads, extraction program and site identifiers are excluded from the final working directory. The source sites must be reachable during a fresh build. No evaluation network is necessary. See [NOTICE](../NOTICE) for the research permission relayed by GMN. Keep the clips, star extract and built images out of public releases until redistribution terms are confirmed.

For the optional local checks below, run these commands from this task directory. They place a private copy of the problem inputs in a temporary directory outside Git.

```sh
docker build -t sky-local ./environment
export VLE_WORKSPACE_DIR="$(mktemp -d)"
container=$(docker create --network none sky-local)
docker cp "$container:/workspace/." "$VLE_WORKSPACE_DIR/"
docker rm "$container"
```

## Independent records

The two [GMN station records](../NOTICE) cover the same night in Wiesbaden. Source numbering starts at zero. Each picture summarizes a 10.24 s interval. The bottom 32 rows with the original clock and station label were removed. Gaps in A and B and the permutation of B simulate damage to the observing log. No stars or trails were added.

- For A and B, the raw index is 968 plus the round in the extraction manifest preserved in [gt.json](../tests/gt.json). A starts at 18:53:37 UTC. Its 12th retained picture is source 984, round 16, stamped 18:56:21. The three trail midpoints are near (69, 27), (1106, 123) and (39, 356) pixels from the upper left. B is from DE0005. C continues DE0005 at raw indices 1015–1020, 19:01:39 through 19:02:30.
- Aircraft identities are associations against historical radio positions using the original time strips and station geometry. No transponder address is visible in the pixels. The original altitude fields are withheld from the rectangular extract. Over the verification windows each matching record has its aircraft's listed altitude. The fourth pass was chosen for its different direction of travel on the same night, before running the joint station-free fit. Its six observed directions at the known site and time give a median separation of 0.67° from 4D2423 versus 30.64° for the next candidate in the local check.
- The star identifications and event rounds are geometric measurements. A second reduction used the station lens reports with the same measured trail segments. It agrees on all three HIP numbers and all event lists. It shares the segmentation, so the two checks cannot rule out a common endpoint error.

| Position | Address | Reported ft | Reports checked | HIP | Minimum angle by sky fit / station optics | Rounds |
| --- | --- | ---: | ---: | ---: | --- | --- |
| Top | 8003E2 | 36,000 | 17 | 97165 | 0.20° / 0.58° | 18, 19 |
| Middle | 780205 | 38,000 | 17 | 87833 | 2.40° / 2.35° | none |
| Bottom | 06A0E7 | 40,000 | 16 | 87833 | 0.18° / 0.15° | 14, 15 |
| Left in C | 4D2423 | 33,000 | 5 | — | — | only the address is scored |

The station-based reduction has a largest included distance of 0.92° and a smallest excluded distance of 2.10°. The 1.5° cutoff defines a proximity event, with more than half a degree of margin on either side in that reduction. It has no implication of physical occultation.

### Rechecking the source association

From the task directory, run `python authoring/source_checks.py CAMERA_DIR HEATMAP_DIR` with NumPy and FFmpeg. See [NOTICE](../NOTICE) for links and licensing. Name the two original timelapses `DE0004.mp4` and `DE0005.mp4`. Name the five corresponding daily heatmap blocks `map1227_36.gz` through `map1227_40.gz`. The check compares the actual crops in file order and reproduces all 43,076 disclosed positions. It checks the withheld levels from 18:53:30 through 18:58:40 UTC for the first three and from 19:01:30 through 19:02:40 for C. Only this optional check needs the original heatmap blocks.

A and B came through an all-intra x264 CRF 8 intermediate and were then stored as lossless grayscale luma. Their measured mean absolute differences from the source crops were 0.010 and 0.013 out of 255, with maxima 4 and 3. C was extracted directly and matched exactly. The 44 delivered frames are all intra-coded, with no audio or original time tags. The star list keeps entries of magnitude ≤ 5.5, right ascension modulo 360°, and both angles rounded to five decimals.

## Independent recovery from the task files

Run `bash solution/solve.sh` with `VLE_WORKSPACE_DIR` set as above. The solution reads no archived data, labels or location. It logs intermediate measurements.

1. Match persistent star triangles to the supplied catalogue and fit each radial camera model. Measure relative sidereal motion across all images of a camera. After removing a shared phase, the inferred integer rounds on A and B require maximum deviations of 0.308 and 0.286 rounds. Cutting the fractional residuals at every cyclic gap gives at least 0.435 rounds for any other relative assignment. At a 0.35-round bound each camera has one relative sequence.
2. Match the ends of overlapping trails in the two celestial frames. Rounds 14, 15 and 27 agree to 0.28°, 0.28° and 0.37° for the same two-round offset. The best individual match under any competing offset is 2.14°. Trace each reference trail in both directions and use finite arcs when measuring star distances. Extrapolating the bottom trail on rounds 13 or 16 would count unsupported events. Using A alone loses both top events.
3. Precess the stellar frame and rotate it into Earth-fixed coordinates at each trial time. For each radio track and allowed level, interpolate the horizontal positions, treating each report as a bin midpoint. Given aircraft position **p** and measured unit direction **u**, intersect **p** − d **u** with the Earth sphere of radius 6,371 km, taking the near intersection. All rays should infer one stationary site. Search all track spans at one-second steps with every allowed level and distinct addresses. The first three levels must sum to 114,000 ft. No restriction on the site is needed.
4. Keep passes with root mean square (RMS) site scatter ≤ 2 km and pairwise pass centers within 4 km. Rank by pooled site RMS, giving each pass equal weight. Of 2,677 combinations all have the same ordered addresses and all times are in 18:56:07–18:56:30 UTC. The minimum is 0.503 km at 18:56:20, around 50.1204° N, 8.3369° E. The best alternative scored level triple gives 0.674 km. For the first three passes alone, the smallest within-pass scatter for these two classes is 0.249 versus 0.435 km. The reference second, site and fourth height are unscored.

The filters cannot remove a better solution under this score. One pass with scatter above 2 km already contributes more than 1 km to the pooled RMS. Two centers more than 4 km apart force a pooled RMS above 1.41 km, even at their midpoint. Widening the second filter to 6 km admits other minutes and addresses, with a best competing RMS of 2.50 km. These statements concern the measured arcs, spanning tracks, the specified interpolation model and integer-second grid. They do not establish exact continuous-time recovery under arbitrary sensor or pressure errors.

## Why the extra pass matters

The first three ground tracks run roughly 291° while the fourth runs about 100°. Moving the unknown observer along the first three tracks can compensate for shifting the clock. Dropping C while keeping the same screens leaves 20 possible minutes. The best RMS values for 18:56 and 18:57 are 0.547 and 0.561 km. A common 350 m correction to reported height even moves the three-pass optimum to 18:53. With C both height conventions recover 18:56 and the same scored aircraft and levels. The published solution applies no station-specific height correction. The rectangular track coverage avoids encoding the site as a circle center.

## Shortcut controls

Run `python authoring/controls.py prompt /tmp/p.json` and `python authoring/controls.py tables /tmp/t.json`. Grade each with `VLE_PRED_FILE` set to its output and `VLE_LOG_DIR` to a temporary directory using `bash tests/test.sh`. Both baselines get the frame counts for free. The first uses the task text and a constant equal-level guess. The second also reads both tables and the accompanying text, picks frequent tracks in the busiest minute and the brightest star. Both score zero, including all five field checks. Even with the retained rounds known, guessing a uniformly shuffled B order has probability 1/18! if the images are unavailable. Neither baseline attempts to enumerate all possible shortcuts.
