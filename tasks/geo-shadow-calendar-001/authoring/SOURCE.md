# Reading a calendar across two views of Husum

This revision replaces the earlier fixed-view pair in place. It keeps one task and one timestamp. The two exposures come from different photographers, viewpoints and years. The two images contain no camera calibration file or survey measurements.

## Solvability Reason

The July 2 timestamp and two pedestrian shadows in A anchor the solar bearing, which transfers to B through two lamp bases, a utility cover and four points on the fountain apron. The caps, feet and shadows of four lamps in B give two candidate times, April 12 at 15:43 and September 2 at 15:42. The dense canopy above the white storefront in B resembles the fully leafed trees to the right of the church in A, favoring early September over mid-April at 54.48° N. For the late-summer choice, the five tested principal points give errors of 8–9 days and 18–47 minutes, within the respective limits of 10 days and 60 minutes.

## Sources and processing

- **A** is [Tine-Brunnen und Marienkirche auf dem Markt in Husum](https://commons.wikimedia.org/wiki/File:Husum_-_Markt%2BTine-Brunnen%2BSt._Marienkirche_03_ies.jpg) by Frank Vincentz, 2 July 2013, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Its camera clock reports 11:07:57. The church clock shows approximately 12:06 local summer time. A [nearby exposure](https://commons.wikimedia.org/wiki/File:Husum_-_Markt%2BTine-Brunnen%2BSt._Marienkirche_01_ies.jpg) shows a similar offset. The prompt uses the church reading, whose absolute accuracy is unverified. The visible clock in A repeats information given in the question.
- **B** is the [25 August 2025, 16:00 local archive exposure](https://www.foto-webcam.eu/webcam/husum-marktplatz/2025/08/25/1600) from the old town hall, © [www.foto-webcam.eu](https://www.foto-webcam.eu/webcam/husum-marktplatz/) and Stadt Husum. The archive's minute label agrees with its image path. This label in UTC+02:00 determines the ground truth independently of the shadow measurements, model outputs and clock in A. No year is scored.
- The location is at the [Tine fountain](https://commons.wikimedia.org/wiki/Category:Tine-Brunnen_(Husum)). See [archive.json](archive.json) for both original file URLs and checksums and [NOTICE](../NOTICE) for attribution and modifications. The [camera terms](https://www.foto-webcam.eu/webcam/husum-marktplatz/infos/) require clickable credit for online publication and specify that live embeds must not be cropped. The repository stores the unmodified archive JPEG. The working view of B is extracted locally during the build.
- A was downsampled to 1440 × 960 with Lanczos, converted to PNG and stripped of metadata. Small [facial regions](reference_regions.json) were blurred, preserving the two measured head tops. The build retains B's 2816 × 1584 rectangle at (1920, 2150) within the 6000 × 4000 archive image, excluding the clock. It blurs a small face near the fountain. Neither the build inputs nor authoring files are present in the solver workspace. Only A.png and B.png are available.
- The pair was chosen for shared landmarks, visible shadows and the change of viewpoint. The same B was also evaluated with a separate fixed-camera reference. The submitted pair was not selected by filtering on agreement with a reference script. Fixed-camera pilot results do not count as trials of this task.

## What can be inferred

A separate Codex assistant measured the image points before consulting B's timestamp. The [reference calculation](../solution/recover.py) replays those annotations. It does not locate the landmarks automatically. The [nominal fit](nominal.txt) gives two dates with almost the same sun direction. The September estimate is eight days late and 18 minutes early. Geometry alone cannot distinguish the two seasons.

### Choosing a season offline

A supplies a dated summer comparison. In the July 2 view, the trees to the right of the church have dense crowns. In B, leaves obscure much of the white storefront and cover the outer branches, with scattered sunlit patches in the shade below. This degree of leaf cover resembles July more closely than we would expect in mid-April in northern Germany. The [measurement notes](measurements.md#seasonal-comparison-using-the-two-inputs) locate both regions in the supplied PNGs. A solver can make this comparison without another photograph or an archive lookup.

The photographs show different views in different years. The comparison does not require identifying individual trees across views. It supports late summer but cannot exclude unusually early leaf development. The [solution wrapper](../solution/solve.sh) uses a fixed greenness cutoff in B as a proxy for this visual judgment. It does not compare the two crowns automatically. The cutoff alone cannot establish a unique season.

## Calibration evidence for the revised limits

The previous three-day date window has been removed. The present two limits were fixed before the cross-view trials. The following diagnostics test their sensitivity and do not alter the answer or select measurements.

| Assumed principal point of B in working pixels | Estimate for the leafy branch | Signed error in days and minutes |
|---|---|---|
| (1408, 792), supplied image center | Sep 2, 15:42 | +8, −18 |
| (1326, 556.5) | Sep 2, 15:35 | +8, −25 |
| (1244, 321) | Sep 2, 15:29 | +8, −31 |
| (1162, 85.5) | Sep 3, 15:21 | +9, −39 |
| (1080, −150), original frame center | Sep 3, 15:13 | +9, −47 |

[Joint sensitivity test](calibration.py) and [results](calibration.txt) use a fresh seed 254 at each setting and 500 draws of independent uniform error per coordinate. The shared lamp feet receive the same error in both fits. With ±1 pixel the two endpoint priors pass 484/500 and 461/500 respectively. With ±2 pixels the figures fall to 416/500 and 389/500. These are conditional perturbation checks, not estimated model accuracy or a coverage guarantee. [Further checks](sensitivity.txt) vary focal length, roll, point omissions and spacing. At extreme assumed focal lengths the date can miss by 16 days.

Two other exposures were designated before measuring their fit errors. Both had four visible lamp shadows. The analyst knew their dates. With A and the camera-fitting procedure held fixed, fresh shadow centers and a one-pixel translation on each axis give the following results.

| Control exposure | Estimate | Signed error in days and minutes |
|---|---|---|
| [Aug 18, 16:00](https://www.foto-webcam.eu/webcam/husum-marktplatz/2025/08/18/1600) | Aug 26, 15:42 | +8, −18 |
| [Aug 20, 16:00](https://www.foto-webcam.eu/webcam/husum-marktplatz/2025/08/20/1600) | Aug 28, 15:41 | +8, −19 |

Both controls pass and show a systematic offset close to the date boundary. Both are August observations at the same hour. The [control calculation](controls/predict.py) takes the late-summer solution for both, so these controls test the geometry only. They cannot validate the seasonal choice or the greenness cutoff. [Control points](controls/marks.json) and [all control scores](controls/scores.csv) include the variants without translation and five ellipse thresholds. No fitted offset from these controls is applied to B.

## Model evaluation and baselines

Two local, independent GPT-6.3 Astra xhigh runs used Codex CLI through a Harbor 0.3.0 adapter with Python and image viewing, network mode none, web search disabled and a 5,400-second limit. Both had the same two photographs and the same JSON question. Neither saw the scoring paragraph. The public version adds that paragraph and local facial blurring. The Linux build also changes some B color values by at most two levels per channel outside the blur relative to the tested decode. The saved answers were checked with the same judge. These are pilot results, not fresh inference on the final build.

| Run | Submitted | Time used | Error in days and minutes | Reward |
|---|---|---|---|---|
| [First](pilot.json) | Aug 24, 16:23 | 3010.07 s | −1, +23 | 1 |
| [Repeat, Fast requested](repeat.json) | Aug 27, 16:15 | 2037.91 s | +2, +15 | 1 |

The repeat pilot fit both cameras using the fountain, lamps and pedestrian shadows. It checked perspective with the clock face in A and checked the fountain shadow. Its saved progress messages explicitly considered both seasons and cited the full canopy among the reasons for choosing late summer. The first pilot's saved result does not establish why it chose August.

A separate airgapped Astra xhigh diagnostic used the release images and scoring paragraph with the location withheld. It also considered both seasons and cited the canopy. It submitted Aug 24 at 16:15 and scored 1. This changed-prompt diagnostic is separate from the two pilots above. Neither run with recorded seasonal reasoning had access to a spring comparison image or the web. These observations show that the cue was usable offline. They do not prove uniqueness or demonstrate a frontier failure. We request human difficulty review under §2.2.

Post-hoc prompt-only probes copying A or pairing its date with mean solar noon (13:24) score 0. There are no sidecars. A uniform valid minute over a 366-day calendar succeeds with probability 21 × 121 / (366 × 1440), about 0.48%. A separate registration diagnostic tried SIFT and ORB at 1060 and 1440 pixels wide, Lowe ratios 0.65, 0.75, 0.85 and 0.90, and affine RANSAC thresholds 3 and 8 normalized pixels. Four of 32 settings failed to produce a transform. The smallest median transfer error at the seven ground landmarks on the public inputs was 254 pixels at 1060-pixel width. This tests a generic alignment shortcut only.

## Reproduction

Run the following from the task root using Python, NumPy, SciPy and Pillow. The diagnostic programs read archived coordinates. The official oracle uses the two workspace images and the marked coordinates in the solution directory. Both pilot answers are included in the regression tests.

```sh
python3 -B solution/recover.py
python3 -B authoring/calibration.py
python3 -B authoring/controls/predict.py
python3 -B authoring/regression.py
```
