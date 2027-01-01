# A comparison that does not assume a continuous text column

I cannot establish from the supplied images that the scribe kept writing in the same column. A column break or lost continuation is possible. The following check instead asks whether the **shape** of X can sit above upright F without requiring a large local opening between the two traced boundaries. It uses no sign names, formula, old exemplar E, catalog image or published join. The mate and the 270° clockwise turn are given to the analysis. This is a retrospective test of the disputed third only.

![Comparison at a fixed threshold and scale](clearance.svg)

[View the marked regions in X and F](compare.html) in a local checkout. With the upright lower piece, inspect the small downturn at the left end of X's lower boundary, around x=52–65. On the left of F the boundary changes height over a broader shoulder. The competing right fit leaves a sharp opening in this area. The longer flat run is genuinely easier to match on the right. The vertical scale in the graph is the same as the horizontal scale.

## What changes relative to the earlier check?

A small mean residual can hide a large break at one point. The earlier RMS comparison could place parts of the two profiles across each other. This one brings the sampled profiles into first contact and minimizes the **largest remaining opening**. It also allows every integer horizontal placement fitting the test span, including the middle third. There is no alignment on the interpreted writing. It uses the same underlying boundary data, so it is independent of the reading assumption but correlated with the earlier geometric test.

1. Use the largest connected foreground of each print at the given gray threshold after Gaussian smoothing and closing. In each column use X's bottommost pixel and upright F's topmost pixel. The nominal span is x=40 through 180 on X, exactly the span in the previous review.
2. Scale and rotate those X samples around the horizontal body center and the median sampled edge height. Move that pivot to every integer column in F for which all sampled points lie within its horizontal support. Assign the third by the pivot. This is an approximation to center location under small rotation. Sample F by linear interpolation at the transformed x values.
3. Write d as the transformed upper piece's lower edge y minus the corresponding lower piece's top edge y. Translating X up by max(d) leaves gaps max(d) − d. The widest gap is max(d) − min(d). Minimize it separately for each third. This is a profile test at sampled positions, with no claim of full 3D collision checking.
4. Repeat for gray thresholds 100, 120, 140, 160, 180, scales 0.95, 1, 1.05, and tilt either zero or within ±3° in 0.25° steps. Report ties within 1e−8 separately. All 30 choices refer to this one pair.

| X span | Left best | Middle best | Right best | Tie | Left beats right |
|---|---:|---:|---:|---:|---:|
| 40–180, earlier comparison span | 26 | 1 | 2 | 1 | 28 |
| 30–188, includes outer corners | 10 | 6 | 14 | 0 | 10 |
| 38–182 | 24 | 1 | 4 | 1 | 26 |
| 50–170 | 26 | 1 | 2 | 1 | 28 |
| 65–180, shoulder removed | 0 | 3 | 27 | 0 | 0 |
| 86–180, flatter region alone | 0 | 2 | 28 | 0 | 0 |

For 40–180 the median best openings were **8.00, 15.68 and 13.63 px** in L, M and R respectively. The left/middle tie is at threshold 180 with no tilt and unit scale (7 px vs 7 px, right 9 px). At threshold 140, unit scale and ±3° the best L, M and R openings are 5.78, 13.32 and 13.79 px. The right fit reaches its largest opening at X column 54, only four pixels from its contact at column 50. The optimized horizontal centers are 132 and 298 for left and right. These are estimates for this comparison and are not measured artifact positions.

## Checks against overinterpretation

To avoid relying only on hand-chosen endpoints, the script also uses the longest contiguous stretch on X whose edge moves by at most a specified number of pixels over the five thresholds. The 3–11 px cutoffs all keep x=52 and favor left in 25–28 of 30 settings. The 2 px cutoff starts at 61 and favors right in 22. The 12 px cutoff includes the extreme ends and yields 18 middle and 12 right. No cutoff was calibrated on actual fractures.

An additional intensity check gives counterevidence. At the two earlier offsets (+3 and +183), average grayscale in strips measured inward from each boundary, smooth with an 11-column mean and correlate across columns 40–180. All eight exploratory strip choices correlate more strongly on the right. For depths 2–14 pixels the values are 0.150 left and 0.773 right. This can reflect rubbing density or sign texture. There is no demonstrated calibration from grayscale similarity to a physical join. The competing cues are reported separately.

Thus the shoulder provides a visual reason to prefer the published left placement without assuming how the text continues. It is also the main point of vulnerability. Image evidence alone has not ruled out right under every defensible treatment of the worn boundary. The published photograph remains the source for the reference.

## Reproduce

Python 3.11, NumPy 2.4.3 and OpenCV 4.13.0. From this directory run the following commands. Both scripts read only X and F. The JSON contains every fit for the main span, the span and cutoff summaries, and the grayscale comparisons in the order start, exclusive stop, left, right.

```sh
python3 -B clearance.py > /tmp/clearance.json
python3 -B plot.py > /tmp/clearance.svg
```

[Measurements](measurements.json) · [Computation](clearance.py) · [Figure](plot.py)
