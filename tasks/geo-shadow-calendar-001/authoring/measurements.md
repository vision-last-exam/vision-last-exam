# Husum two-view check

This is an independent image-measurement estimate. A separate Codex assistant measured the two pilot PNGs and used the prompt, without reading the answer, camera metadata, source timestamps or trial results for this image pair. This is a replay of fixed visual annotations. In earlier work the analyst had seen other images of the same square and the reference A. No images need to be fetched.

## Reproduction

Run in the directory containing this file. Python 3.13.5, NumPy 2.3.2 and SciPy 1.16.1 were used.

```sh
python3.13 -B ../solution/recover.py
python3.13 -B sensitivity.py 500
```

The second script writes or replaces `sensitivity.csv`. The frozen console results are in [nominal.txt](nominal.txt) and [sensitivity.txt](sensitivity.txt). The four 500-draw experiments use seed 254. Coordinates refer to the supplied PNG sizes, with a zero-based origin at the top left, x increasing right and y down. The geometry scripts replay manual annotations. The [wrapper](../solution/solve.sh) separately reads a patch of B to choose a season.

## Measurements

The two views share a lamp row and the fountain's low stone apron. The apron projects out from the base at several locations. The candidates below are matched by their order around the fountain, their offset from the grate, and their position relative to the lamp row. Slight paving height differences, the exact position of the lamp centers in A and rounded raster coordinates matter. The points are not surveyed landmarks.

| Point | Scene feature | A, 1440 × 960 | B, 2816 × 1584 |
|---|---|---|---|
| G1 | Lamp 1 foot, adjacent to black bin | 1271,799 | 1246,588 |
| G2 | Lamp 2 foot | 1408,817 | 1584,698 |
| G3 | Light circular manhole near the fountain | 765,884 | 1484,1208 |
| G4 | Left corner of apron facing A | 615,858 | 1160,1190 |
| G5 | Right corner of same apron | 818,858 | 1374,1106 |
| G6 | Leftmost apron end as seen in A | 429,839 | 762,1196 |
| G7 | Rightmost apron end as seen in A | 1005,839 | 1390,972 |

| Subject | Head top in A or cap center in B | Ground contact for B | Shadow tip in A or ellipse center in B |
|---|---|---|---|
| A, person at left | 201,749 | unused | 124,847 |
| A, backpack wearer | 1173,733 | unused | 1058,949 |
| B, lamp 1 | 1250,332 | 1246,588 | 926,550 |
| B, lamp 2 | 1594,411 | 1584,698 | 1224,652 |
| B, lamp 3 | 1986,516 | 1974,826 | 1580,772 |
| B, lamp 4 | 2442,638 | 2426,968 | 1992,908 |

## Geometry and interpretation

The fitted focal length ranges are 650–1550 pixels for A and 2400–12000 pixels for B. A's assumed horizon is between rows 670 and 770 with roll within 2 degrees. B's pitch is constrained to 8–35 degrees. Weights of 50, 100, 80 and 70 on lamp spacing, height, shadow vector and vertical alignment are heuristics.

1. Assume approximately level pavement, square pixels, centered principal points, vertical poles of equal height, approximately equal pole spacing and no appreciable unmodeled lens distortion. Take B roll as zero for the central estimate. For each trial B focal length and pitch, intersect camera rays with the ground in units of camera height. Find the height of each lamp by vertically aligning its cap with its foot. Fit using pole alignment, height consistency, spacing and the agreement of the four ground shadow vectors divided by pole height. Solving all four gives local solar elevations of 35.6°, 36.1°, 36.5° and 36.7°. These estimates share calibration assumptions.
2. Fit A focal length, horizon and roll by back-projecting the seven ground controls and aligning the result to B up to an in-plane translation, rotation and uniform scale. The resulting camera bearings differ by 44.96°. Ground residuals are 0.012 to 0.082 lamp heights in the fitted solution. These are in-sample errors. The nearest apron stones project to nearly the same row in A, which makes the two lamp bases especially valuable for recovering depth.
3. Intersect the two image lines joining the top of each person's head to its shadow tip in A. Their vanishing point is approximately (3190,−3055). Transform the ray using the fitted A camera. Its elevation is 56.30°, compared to 55.13° from the prompt's July 2, 12:06 time and location. The angular residual is an independent check, not an optimization constraint. The true azimuth from the reference time gives the bearing of the A ground plane. Transfer that bearing to B using the fitted rotation.
4. The fitted B solar azimuth is 224.30° and elevation 36.24°. Convert the local solar vector into hour angle and declination. The script uses fractional-year harmonics for declination and equation of time on a generic non-leap year and reports fixed UTC+02 throughout. The two matches are **April 12 at 15:43** and **September 2 at 15:42**. The two dates correspond to nearly the same direction of sunlight. The numerical dates are estimates to a day or two even before camera-model uncertainty.
5. Holding B elevation at 36.24° while leaving the compass bearing free permits 09-22 13:16 at 180° or 08-15 16:33 at 240°. B's calibrated shadow angles alone do not fix compass north. The reference constrains that rotation. A guess from foliage or local solar noon is still possible.

