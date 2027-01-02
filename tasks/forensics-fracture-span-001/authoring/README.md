# Recover a support vector across a fractured sculpture with two unknown orientations

[PR #280](https://github.com/vision-last-exam/vision-last-exam/pull/280) gives pottery contacts and asks for rotations and bearings. Here the contacts themselves are unknown, each fragment has a different three-dimensional frame, and the answer is a single vector between distant fragments. The data measure real broken surfaces.

[Evans et al.](https://doi.org/10.5281/zenodo.1297382), KJ-Forearm-Refit-Group.zip, CC BY 4.0. The archived registration of all fifteen fragments fixes the local frames, box centres and target vector. The reference describes that registration, with its measurement errors. It does not infer a fracture history.

Match complementary fracture relief on opposite surfaces and let local height profiles vote for full rotations where the direction readings are missing. A locally stronger join drives more than 2,300 samples into the neighbouring fragment, so check the assembled volumes before extending the route to the second endpoint. Composing the accepted joins gives a span error of 1.07 units, and the next ranked endpoint fit misses by 3.16. The sum of the six measured endpoint shifts rounds up to a 5-unit tolerance.

## Reproduce the measurement

Run `python3 authoring/recompute.py KJ_FOLDER` at the task root on the extracted scan directory. For each labelled vertex set in map.json, order its principal axes by decreasing variance. Orient by the sign of the third central moment and restore positive handedness on the last axis. Centre the vertices at the local bounding-box midpoint. Bin the measured extrema with pitch 0.5 and depth step 0.005. Withhold the orientation records for M and N. Project the original z axis into each remaining local frame and round each component to the nearest 0.05. The script checks all 90 depth images and all thirteen direction readings, then expresses the difference of the two box centres in M's axes. The instrument archive supplies the common frame independently of the solution.

The vector is [−120.27188, 285.55618, 138.03512] in scan units. Its length is 339.21. A component of the recorded direction can be off by 0.025. At the correct length and axial component, the transverse radius is 333.90. A uniform azimuth guess then has hit probability 2 asin(5 / (2 × 333.90)) / π, about 0.48%. This calculation describes that guessing strategy only.

## Why five scan units?

Run `python3 authoring/calibrate.py KJ_FOLDER` from the task root. The target is the registration in the archive. The following measurements describe this assembly and its supplied depth maps. They cannot establish the scanner's absolute accuracy or a confidence interval for other scans.

**Scan and binning.** A recorded extremum is quantised by at most 0.25 on each image axis and 0.0025 in depth, or 0.354 in Euclidean distance. Occlusion, incomplete contact and surface relief can have larger effects. To measure how the two sampled surfaces agree, keep the archived poses, find each child's nearest parent point within one unit and require a normal dot product below −0.84. The table reports absolute point-to-plane gaps along the parent normal. These gaps include sampling and physical mismatch.

**Registration.** Replay the image proposals before opening the archived scans. Start with the archived chain and replace one relative transform at a time with its fitted transform, starting at M. Keep the remaining joints in their archived relative poses. Each step moves A by the combined effect of translation and rotation about that joint, including the remaining lever arm. The last column gives the length of that step in M's frame.

| Join | Matched samples | Median gap | 90th percentile gap | Rotation error (°) | Shift of A |
|---|---:|---:|---:|---:|---:|
| M–N | 5,498 | 0.1579 | 0.3157 | 0.039 | 0.40549 |
| N–I | 2,792 | 0.1600 | 0.3223 | 0.162 | 0.93135 |
| I–H | 2,278 | 0.1245 | 0.3038 | 0.174 | 0.64409 |
| H–L | 3,128 | 0.2080 | 0.3512 | 0.151 | 0.44679 |
| L–K | 586 | 0.1641 | 0.2870 | 0.453 | 0.57257 |
| K–A | 167 | 0.2726 | 0.4814 | 2.205 | 1.33728 |

The six shift lengths sum to 4.337568 before rounding. By the triangle inequality this bounds the observed endpoint error without relying on cancellation. The actual error is 1.06958. The fits already use the binned scans, so adding the point gaps again would count their effects twice. Allowing another √3 × 0.000005 for rounding the reference and rounding the sum up to a whole scan unit gives **5**.

**Sensitivity.** Keep the original local frames, box centres, join choices and starting poses fixed. Refit all six contacts using the surfaces alone. The unchanged inputs give an error of 0.54. Shifting the grid by ±0.125 per axis, reversing signs on neighbouring fragments and restoring the offsets on decoding, gives errors of 0.37–2.04 over eight sign combinations. Omitting each vertex-index residue modulo ten in turn gives 0.64–3.07 over ten refits. Removing half the vertices is more disruptive. Keeping even or odd indices gives errors of 12.57 and 4.79 respectively. These checks measure local sensitivity conditional on the chosen joins. The task supplies depth maps from the complete vertex sets.

**Regression.** Run `python3 authoring/test_tolerance.py`. The registered vertex-centroid vector [−118.10430, 291.81385, 130.95304] misses by 9.696 units and now scores zero. The tests also cover the reconstructed vector, the inclusive Euclidean boundary, near misses and malformed JSON.

## How much does one local fit tell us?

Run `python3 authoring/check_overlap.py`. The local fit of LB scores 0.01671 after the collision discount. HI scores just 0.01472. LB has only 12 samples penetrating across its own interface at a margin of one unit. It puts 1,431 plus 902 samples inside the opposing volume at LI, and 1,583 plus 865 at HI. At a margin of two units the count at LI is still 2,050. Joining the groups at HI yields no such conflicts over five margins from 0.75 to 2. The test estimates occupied space with depth extrema. Cavities and sparse surface coverage can distort the inference for isolated samples.

## Reconstruction

Thirteen fragments have a common direction known up to rounding. A separate stage handles all 27 pairs involving at least one of the two remaining pieces. A local chart measures height in four concentric rings. For opposite surfaces, invert the relief and reverse the tangent orientation. The first angular harmonic sets a local orientation, while nearby Fourier components describe surface texture. Nearest-neighbour matches vote for a rotation and translation. Refine each promising contact in six dimensions by a robust point-to-plane fit and test the surrounding volumes for overlap.

The connected path runs through M, N, I, H, L, K and A. The last attachment uses the stated endpoint condition with a separate five-unit filter on estimated centroid distances. This search parameter is independent of the verifier radius. The span is [−121.06164, 284.86271, 138.23356], error 1.07. Placements outside that path can be wrong. The authors had access to the archived registration while developing the reconstruction.

Run `python3 authoring/controls.py` to replay 2,088 proposals. The solution recomputes them from the supplied images. The first 216 have no direction constraints, followed by three groups of 624 for spacings 2.05, 1.90 and 2.20. Five pairwise spanning trees miss by 256 to 277 units. Whole-group checks with the endpoint constraint succeed for all five penalty weights and four of seven collision cutoffs. The three strictest cutoffs leave no endpoint satisfying the filter. Retaining one or two proposals per pair misses by 143.25 and 67.44 units. Four, six and eight recover the span.

Using one spacing gives errors of 3.16, no admissible endpoint, and 28.80 in the order above. All three pairs of spacings succeed. Combining all spacings and varying the free registration profile radius from 5.5 to 6.5 or sampling from 1.5 to 1.7 also succeeds in five settings. To rerun a complete search use `python3 authoring/controls.py full`. For the unconstrained step the number of local maxima can change as sampling changes.

## Does the support depend on an incorrect branch?

Run `python3 authoring/check_span.py KJ_FOLDER` from the task root. It replays the recorded proposals and compares the recovered pose of every piece with the original registered vertices. The largest origin error on the seven-piece path is 1.07 units. Pieces E, F and G are misplaced by 93, 232 and 121 units respectively. None lies on this path. Only the span of the two specified origins is recovered to the stated precision. Using the exact vertex centroids in place of the box centres changes the vector by 9.70 units, outside the 5-unit tolerance. The two highest-ranked endpoint placements give errors of 1.07 and 3.16 units. The third misses by 28.80.

Run `python3 authoring/drop_branches.py` to exclude every subset of E, F and G from the same proposal list. The two endpoints and the 1.07-unit span error are unchanged in all eight settings. This is a post hoc sensitivity check. The public solution receives all fifteen pieces and no list of outliers.

## Offline inspection

From the task root, run `python3 authoring/inspect_overlap.py > review.svg` and open the SVG in a browser. The two panels show L and I under the LB and HI hypotheses. Red marks samples lying inside the other piece on all three depth axes. Both panels show subsampled surfaces, and the counts use the full set of tested samples.

## Frontier model self-evaluation

4 of 4 completed attempts passed. Each Codex session received only the instructions and assets in its own network-denied workspace. Python code execution was enabled and web search was disabled by instruction (`web_search = 0`). The models belong to the same family. One earlier session ended without submitting an answer and is excluded. Each resumed session counts as one attempt.

- GPT-6 Astra, run 1, reward 1. Euclidean error 0.60 scan units. Reconstructed surfaces and registered the M–N–I–H–L–K–A chain. Interface point-to-plane RMS values ranged from 0.103 to 0.165 scan units. Denser registration changed the span by 0.175 units. Checks on sampled nonadjacent pieces revealed no internal penetration.
- GPT-6.2 Astra, run 1, reward 1. Euclidean error 0.89 scan units. Recovered the M–N–I–H–L–K–A route from surface and fracture-edge fits. Median point-to-plane errors were 0.06 to 0.08 units at the six interfaces. A check through J gave 0.08 units of closure error and 0.17° of rotation error. Forward and reverse registration differed by 0.26 units in span. Small physical gaps may still bias the estimate.
- GPT-6 Astra, run 2, reward 1. Euclidean error 0.49 scan units. Surface registration recovered the same path. An independent J–N fit closed the side loop within 0.463 scan units and 0.27°. The J–M interface contained over 15,000 sampled points. A collision check rejected an unrelated placement of D.
- GPT-6.2 Astra, run 2, reward 1. Euclidean error 0.84 scan units. Recovered both unmeasured orientations and cross-checked their registration via a loop through J. Joint surface fits gave median point-to-plane errors of 0.03 to 0.05 units. Changing the direction-prior weight moved the span by at most 0.54 units.

All four archived submissions also pass the revised 5-unit rule. The sessions used the original 12-unit instruction. These are rescored answers from the same four runs.

| Model and run | Error | Active seconds | Task turns | Tool calls | Uncached input | Cached input | Output tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| GPT-6 Astra 1 | 0.60 | 1,035.4 | 2 | 65 | 77,719 | 3,531,070 | 35,389 |
| GPT-6.2 Astra 1 | 0.89 | 484.0 | 2 | 38 | 68,344 | 1,630,944 | 17,139 |
| GPT-6 Astra 2 | 0.49 | 1,144.1 | 1 | 96 | 86,196 | 5,109,475 | 37,518 |
| GPT-6.2 Astra 2 | 0.84 | 651.5 | 1 | 41 | 69,866 | 1,943,496 | 22,573 |

Task turns count starts in the session logs. Both first runs resumed after a pause without answer feedback. Active seconds sum the start-to-stop intervals, including tool waits and excluding the pause. Tool calls count top-level calls, including coordination (2, 0, 6 and 1 respectively). Input counts include repeated context, with cache hits shown separately. Token counts come from each session's final usage record.

All four runs recovered the same six joins with errors from 0.49 to 0.89 scan units on the final vector. This consistency carries a saturation risk. The geometric difficulty lies in finding the joins themselves and recovering the full rotation of the starting piece. Five pairwise spanning trees give errors exceeding 256 units, and an apparently stronger local join makes two neighbouring volumes overlap. The full solution checks groups of fragments. It still misplaces three pieces outside the support path.
