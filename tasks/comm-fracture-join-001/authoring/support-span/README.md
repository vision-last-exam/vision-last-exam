# Which part of the lower edge belongs in the comparison?

The earlier 40–180 interval was a manual choice. The reviewer's 30–188 reversal reproduces exactly. This follow-up replaces both choices with a rule computed on X alone, before loading any candidate. The idea is to distinguish the downward-facing base from the side walls that turn up at its ends. The test assumes that a roughly level seam is a useful first approximation. It does not assume that the inscription continues straight down.

## A support construction on X

Imagine balancing the silhouette of X on a straight line from below. Find the supporting line whose two contacts straddle the midpoint of the horizontal extent of X. No foreground pixel may fall below that line. This is the lower convex hull edge crossing the midpoint. Take its inclination and the opposite inclination, so either direction of small tilt is treated symmetrically. Retain the span between the two outermost contacts, **including the entire unsmoothed profile between them** after the original mask extraction. The chord is used only to choose endpoints. It never replaces the fracture profile.

For example, at threshold 140 the inclination is 1.456 degrees. The outer contacts are at x=40 and 176. No line is fitted to the lower candidate in this step. Neither the shoulder coordinates nor a preferred third occur in the selection rule.

| Mask threshold | Included X columns | Inclination | Start of steepest 7 px rise on X |
|---|---|---:|---|
| 100 | 54–175 | 1.469° | 58 |
| 120 | 42–184 | 1.804° | 55–64 |
| 140 | 40–176 | 1.456° | 58–59 and 62–63 |
| 160 | 41–183 | 1.818° | 59–62 |
| 180 | 40–176 | 1.456° | 58–59 and 62–63 |

The diagnostic rise uses the width of the existing 7 px closing kernel. Its maximum is 4–5 px at every threshold. This locates the shoulder from X itself. The fitting step gives that portion no special weight. The complete span goes into the earlier first-contact, maximum-gap comparison against upright F.

## What changes when the endpoint rule changes?

| Rule | Left alone | Middle alone | Right alone | Tie |
|---|---:|---:|---:|---:|
| Earlier 40–180 | 26 | 1 | 2 | 1 |
| Reviewer's 30–188 | 10 | 6 | 14 | 0 |
| X support construction | 25 | 1 | 3 | 1 |

Across the five thresholds at unit scale and zero tilt, the minimum peak gaps in L/M/R order are 8/23/9, 10/52/14, 8/16/14, 8/15/11 and 7/7/9 pixels. This includes the left/middle tie. The thirty configurations reuse one pair of images and are not independent trials.

The sensitivity sweep substitutes every integer support angle from 1° through 45° for the X-derived inclination while keeping the registration search unchanged. At 1° the support stays on a short ledge and there is no left-only win. From 2° through 40° left wins outright in 22–26 of 30 settings per angle. At 45° a diagonal support includes the rounded ends and right leads 13 to 10, with six middle wins and one left/right tie. This explains why the wider interval is consequential. A rough mating edge could engage these ends. The earlier grayscale result also favors right.

This is retrospective work with a known published join. The endpoint calculation is independent of F and the reference. The *choice of method* was made after review. It supplies a reproducible reason for preferring left under a near-level support model, without establishing image-only uniqueness. It does not select the mate or orientation, change the key, or add a blind trial.

## Reproduction

Run `python3 -B authoring/support-span/replay.py` from the task root with NumPy and OpenCV. Compare the printed JSON with [result.json](result.json). The script reuses [the original mask and registration code](../column-test/clearance.py). All three minimum gaps are listed per setting in L/M/R order. Combined letters denote ties. Codex assisted with the analysis and implementation.