## Seasonal comparison using the two inputs

The prompt dates A to July 2. Compare the crowns in these regions at the native image sizes before consulting the archive timestamp.

| Supplied view | Region in pixels | Visible evidence |
|---|---|---|
| A, July 2 | x 900–1200, y 580–750 | To the right of the church, the trees along the square have dense, fully leafed crowns. |
| B, unknown date | x 500–1090, y 0–250 | In front of the white storefront, leaves cover the outer branches and obscure much of the façade. Below the crowns, sunlight reaches the ground in scattered patches. |

Compare how much of the branches and background the foliage hides. Camera exposure, viewpoint and year differ, so matching absolute colors or individual trees would be unreliable. The extent of leaf cover in B looks close to the July reference. Of the two dates from the shadow fit, early September is more consistent with this observation than mid-April at the supplied latitude. This inference depends on typical seasonal growth. The images give no direct record of that year's spring leaf-out.

### What the reference code measures

The wrapper checks A's dimensions and reads one smaller patch inside the B region, columns 900–1069 and rows 20–159 inclusive. For each RGB pixel it computes `(2G − R − B) / max(R + G + B, 1)`. The median is **0.16129** on the release B.png and **0.15481** on the pilot decode. The wrapper selects the later date when the median exceeds 0.05. This threshold encodes a scene-specific judgment. A green patch alone cannot distinguish April from September, and neither August control tests spring conditions.

To reproduce the printed candidates and index, run the following from `authoring/` with the supplied PNGs in `/workspace`. It writes `answer.json` in that directory. Set `VLE_WORKSPACE_DIR` to a scratch directory containing copies of both PNGs to run elsewhere.

```sh
bash ../solution/solve.sh
```

## Uncertainty probes

These are marginal 5th and 95th percentiles of independent uniform perturbation experiments. They describe sensitivity to the indicated assumptions. They are not calibrated confidence bounds or accuracy relative to a known answer. Shared points G1 and G2 use the same disturbed B foot coordinates in the two computations. Each per-coordinate error is measured in original PNG pixels. Principal point (PP) offsets range independently over ±14,±10 px in A and ±70,±40 px in B.

| Perturbation | Spring dates | Late-summer dates | Late-summer time |
|---|---|---|---|
| ±1 px | Apr 9–15 | Aug 30–Sep 4 | 15:31–15:53 |
| ±2 px | Apr 7–18 | Aug 26–Sep 7 | 15:18–16:01 |
| PP only | Apr 11–13 | Sep 1–2 | 15:39–15:46 |
| ±2 px plus PP | Apr 7–18 | Aug 26–Sep 6 | 15:19–16:01 |

Changing one prior at a time gives the following stress checks.

| Change | Late-summer date | Time |
|---|---|---|
| Remove lamp-spacing penalty | Sep 2 | 15:52 |
| Fix A focal length to 800, 960, 1100, 1300 or 1450 px | Aug 26–Sep 10 | 15:07–16:05 |
| Fix B focal length to 3500, 4500, 6500 or 8000 px | Aug 30–Sep 1 | 15:26–16:07 |
| Fix B roll to ±0.5° or ±1° | Aug 31–Sep 4 | 15:35–15:47 |
| Omit one ground correspondence at a time | Aug 25–Sep 2 | 15:39–16:07 |

The largest leave-one-out change comes from omitting G1. The four lamp shadows in B have soft edges and the head tips in A are approximate. The sensitivity probes do not fully cover systematic mismatches, correlated point errors, lens distortion, or deviations from level ground. The perturbation ranges quantify uncertainty within each seasonal solution. They do not measure the reliability of choosing between seasons.
