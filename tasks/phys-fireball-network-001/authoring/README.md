# Locate the third station when two cameras have lost their pointing

[PR #186](https://github.com/vision-last-exam/vision-last-exam/pull/186) registers dense stellar fields. Here a locally better star match implies a fireball that the known stations could not both have seen in the measured directions. The requested position depends on resolving this ambiguity.

[Dijkema et al.](https://doi.org/10.5281/zenodo.7904716) provide the Global Meteor Network records. Camera positions come from station header fields and a rigid coordinate change. The camera operators’ manually picked fireball positions and fitted trajectory are excluded from the target and solver.

B and C give a dense relative stellar registration. A and C share only a sliver of sky. Try pairs of stars from that overlap to orient both uncalibrated cameras. Reject a rotation if simultaneous lines of sight from A and B diverge in front of the lenses or fail to meet in a plane through the baseline. Each camera's peak and peak-index planes describe the moving head, which must be distinguished from its trail. Triangulate successive head positions, then estimate the origin that fits the C bearings.

## Source verification

Place the three FF files and the three ECSV files listed at the top of recompute.py in one directory. Run `python3 authoring/recompute.py DIRECTORY hygdata_v41.csv` with Python, NumPy, SciPy, OpenCV and pyerfa. The second argument is the unmodified [HYG v4.1 catalogue](https://github.com/astronexus/HYG-Database/tree/main/hyg/CURRENT) by Astronexus, SHA-256 d9f69fd86bbf90a4e4d52b4c5c53eacfa6dfc0bfdef85bfd94f095e0bebe4ebd. No catalogue rows are distributed here.

The script checks all three original FITS hashes and the nine exported arrays. The FF maximum, maximum-frame and average planes are consecutive native sensor products. None of the arrays are rendered trajectories. Times refer to the shared minute, with starts taken from file names. Read only the ECSV comment headers. Convert station latitude, longitude and elevation to Earth-centred Cartesian positions on the WGS84 ellipsoid, subtract station A and rotate into an arbitrary common frame. The reference position is the result for C in kilometres. Small height datum differences are immaterial here.

The alignment uses a fixed instant for the short records, an Earth rotation approximation and the HYG directions for matching stellar peaks. Initial rotation and approximate lens seeds came from matching angular triangles of bright points, followed by nearest-neighbour refinement. Seeds only initialize the author calibration. The fitted model permits separate principal points, shear, vertical scale and radial distortion. The full procedure uses 469, 447 and 633 accepted stars. It neglects detailed proper motion, local refraction and timing differences between the average planes. The rotations of B and C are withheld. Both sets of intrinsic coefficients are released.


## Which rotation actually fits the flight?

The B to C registration uses 192 directions. For A and C, try both orderings of two bright detections with similar separation. From each pair construct a rotation and infer the associated pointing at B. Take the median absolute component of B's viewing ray normal to the plane of the baseline and A ray. Penalize intersections behind either camera by the fraction of such observations.

In the default test, 13,300 rotations yield a best cost of 0.00357 and a next cost of 0.01145. Of the best 200 proposals, ranking by apparent A to C star count alone gives 11 close pairs and a pointing error of 86 degrees. Six pairs support the solution consistent with the actual flight. The star associations are recovered from the images. No matching stars or coordinates are supplied. The resulting B and C pointing errors against independent catalogue registration are 0.022 and 0.046 degrees. The catalogue check uses the same images.

Changing the initial list size across 36, 42, 52, 62 and 74 and the chord-distance gate across 0.0013, 0.0018 and 0.0025 retains the same six points in all 15 settings. Position error was 3.62 km even before the last rotation refinement. Once the rotations are known, each simultaneous sighting alone constrains C to a line. Several bearings at different points of the flight are needed to recover range.

The earlier local version supplied B's rotation. Two agents solved that version with errors of 1.76 and 2.71 km. It used the same physical event and 8 km tolerance. Only this version is proposed. Earlier trials are excluded below. Initial feasibility work also used manually measured track coordinates from the original data. Those coordinates are absent from the reconstruction and grading.

The A to C separation is about 243 km. A few pixels of angular disagreement at a range of hundreds of kilometres, across a span of roughly eight degrees in C, can imply several kilometres of depth error. The 8 km allowance is approximately 3.3 percent of that baseline and reflects these effects. A uniform guess in a ball of radius 300 km about A has probability (8/300)^3 of passing. Even with a known radial distance of 243 km, a uniform direction has a chance below 0.03 percent. Actual guesses need not follow these priors.

## Development controls

The public reconstruction misses by 3.64 km. In controls.json, levels are brightness thresholds with columns for quantiles 0.40, 0.50, 0.65, 0.75 and 0.85 along the direction of travel. Of 30 combinations, 29 pass. The one miss is a trailing quantile on very bright pixels. The solver uses an overlapping interval chosen during development. Time offset tests applied a station-specific independent Gaussian offset with standard deviation 0.01, 0.04 or 0.08 seconds to the retained tracks after estimating the rotations. All 100 runs per setting passed. These tests retain the same images and star matches. The star folds report median and 95th-percentile chord deviations times 900 on held-out points, conditional on the initial identifications. A general polynomial fit was much less stable at the edge of C. The calibration model was selected during development and has not been tested on other re-entries.

## Frontier model self-evaluation

Separate Codex sessions received only the task instructions and assets. Each had a network-denied shell with Python, OpenCV, NumPy, SciPy and FFmpeg. Web search was disabled by instruction (web_search = 0). All attempts were graded after submission. Both models belong to the same family.

- GPT-6 Astra, run 1, reward 1. Matched 175 B–C stars and used simultaneous flight geometry. Median stellar residual was 0.00050 radians. Head and trajectory variants agreed within about 3 km.
- GPT-6.2 Astra, run 1, reward 1. Matched 173 B–C stars and six A–C stars. Triangulated the flight from A and B and fit the third origin. Shifting the interval start across 6.3 to 7.5 seconds changed the position by less than 0.8 km.
- GPT-6 Astra, run 2, reward 0. Matched 130 B–C star pairs and jointly fit synchronized fireball rays. Reported a geometric residual near 0.29 pixels and about 8 km variation between time windows.
- GPT-6.2 Astra, run 2, reward 1. Calibrated rotations with 5 A–C and 71 B–C stars and triangulated the fireball. Restricting the shared interval shifted the estimate by 3.1 km.
