# Data provenance and validation

## Source and license

*Pedestrians in Traffic* (2019), UCI Machine Learning Repository. [DOI 10.24432/C5189C](https://doi.org/10.24432/C5189C) · [dataset record](https://archive.ics.uci.edu/dataset/536/pedestrian+in+traffic+dataset) · [CSV](https://archive.ics.uci.edu/static/public/536/data.csv) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The authors of this task selected, transformed and rendered the observations and designed a new evaluation. The source provider does not endorse this task. The rendered video retains CC BY 4.0 attribution. Only anonymous geometric motion appears in the agent input. The original records contain no answers to these six questions.

## Task construction

The public table contains 4,759 samples from 45 pedestrian tracks. For each of eight nonoverlapping windows, we read 41 consecutive positions at 10 Hz. Column P identifies the target oid. Columns A–C identify other_oid entries in the same rows. The positions come from x/y or the matching entries in other_x/other_y. Some other participants recur across windows.

Every fourth observation is used, including both endpoints, giving eleven equally spaced snapshots over four seconds per scene. The input is an original visualization of measured positions with simulated sensors and missed observations. Each visible road user produces one range-free bearing at each of three simultaneous observation posts. All three use the same local map for that capture. The visualization omits participant locations, absolute orientation and timestamps. A different set of active posts may be used for each capture.

| Scene | P | Start (s) | A | B | C | Missing capture indices by participant |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| S01 | 19349 | 245.1 | 19348 | 18991 | 19339 | P 3,5,8 · A 2,4,7,10 · B 6,10 · C 2,6 |
| S02 | 50361 | 1979.8 | 47646 | 50364 | 50332 | P 3,5 · A 2,4,6,8 · B 3,5,7 · C 4,9 |
| S03 | 48568 | 678.0 | 48572 | 48566 | 47646 | P 2,9 · A 4,10 · B 4,8,10 · C 3 |
| S04 | 40211 | 1275.6 | 38509 | 40219 | 40221 | P 2,4,8,10 · A 5,7,9 · B 8 · C 3,7,9 |
| S05 | 49953 | 1686.0 | 47646 | 49919 | 49950 | P 4,6,8 · A 6,8 · B 5,7 · C 5,7,9 |
| S06 | 19348 | 236.6 | 19340 | 19304 | 19349 | P 2,8,10 · A 2,4,7,9 · B 3,5,7 · C 3,6,8 |
| S07 | 48887 | 918.3 | 47646 | 48897 | 48896 | P 5 · A 3,5,10 · B 2,10 · C 6 |
| S08 | 50943 | 2344.9 | 50945 | 50952 | 47646 | P 2 · A 4,6 · B 3,5,8 · C 2,4,10 |

Indices in the table are chronological and one-based. Each scene is centered on the bounding box of its four tracks using the complete 41-sample window. The largest extent scales uniformly to 850 on a square of side 1,000. The vertical axis is reflected for screen coordinates. Each local view has a quarter-turn rotation about that center. Chronological order maps to displayed IDs via 01 followed by a NumPy default_rng(661 + scene_number) permutation of 02–11, with scene numbers from 1 to 8.

Post locations are selected from 24 positions to give well-separated bearings and unambiguous correspondence between panels. Each post points toward the center. The dial multiplies the signed offset from this direction by three before rendering. The smallest separation between bearings within a dial before magnification is 1.1997°, or 3.5991° on the display. Observed angular errors after decoding and undoing magnification were below 0.0155°.

## Ground truth and uniqueness

The source clock determines chronology. The local horizontal order in the first capture determines participant labels. Source positions and visibility determine the answers about path, encounter, precedence and reacquisition. The final local orientation gives exit order. Reference answers are computed before rendering.

For the measured tracks, the correct triplets of bearing lines intersect to numerical precision. The residual is the square root of the sum of squared perpendicular distances from the best-fitting point to the three lines. All 272 true triplets have residuals below 6 × 10⁻¹³ in map units. The minimum singular value of the three stacked unit normals is above 0.53. All 2,814 triplets mixing different road users have residuals above 4 units. For the actual encoded video, the largest selected triplet residual is below 0.144 units and the smallest unselected residual is above 6.48 units. With at most four groups per capture, even one such mixed triplet exceeds the total squared residual of the correct grouping.

An independent search uses exact integers for all original decimal positions. Doubling centered coordinates and then velocities clears denominators. From each admissible prefix it considers every unused snapshot, quarter-turn and injective assignment of detections to identities. Cost increments are nonnegative. An accumulated cost above 122% of the reference cost therefore excludes every continuation in that branch. Across the eight scenes the search checked 316,200 admissible extensions and pruned 315,539 prefixes by that bound. Each scene had precisely one complete solution within the bound, agreeing with the original chronology, relative orientations and labels. An independent pixel-only search also returned one solution per scene within 122% of its decoded optimum.

## Encoded-video controls and limitations

Of 88 snapshots, 31 show four participants, 34 show three and 23 show two. The pixel-only solution recovered the correct identities for all 272 detections. Maximum position error was below 0.117 on the 1,000-unit square. Each of the four possible offsets within the display hold recovered all 48 fields. Independent uniform tangential perturbations at the midpoint of every decoded stroke, at radius 278 pixels, also preserved all 48 fields in 25 trials at ±0.5 pixel and 25 at ±1 pixel. These fixed-seed tests measure sensitivity to angular measurement errors.

Using only two stations, the number of captures with multiple feasible assignments within the map was 78 of 88 for triangle and square, 80 for triangle and diamond and 84 for square and diamond. Simply sorting by bearing recovered all groups in 26 captures. Reversing the second, third or both sorted orders gave 7, 10 and 12 correct captures.

Even with both true endpoint IDs, each of five shortcuts recovered zero complete chronologies in eight trials. Nearest-neighbor chains and shortest open Hamiltonian paths used either centroid distance or bidirectional Chamfer distance over all four rotations. A fifth baseline greedily chose the next capture, orientation and identity assignment by immediate motion cost. These results describe the selected scenes. The observation masks and station positions were chosen deliberately to test ambiguity while retaining clear margins. The task does not estimate performance on arbitrary traffic data.

The silent AVC video traffic.mp4 has 352 frames at 1792 × 1792 and 10 fps, lasting 35.2 seconds. Each snapshot is held for four frames. SHA-256 is `32a16d511619c2d9de73c6f423460d5ea703d59cca042538296b541a4e3b15dc`.
