## Provenance and answer

The U1557D plates in the [release](https://doi.org/10.5281/zenodo.10925447) put independent circumference and section-half records on a common nominal depth axis. The source identities determine the answer. See the [data report](https://doi.org/10.14379/iodp.proc.390393.209.2024) on acquisition and alignment. No inferred geological interpretation is required.

| Source | Scan | Face | Plate rows, inclusive | Nominal centre (floor) | From pixels | Turn |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6R-5 | 15 | 10 | 2273–2976 | 488 | 464 | 1 |
| 6R-5 | 15 | 7 | 4756–5459 | 1729 | 1705 | 1 |
| 6R-5 | 15 | 18 | 5753–6456 | 2228 | 2202 | 0 |
| 6R-4 | 18 | 3 | 1781–2484 | 242 | 228 | 1 |
| 6R-4 | 18 | 16 | 2826–3529 | 764 | 744 | 0 |
| 6R-4 | 18 | 1 | 4822–5525 | 1762 | 1743 | 0 |
| 6R-4 | 18 | 8 | 5526–6229 | 2114 | 2093 | 1 |
| 6R-2 | 27 | 13 | 2252–2955 | 477 | 459 | 1 |
| 6R-2 | 27 | 15 | 3148–3851 | 925 | 909 | 0 |
| 6R-2 | 27 | 14 | 3852–4555 | 1277 | 1260 | 0 |
| 6R-2 | 27 | 5 | 4556–5259 | 1629 | 1612 | 1 |
| 6R-3 | 29 | 6 | 4129–4832 | 1416 | 1392 | 0 |
| 6R-3 | 29 | 2 | 6293–6996 | 2498 | 2484 | 1 |
| 6R-1 | 41 | 11 | 2000–2703 | 351 | 337 | 1 |
| 6R-1 | 41 | 9 | 3119–3822 | 911 | 898 | 0 |
| 6R-1 | 41 | 17 | 3823–4526 | 1263 | 1248 | 0 |
| 5R-1 | 57 | 12 | 1971–2674 | 337 | 346 | 0 |
| 5R-1 | 57 | 4 | 2793–3496 | 748 | 756 | 0 |

Read each section in order of plate row. Output the scan number followed by the (face, turn) pairs for that section. A row y of the original plate corresponds to about (y − 1648 + 0.5)/2 − 0.5 in the downsampled scan. The centres above help check the match and do not contribute to grading. Their offsets range from −26 to +9 scan pixels (about −14 to +5 mm). The nearest two estimated centres in one scan are 350 pixels apart.

We use all 64 complete U1557D comparison plates in deterministic hash order. For cuts take every 5R and 6R section giving at least two retained 704-row blocks. The finder splits on gaps, centres full blocks within runs and avoids broad white specimen tags. It does not inspect match scores or model answers. A hash of source name and starting row assigns each face its shuffle key and orientation. Earlier studies used a pre-aligned interval, one tray and then two trays, including some of these same images. This is an in-archive reconstruction.

## Recovering the trays from the supplied pixels

A roughly central saw plane intersects the original circumference along two almost opposite traces. The texture **between** these traces in the split image can be quite different from anything visible outside. Test the two possible turns. Remove slowly varying axial illumination from both image sets, read several narrow traces close to each lateral margin, and compare them with the full unrolled exteriors. Use sliding normalized correlation and allow about ten azimuth columns and three rows of adjustment between the two sides relative to an exact half turn. Allow the absolute depth and angle to differ between views.

Both margins must fit a common longitudinal placement. Reject placements having more than 35 of the 352 rows almost entirely void or overexposed. Count rows with more than 60% of the inner width below grey level 20 or more than 60% above 225. Enumerate 18 faces in each turn on 64 sections. The 32-pixel trim at both ends prevents the cut edges from dominating the comparison.

Resolve the occupancy as a binary optimization. Place each face once. Use exactly six sections, each with two to four pieces. To allow for axial registration error, permit estimated centres down to 310 rows apart. For efficient search, group placements in bins of 90 consecutive rows and keep the highest positive score and its turn in each bin. Forbid pairs of bins whose **greatest** possible separation falls below 310. This relaxation can admit peaks closer than 310, so check the peaks themselves afterwards.

The maximum sum of 25.11059 gives the table and satisfies the separation check. If even one face must change its assigned section, the relaxed score can be at most 25.04434 under the same scoring assumptions. That competitor puts face 10 on section 41 with an estimated spacing of only 261. This bounds changed section assignments for this particular positive-score model. It is not a proof of geological uniqueness or a bound for changes of orientation alone.

## What the comparison depends on

Picking the best two-sided peak separately misplaces faces 5, 10 and 14 on sections 20, 53 and 50. The other fifteen already point to the archive sections. Requiring joint occupancy restores all three. Neither margin alone solves the layout, even with the joint constraints. Allowing the two margins to match unrelated azimuths also fails. A zero-gap rule rejects valid matches, while ignoring empty space allows false placements across tray breaks. Allowances of 18, 35 and 70 rows agree. See `authoring/evidence.txt` for recovered centres and alternatives.

At a smaller smoothing radius (1.0 instead of 1.5) with a tighter search the same solution wins. With a radius of 2.0 and wider search the section assignments persist but the relaxed search would turn face 10 and centre it at row 1472, only 233 rows from face 7. This fails even the 310-row separation test. The implied overlap of 119 rows is about 62 mm. The nominal fit has no such conflict. The retained alternative in the evidence log is a diagnostic, not a second valid set of trays.

## Reproduction

Use the with_section_half plate files recorded in `authoring/source_rows.json`. Use Pillow 11.3 with the same WebP codec for exact reproduction. The check re-identifies each face from projections and byte-equivalent pixel arrays across the plates in both orientations without using the crop log.

    python authoring/build.py SOURCE new_build
    python authoring/confirm.py SOURCE
    python solution/infer.py environment/assets
    python authoring/audit.py environment/assets
