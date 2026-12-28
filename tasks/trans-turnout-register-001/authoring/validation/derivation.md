# Reading the turnout register

## Reunite the panels

Compare the 24 scanlines on either side of the omitted strip. In [pair.py](../../solution/pair.py), extend local edges toward the middle of the gap and correlate the resulting signatures over translations and both orientations. Check the incoming rails farther down the lower panel to distinguish reflections in snowy scenes. Maximize the joint score under a one-to-one assignment. The nine-setting cost experiment in authoring is a separate check.

## Recognize the same split on another pass

Follow the approach from the anchor in the restored lower view. A second track that joins it is a trailing merge. Continue past that merge to the first facing split. Compare the order of crossings along the approach, the direction of every branch and the placement of permanent objects relative to the running lines. Snow, foliage, vehicles and the crop origin change. Look for the same configuration in the clearest views first, then check the less distinct members against the remaining groups.

| Far panels | Features to compare across passes |
| --- | --- |
| F01, F37, F41 | Narrow walkways alongside the approach, a block building on the right and a bridge at the far left. |
| F02, F05, F26, F48 | The siding bends left around a short platform. A large signal stands on the right below a wooded bank. |
| F03, F33 | A straight approach passes the left edge of an island platform. The branch curves around its right edge. |
| F04, F19, F22, F35 | Long straight platform to the left of the through line, a white tower beyond it and a row of lamps on the right. |
| F06, F29 | Left branch follows the platform. The second through track has another junction at the right margin. |
| F07, F09, F47 | A tight curve to the left, a short bend back at the inner rail and a small post below trees on the right. Look for the railing in the restored near views. |
| F08, F23, F32 | Several tracks fan out to the left. A short rectangular lamp sits between the target split and the separate curve on the right. |
| F10, F24 | Short check rails close to the crossing, a small round sign at left and another line approaching the right route from the upper right. |
| F11, F42, F45 | A platform and shed on the right, a rock face near its edge and an additional merge in the near view. |
| F12, F13, F31, F34 | A tall cabinet beside the track on the right and striped posts on either side of two gently curving lines. |
| F14, F15, F30, F40 | A yard with a branching ladder on the left, another split ahead and a tall pale stack above the embankment on the right. |
| F16, F28, F44 | A sharp offset to the left next to a nearly straight through line, with fencing on the right bank. |
| F17, F18, F21 | The right branch makes a reverse curve into a wooded left bend between tall signals. |
| F20, F43 | A second junction immediately along the left route. Both routes bend left beside a wide open right shoulder. |
| F25, F46 | Dense terminal tracks, platform ends, lamps and a broad building behind the right fork. Use the illuminated windows in the night view. |
| F27, F39 | A gabled shed just left of the straight line, an upright marker between tracks and an S-shaped siding to the right. |
| F36, F38, F49 | A white multi-storey house on the right, a separate curved track and an additional X in the near panels. |

F08 and F36 are especially easy to merge into one yard. Restore N01 for F36 and compare it with N40 for F08. The extra X in N01 appears again in N41 and N16. The short lamp, fan of tracks and absence of that near X distinguish F08's group. The group sizes provide a consistency check.

## Read the running rails

At the tip, locate the movable blade inside each fixed stock rail. Trace the widening gap out from the free tip and compare several seasons before assigning a side. For example, N32 shows a clear gap on the right. N15 shows a gap on the left. Both are already in forward orientation.

Trace the running rails through the crossing, excluding short guard rails. On enlarged F views mark the inner rails on two rows straddling the gap. Fit the visible ridges using both [quadratic curves](../../solution/crossing.py) and [local tangents](../../solution/tangent.py). Average the two intersections, then average that point with a visual reading of the gap and round to the nearest pixel.

Read the four rail centers on a magnified ruler at each requested row. Follow each route above and below the row, using the projected track widths to check the reading. For example, F38 has [33, 72, 136, 171] at row 129 and [103, 164, 135, 193] at row 171. The middle coordinates reverse their horizontal order. The [independent readings](../../solution/rail_reading.py) retain the route order. To inspect the marks, run the following command from the task root.

```sh
python -I -B solution/rail_reading.py environment/assets /tmp/turnout-rulers
```

## Which measurements are recorded in the solution?

The solution preserves the observations needed to reproduce a worked answer on these particular images. A reviewer can repeat the readings using the landmarks above and the ruler command. The executable performs the pairing and local fits each time it runs.

| File | Recorded from the supplied panels | Computed at runtime |
| --- | --- | --- |
| [pair.py](../../solution/pair.py) | The 17 groups, gap sides and comments naming the cues to inspect | One-to-one matching and orientation of the 49 near panels |
| [crossing.py](../../solution/crossing.py) and [tangent.py](../../solution/tangent.py) | Approximate inner-rail positions above and below each X, plus contrast polarity | Image-based curve and tangent fits |
| [solve.py](../../solution/solve.py) | One visual gap mark per photograph | Weighted combination of the two fits and the mark |
| [rail_reading.py](../../solution/rail_reading.py) | All 340 ruler readings in route order | Row lookup and optional overlays for inspection |

The solution reads only the public images and rows.json as task data. Its fixed observations make the measurement process repeatable on this set. A new set would require new readings. The [grading key](README.md) comes from separate published annotations. For example, in F34 the visual mark is (202, 73), the combined result is (202, 72) and the scoring reference is (202, 70). The [measurement audit](README.md#rail-center-uncertainty) compares the recorded rail readings with three other estimates.
