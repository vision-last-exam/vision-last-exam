## What fixes the labels

The target is a historical correspondence, not the output of a sound model. The [observatory release](https://doi.org/10.5281/zenodo.15868512) preserves the UTC event identity independently in its astrometric table, camera files and infrasound data. See [Silber et al. (2025)](https://doi.org/10.3390/data10090138). Use every 2006 event having one listed arrival and every camera used for its astrometric solution (column AF, as opposed to all cameras that recorded anything). This gives 17 images. All 17 are used, including clipped and low-contrast detections. The other four events in 2006 have multiple arrivals.

| Signal | UTC | Images | Measured back azimuth | Recovered | Approximate source range |
|---|---|---|---:|---:|---:|
| A | 2006-11-01 06:46:12 | 01, 02, 11, 12 | 275.27° | 274° | 176 km |
| B | 2006-11-04 03:29:30 | 08, 13 | 293.10° | 293° | 112 km |
| C | 2006-04-19 04:21:28 | 07, 14 | 319.92° | 321° | 113 km |
| D | 2006-11-21 10:45:46 | 03, 09, 16 | 133.50° | 134° | 151 km |
| E | 2006-08-13 09:42:27 | 04, 05, 06 | 147.00° | 147° | 169 km |
| F | 2006-04-19 07:05:57 | 10, 15, 17 | 144.46° | 146° | 89 km |

The recovered angles and ranges are diagnostics. The two output strings are **AADEEECBDFAABCFDF** for event and **24152141325145124** for camera site. Acquisition filenames give the observing stations, which are checked against the positions in the archived observation files. The UTC check matches camera records within three seconds and reads the original entire pressure excerpts by their absolute sample times. The second ELFO channel in one recording contains a gap outside the excerpt. Appending segments without their time codes would shift this channel.

## Working from the anonymized record

**Optical measurements.** Subtract a Gaussian blur with a radius of about six pixels to see local contrast. Use the original to distinguish a bright moving source from a fixed obstruction. For instance, station 1 shows a pole-like bright line in its upper left in multiple exposures. The S08 meteor is the second line below this obstruction. S02 has a truncated streak at the bottom, close to column 397. S03, S09 and S16 show tails running into saturated flares. The faint, isolated streak in the lower left of S03 is an alternative, but it looks in the wrong direction to join the other two.

Read one representative point near the flare or in the main trail. In image order, the worked visual measurements (x,y) are

    01–05  (532,234) (398,474) (499,244) (98,119)  (208,416)
    06–10  (541,240) (486,368) (116,161) (404,421) (283,379)
    11–15  (120,389) (141,72)  (436,436) (143,367) (446,211)
    16–17  (216,392) (148,327)

Also consider S03 (145,357), S07 (145,453), S16 (276,315) and S13 (442,204). Each point is a visual reading from the challenge images. The program starts with these readings, not an automatic trail detector. It has neither the event partition nor the UTC times. Interpolate the four surrounding calibration vectors and normalize. The calibration in the builder uses the radial and directional terms of the all-sky camera model, cf. [Tian et al.](https://doi.org/10.1088/1538-3873/ac5316). For 14 images the detection records have angles for comparison. The largest angular difference at those recorded points is 1.73°. S04–S06 use an earlier format without usable angles.

**Recovering the cameras.** Compare the 336 calibrated direction vectors of each exposure to every other exposure. Euclidean distance on the concatenated arrays and complete linkage give within-group diameters below 0.44 up to the first six groups. The next merge would cost 2.04. The groups in order of first exposure are

    01,16    02,07,13,17    03,06,08,12,15    04,11,14    05,10    09

These are candidate calibration groups, not known site labels. On the large jump alone it is unsafe to force exactly five groups. In particular the next merge would put S09 with S05 and S10. Instead, enumerate all 15 ways of combining two groups and all 120 assignments to the five site coordinates. A camera can change calibration. S01, S05, S10 and S16 have to be brought together by the geometry of the network. The obstruction shared by the five images in the third group is a useful independent visual check.

**Sound.** Work in kilometres east and north of the first sensor. If b is the horizontal unit vector pointing towards the source and v the apparent horizontal speed, the lag at j relative to i is b·(sᵢ − sⱼ)/v. Evaluate this over all six baselines at once. Use the peak of their average normalized cross-correlation over bearing and speed. Search 0.35–0.58 km/s to focus on oblique arrivals. Compare the 0.5–4, 1–8 and 2–12 Hz bands and keep the most coherent peak. No single band gives all six bearings here. In F the low band picks up a competing arrival around 235°. The higher band gives 146° with a trace speed of 0.418 km/s. E also arrives from the southeast, but after nearly twice the delay.

**Joint fit.** Enumerate candidate groups of rays with no repeated camera station. For each array record find a representative source in three dimensions. Fit perpendicular distances to the sight lines, angular error against the pressure bearing, error against 0.31 km/s times the approximate delay and a broad 84 km altitude prior. Use scales of 4 km, 7°, 10% and 22 km respectively. These are fitting scales for an extended flight, not grading tolerances. Linearize the slant distance about the current estimate, repeat five times, and use the actual angles and distances in the final cost. Retain one choice of points per group and discard implausible groups scoring above 160. Find the minimum total cost covering every image exactly once and every array event once. This compares six linked observations without assuming the view count per event.

For each candidate site map, first sum the lowest group cost for each event without requiring full coverage. This is a lower bound, so a map whose lower bound exceeds both best available complete fits need not be optimized. The best cost is 14.84. The best different site assignment has cost 89.67 and assigns S05 and S10 to site 4 instead of 2. Both scores are below 160, so the individual group cost cutoff cannot hide a better complete fit. These comparisons apply within the six calibration groups. They are not a proof over every arbitrary reassignment of a single image.

The nearest competing partition with different event labels is 15.41 and exchanges D and E. The optical bearings there alone are both about 143°. The group containing station 3 is the nearer group at about 151 km, consistent with the shorter delay of D. Dropping the azimuth evidence or dropping the travel times gives a wrong association. This is evidence for a preferred match, not a claim that acoustic propagation is deterministic.

Conditional on the recovered site associations, vary azimuth scale, distance scale, spatial scale and mean path speed over the 54 combinations in `audit.py`. The same event association wins each time. In further runs perturb the visual points and also add independent two-degree standard-deviation noise to the recovered bearings. The original assignment wins 80/80, 78/80, 69/80 and 47/80 at 1, 2, 4 and 8 pixel standard deviations respectively. The D/E swap accounts for both losses at 2 pixels. The supplied data and the measurements above are unperturbed. These sensitivity checks are in-sample and cannot estimate generalization accuracy.

## Reproduce

Place tables.zip and the original camera, plate, detection, array and site files listed in `authoring/members.json` under SOURCE, flattening paths. Also include the 2006 *-obs.dat files for station positions. Use Python 3.11 with NumPy, SciPy and Pillow.

    python authoring/build.py SOURCE rebuilt
    python authoring/confirm.py SOURCE
    python authoring/audit.py environment/assets
    python solution/infer.py environment/assets
