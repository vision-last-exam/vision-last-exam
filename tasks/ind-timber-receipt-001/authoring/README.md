# Locate a single timber receipt on both faces of a wood stack

[The parking corridor task](https://github.com/vision-last-exam/vision-last-exam/pull/597) uses a stereo drive to estimate free space. Here each observation is a measured end face. Identifying the short lot requires reasoning about the continuation of wood through an opaque pile. The near tag and the far location describe both ends of one log.

[Stack-LAUT](https://doi.org/10.5281/zenodo.14609648) supplies a terrestrial laser survey, a paint-to-mill key and an independent sawmill ledger. The 24 tagged logs comprise every mapped log in the first stack. Anonymous guide points on the near cuts were read from the colour survey. The mill record determines lot membership by the Ln column.

The two cut surfaces of one trunk are separated by metres of unobserved wood. Fit local planes to the two range images to find cut faces. Their slopes indicate plausible directions through the pile. Check candidate continuations against transverse displacement, taper and the other logs competing for each far face. Inclination matters when converting a depth difference into a length. The longest member of the short lot is much closer in length to the longer stock than to the other three.

## Independent record

Use the first stack in the marked RIEGL archive. Extract stack_1_num.las. Run `python3 authoring/recompute.py stack_1_num.las "Mapping marked logs mill measurement number.zip" "Mill measurements.zip"` with Python 3.11+, laspy, NumPy, OpenCV and SciPy. The script verifies the scan hash, renders the two depth rasters from the original measurements, checks the tag table and reads the two original ledger files. Each occupied cell uses the smallest y for y < 5.5 m or largest y for y > 5.5 m. The grid starts at x = −15.8 m and z = 2 m. The colour preview used to transcribe the paint guides starts at x = −16 m and z = 2.25 m at 80 pixels/m. Original numbering is confined to authoring.

The four tagged logs with Ln = 400 cm are paint numbers 8, 17, 18 and 19. Lg is 445, 405, 405 and 408 cm respectively. The survey and mill lengths differ systematically. No equality of raw survey length and mill length is assumed. A separate geometry check uses the painted positions on both ends to associate fitted centres. Window widths of 5, 7 and 9 pixels each put the boundary between about 4620 and 4667 mm. This is a consistency check on the separation of the two groups. The paint transcriptions and face detector are imperfect, particularly on irregular and partially occluded cuts.

## Why withhold rear guides?

Releasing the marked subset at both ends allowed a squared-distance assignment to recover the four tags directly. The far side now contains all measured returns with no colours, labels or list of selected faces. The released tags were independently relabelled once and sorted by letter. Guessing a tag uniformly has at most a 1/24 chance even with a perfect rear point. The endpoint is an additional geometric constraint. One-sided size and position priors can narrow this considerably. Taking the four smallest apparent diameters finds three members. Taking the four rightmost also finds three. The central exception is paint 8. Paint 20 looks short if matched to a smaller, recessed neighbour. The surface fit at its own far end instead yields approximately 4740 mm.

## Controls and limitations

The reference is a development fit on this stack. It has access to both depth images and the near guides at run time. It uses two approximate length modes for this stack, the typical lateral tilt, face slopes and a soft diameter constraint. The identification of the short lot survives dropping the length modes. Using the near slopes to predict positions of cuts on the far surface can also succeed after segmenting that surface. The 24 individual predicted associations need not all be correct. In the reference run two associations differ from the paint-based check outside the short lot. No reward is assigned to intermediate matches.

In controls.json, 17 simple configurations failed to recover the original lot, including nearest-point, diameter, coordinate, depth and depth-mode rules. Several reuse the same statistic. All 12 segmentation settings gave the same lot under the default match weights. Varying the five weights gave 536 successes across 576 correlated settings. All 40 misses in the intermediate four-log set substituted paint 20 for 8, especially when the minimum disc radius filtered out the smaller rear cut. The settings were evaluated during development, with the key known. These are sensitivity tests on a single stack. They do not measure generalization to other stacks.

## Checking the endpoint

The tag is V. The far centre (1387, 676) is obtained by looking up paint 8, using its approximate location solely to select a fitted cut face in the calibrated scanner data. The centre is the centroid of its fitted support, rounded to the nearest pixel. The three window widths agreed at integer precision. The 20 pixel tolerance is below half the measured cut radius of about 44 pixels. The two other nearby fits at (1305, 644) and (1487, 666) lie outside it. Look at authoring/paint.jpg, arranged in numerical order with the near cut on the left and the rear cut reflected for readability on the right. The original labels are withheld from the solver. A trial on the retired version placed this member around 4469 mm, inconsistent with the mill length plus the observed survey allowance. A second trial considered 4549 mm and 4620 mm, both of which previously earned credit.

For the current joint output, rank-detail.json reports 12 segmentation choices with 24 direct assignment settings per choice. No direct setting recovered both the fourth tag and the correct endpoint. These are overlapping controls, including ties and monotone transformations. With paint correspondences withheld from the solver, the full method passed 12/12. With paint as an external check, the next measured cut was M at 4667.4 mm, a gap of 47.6 mm.

The weight perturbation experiment gave 536 of 576 passes on the combined tag and endpoint. The public solver forms a soft assignment with rejection. For a rejected cut it takes the locally best candidate, which can reuse a face claimed by another track. That fallback is active for the target. Enforcing a single hard assignment over the whole pile under an approximate non-intersection penalty can reject this match. The fitted slopes are imperfect proxies for the internal trunk axes. The evidence is the independent marked scan and agreement of the local solution under perturbations. Global uniqueness under an idealized packing model has not been established.

## A plausible wrong endpoint

Both repeat trials located the same neighbouring far cut, at (1306,645) and (1305,643). Their common estimate of 4549 mm falls inside the admissible survey interval. Run `python3 authoring/check_rival.py V` to compare possible mates of V without any painted far locations or lengths from the answer key. This check was designed in response to the submission. It is conditional on the near tag. It cannot determine the winning tag on its own.

For each fixed continuation inside the 4530 to 4690 mm interval, fit the neighbouring ends under one-to-one assignment, penalizing nonparallel cuts, diameter change, displacement away from the median normal direction and intersections with the proposed continuation. The default comparison of six neighbours puts the true endpoint first of fourteen at 21.98, followed by (1470,731) at 27.48. The blind alternative is third at 31.72. It takes a face that fits the near log around (1515,676) and forces that neighbour further west. All 324 combinations of twelve detectors, three neighbour counts, three displacement scales and three slope scales rank (1387,676) first. These checks on a single stack are correlated. The simplified model allows unmatched neighbours, and only checks intersections with the target.

The retired lot-only prototype mistakenly transposed the guide points for 20 and 22 and used painted lettering in place of 23. None belonged to the short lot. The two earlier trial scores are excluded. For this version all 48 painted ends were inspected again and the letters randomized anew.

## Frontier model self-evaluation

Separate Codex sessions received only the task instructions and assets. Each had a network-denied shell with Python, OpenCV, NumPy, SciPy and FFmpeg. Web search was disabled by instruction (web_search = 0). All attempts were graded after submission. Both models belong to the same family.

- GPT-6 Astra, run 1, reward 1. Segmented cuts, fitted planes and checked bark-surface correspondence. Estimated 4619.83 mm. The solver noted uncertainty over the complete ranking of the 24 logs.
- GPT-6.2 Astra, run 1, reward 1. Position, radius and bark direction gave 4.620 m and a 48 mm gap to fifth place. A nearby oblique cut aligned with the bark but measured 4.476 m, below the receipt range.
- GPT-6 Astra, run 2, reward 0. Plane segmentation and end matching selected V, but estimated 4549 mm. Ellipse and centroid differed by only 0.96 pixels for that other face. The correspondence was the key uncertainty.
- GPT-6.2 Astra, run 2, reward 0. Estimated a length of 4549 mm for V, 99 mm above the mill gross length. Three other short logs measured 4153, 4196 and 4249 mm. The next tagged match was about 4667 mm. Selected the same wrong far cut as the other repeat after considering bark and neighbours.
