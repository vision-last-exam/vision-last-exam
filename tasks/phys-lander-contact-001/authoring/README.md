# When did the lander touch down?

The two contacts change the velocity of a tiny moving source relative to uneven terrain. A second moving spot, the lander's own shadow, is sometimes stronger. There is no exposure of either impact.

## Data and timing

Use the [ONC archive](https://doi.org/10.17597/isas.darts/hyb2-00200) for 3 October 2018. The input comprises the entire run of 17 W1 full-frame L2C exposures separated by 32 seconds between the longer gaps. Each field is rotated 90 degrees counterclockwise and cropped to rows 416–639 and columns 192–639 in that orientation. The same sensor rectangle applies throughout. Zero is black and the pooled 99.9th percentile is white. This preserves texture in the rocks and clips very bright glints. The observation midtimes differ from the nominal cadence by at most 0.006 s over the run.

The published trajectory helped locate the search area during development. The image solver starts from the full supplied windows and gets no ephemeris, seed positions, contact brackets or clock readings.

The key comes from the lander's magnetometer. [Scholten et al.](https://elib.dlr.de/131280/1/aa36757-19.pdf) give the clock correction and first impact in §2.3, the impact sequence in §4 and the common UTC epoch in Table A.1. The camera time correction is −1.2 s. The first corrected midpoint, 01:59:39.529 UTC, is 01:59:39.5 in the table. The release at 01:57:19.16 plus 354.69 s gives CP1. The initial cluster lasts 7.25 s to CP2, followed by 119.5 s of free flight to CP3. CP4 is after the last exposure. Subtracting the tabulated epoch gives 214.35 and 341.10 s for the two onsets.

## What to inspect

1. Register adjacent frames on rock features. Correct local parallax between neighbors and inspect compact signed residuals. In views 03 and 05 the selected spots rank 24th and 20th by local contrast. In views 07 and 08 a bright source sits just below and left of a dark spot. View 09 contains a blended dark feature.
2. Project the candidates into the central field. Score complete paths with a penalty on changes of velocity that permits sharp turns. Downweight negative detections because a cast shadow darkens the ground throughout the descent. Equal weights follow the shadow early and miss both onsets.
3. Fit two continuous velocity changes in both image coordinates at once. Account for curvature during the approach. The following two short arcs are close to the terrain and approximately straight in projection. Search both breakpoints on a 1.6 s grid with at least two sample intervals per segment. The solution is 214.4 and 340.8 s with 0.592 pixel RMS per coordinate. Fitting three straight segments to the same track also passes.

## Resolution and controls

The fixed 8 s allowance is a quarter of the cadence. The changes in projected velocity are about 0.84 and 0.115 pixel/s. Half a pixel along the weaker change corresponds to 4.4 s. The half grid interval is 0.8 s. With signed intensity centroids in 3×3, 5×5 and 7×7 patches, the second estimate ranges from 342.4 to 344.0 s. All five reference views, three alternative descriptor ratios and four alternative flow windows tested retain both contacts.

The second contact has less margin. The best fit outside tolerance has 0.606 pixel RMS per coordinate. Dropping one position at a time retains the score in 15 of 17 fits. Omitting view 09 or 10 changes the second estimate. Adding independent uniform half-pixel errors to all selected positions gives a 5th–95th percentile span of 334.4–358.6 s for that onset. The actual subpixel centroids above agree much more closely. A negative weight of 0.75 also fails. See `controls.json` for all settings.

The brightest and darkest pixel, two residual maxima, normalized local contrast and four Lucas–Kanade trackers seeded with the correct first point all fail even with the same downstream flight fit. The prompt-only run sees all non-image information and misses both onsets. A uniform pair of times sorted within the interval passes with probability 2 × (16/512)², about 0.20%.

### How much does the timing depend on image measurement?

Repeat the whole registration and tracking procedure with three descriptor ratios (0.70, 0.80, 0.85), three local flow widths (21, 31, 41 pixels), and three signed centroid patches (3, 5, 7 pixels across). The 27 crossed fits all place both contacts within 8 s. Their ranges are 214.4–216.0 and 342.4–344.0 s. They share the same exposures.

For each measured track, fix the two breaks to a saved model answer and refit every other motion coefficient. Median residuals are 0.570 pixel per coordinate for the free fit, 0.584 for the first answer and 0.580 for the second. The latter change is small. Dropping an observation from the componentwise median track leaves 14/17 fits inside tolerance, with positions 07, 09 and 10 responsible for the misses. The earlier 15/17 count uses the integer track from the reference solver. [All fits and residuals](crossed.json)

## Evaluation and reproduction

Two independent GPT-6.3 Astra High sessions used local tools in the Windows MXC sandbox. Outbound access was disabled. A socket check before the first file read returned WSAEACCES (10013). Web search, memories, apps and subagents were disabled. Both got the first contact, placing the second 14.9 and 8.9 s late respectively. `runs.json` records the file hashes, timing, tool use and answers.

From the task directory, put each .fit and .xml pair in a local folder using the base URL and product names in `authoring/source.json`. With NumPy, Pillow and OpenCV installed, run

```bash
python authoring/rebuild.py /path/to/observations /tmp/contact-check
python authoring/controls.py
python authoring/crossed.py
```

The builder checks the source hashes before producing the inputs and key. Compare decoded pixel arrays across PNG encoder versions. The controls read only the released images until the final comparison with the key.

## Replay the archived grades

From the task directory, run `python authoring/regrade.py` with Python 3.11. It verifies the question, each run's input set and all three answer files against [runs.json](runs.json), then invokes the shipped grader and compares every metric.
