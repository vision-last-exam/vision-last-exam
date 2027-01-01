# geo-survey-standpoint-001

D05 · III. Super-Decoding. Locate a ground camera in one of twenty rotated aerial images.

## Solvability

Match groups of trees, rocks and walls by their order, spacing and relative size. Use nearby objects and gaps in the skyline to rule out similar sites. Given the five to eight matches per photo in `sights.json`, `reference_solver.py` converts image columns to angles and fits the camera position and heading. On a 0.5 px grid, all positions and headings that fit every bearing within 2° meet the scoring limits of 64 px and 12°.

The largest grid errors are 60.82 px (P06) and 8.14° (P02). The fitted positions and headings differ from the survey records by less than 22 px and 4°. Leaving out one landmark at a time gives errors below 32 px and 5°. Moving one landmark coordinate at a time, by 16 px across the photo or 8 px in the aerial image, gives errors below 31 px and 6°. To repeat these checks, run `python3 authoring/reference_solver.py --check tests/gt.json --stress --out OUTPUT_PATH` from the task root.

## Ground truth

LUCAS 2018 surveyors recorded their GPS positions and took photos facing north, east, south and west.

Each crop places the recorded GPS position at a random pixel. The reference heading is the nominal survey direction minus the azimuth of the image's upward axis, modulo 360°. We use grid north, which differs from true north by less than 2° at these sites.

`build_assets.py` checks the image names, positions and headings in `tests/gt.json` against `survey.csv`. The landmark matches play no part in setting the reference values.

The factor 1300 in the formula was fitted to the matched objects of all eight photographs together, with stations and headings free. It holds near the horizon, where most of the objects are.

## Photographs

Positions and distances are in pixels, headings in degrees. “Off” gives the fit errors. “One left out” gives the largest errors after omitting one landmark at a time. Values are rounded for display.

| Photo | Reference | Off | One left out | What gives the place away |
|---|---|---|---|---|
| P01 | A14: 603, 982, 287.2 | 11 px, 2.8 | 16 px, 4.0 | two touching oaks, a group behind them, a single small oak and an oak 15 m away at the right edge |
| P02 | A03: 1472, 1193, 32.1 | 10 px, 1.7 | 13 px, 3.1 | a big oak close by, a small leaning oak to its left, bare rock with oaks behind it to its right |
| P03 | A04: 1427, 1070, 104.4 | 8 px, 0.0 | 11 px, 0.5 | oaks at columns 310 and 1397, about 45 and 41 m away, with a round oak farther back between them |
| P04 | A17: 1385, 1029, 145.1 | 22 px, 2.8 | 23 px, 3.1 | a round tree with a boulder beside it, a larger tree behind to the left, open ground to the right |
| P05 | A07: 1393, 562, 190.4 | 13 px, 2.9 | 24 px, 4.5 | a large oak 34 m away, a smaller tree behind it to the left at 47 m and a close pair on the right |
| P06 | A20: 771, 1584, 304.4 | 20 px, 1.3 | 25 px, 2.1 | two oaks side by side, the widest oak, a lower one in front of it, a wide gap, one oak at the right |
| P07 | A16: 864, 1324, 138.5 | 14 px, 3.1 | 19 px, 3.8 | stone wall across the foreground, trees on the hill, partly bare tree by the wall |
| P08 | A10: 637, 800, 176.2 | 21 px, 2.0 | 31 px, 2.8 | a big oak close by at the left, open ground behind it, a loose row of oaks to the right |

In P07, tree 4 partly hides hut 5. The other six landmarks suffice. From the fitted station in A16, the two trees at the right project to columns 1288 and 1534, close to the observed 1290 and 1525.

Twelve aerial images are distractors. A08 and A11 come from other survey points. The other ten lie 0.8 to 2.9 km from a station and were chosen because trees, rocks, walls and ground look alike there.

## Similar views

Plausible alternatives, with x, y and heading.

| Photo | False match | What rules it out |
|---|---|---|
| P01 | A06: 421, 1198, 141.5 | the first large oak at the right edge is about 36 m away |
| P01 | A07: 573, 588, 50.0 | shrubs where the near oak fills the right edge |
| P01 | A08: 750, 1438, 155.5 | two more trees against the open sky; the near oak would be 42 m away |
| P02 | A01: 981, 1448, 7.9 | station under a tree, another tree 16 m straight ahead, no bare rock |
| P03 | A05: 1002, 1132, 217.5 | dense scrub on the left, with no broad oak in open grass near column 310 |
| P03 | A12: 501, 1139, 213.2 | trees 7 and 31 m straight ahead, where the view is open to a distant hill |
| P03 | A14: 591, 744, 207.0 | no clear match for the distant crowns near columns 632 and 708 |
| P03 | A18: 1252, 697, 304.9 | trees 5 and 11 m straight ahead, on open ground in the photograph |
| P04 | A13: 1333, 715, 105.0 | trees 23 to 55 m away across the right third, where the plain is open |
| P05 | A06: 1266, 1268, 358.0 | the near oak fits, but the ground behind it near (1212, 1088) is open |
| P06 | A19: 819, 932, 102.3 | track 100 m away instead of 50 m, four trees in view instead of more than ten |
| P07 | A09: 969, 609, 268.0 | the walls fork behind the field and there is no hut behind the oak at column 1075 |
| P07 | A11: 778, 430, 82.3 | the trees at (1012, 320) and (1072, 279) nearly line up at columns 391 and 340; the group on the hill spans 245 to 550 |
| P07 | A15: 1248, 988, 66.0 | the trees on the right stand across a track, while the half-dead tree in P07 stands at the near wall |
| P08 | A02: 1068, 751, 230.0 | a small oak 21 m away in front of the big one |

Other close matches:

- P01 in A14 at 650, 867 and heading 254.5 (31 m away, turned by 33°): the oak at the right edge of the photograph stands 10 to 15 m from the camera, but there is no tree that close on that side.
- P04 in A17 at 1409, 1284 and heading 168.4 (64 m away, turned by 23°): a tree with a crown of 8 m would fill the right side at 25 m, where the photograph shows open ground.
- P07 in A16 at 732, 1444 and heading 74.5 (45 m away, turned by 64°), inside the same field: neither the clump of trees on the hill nor the hut would be in view.
- P07 in A14 at 1043, 404 and heading 287.2: the two trees along the wall near (885, 266) and (891, 199) project to columns 1377 and 1753. The second falls outside the frame.

## Processing

The source tiles carry a compression grid that would reveal each rotation modulo 90°. `soften()` blurs and shifts the image, fits local colour to brightness and adds grain. In the exported JPEGs, the strongest pair of perpendicular peaks at 8 px or 16 px recovers at most one of the 20 axes within 1°, in brightness and colour, over whole images and 500 px tiles.

## Files

- `survey.csv`, `build_assets.py`: survey record, map position, random turn and shift of every aerial image.
- `sights.json`, `reference_solver.py`: solution from the images. The objects were matched by inspection.
- `evidence/`: photograph with numbered objects above the aerial image, turned so that the view points up. Red: station and direction of the record. Yellow: edges of the photograph. Numbers as in `sights.json`.

## Data

LUCAS 2018 landscape photographs and micro data (Eurostat), PNOA orthophotos at 0.25 m from 2023 to 2025 (dates in `survey.csv`). Licences and changes in `NOTICE`.
