# geo-old-shoreline-001

D05 · III. Super-Decoding. Follow seven old shorelines of drawn-down reservoirs for 0.8 to 1.6 km along bare banks and find where each crosses a given line.

## Solvability

Still water is level. Whenever the falling water paused, it left a line at one height: a small step, a row of shrubs, a change of tone. The old shoreline through P is therefore the line through P that keeps the height of P all the way, and the lines above and below it run parallel to it. A fresh line can be followed directly. Where a gully, a slide or sand cuts it, the lines above and below carry on, and their order and spacing show which line continues on the other side. In side valleys the lines bend upstream, on spurs they bend around the nose.

The spacing and strength of the lines form a pattern of heights that repeats all along a bank, so the line through P can be recognised at the crossing by its place in that pattern. This was tested on every shoreline. Using the surveyed contour, we compared each 100 m strip with the mean of the nonadjacent strips. Of 91 strips, 78 matched best within 0.5 m over offsets of up to 5 m in either direction. The first and last strips of all seven shorelines matched within 0.25 m. This checks the continuity of the marks along the reference path.

`evidence/` shows, for every photo, the reference shorelines on the photo and on the laser surface, where the old lines appear as steps. Below them each shoreline is unrolled: left to right along it from P to the crossing, up and down in height from 6 m above to 6 m below P. The grey band under each strip is the same strip averaged over about 25 m along the shoreline. The old lines run level across both. Black is height the ground beside the shoreline does not reach.

## Ground truth

The height of P and the crossing come from 1 m elevation data of an airborne laser survey (3DEP), not from the photos. A crossing is the place on the line at the height of P. The elevation grid is shifted onto each photo by matching its shaded relief, by 0.8 to 2.4 m for the whole photo and once more around each point.

Real shorelines confirm the elevation. In a photograph of an earlier year the water stood at another level. After one shift of that photograph onto the grid, the laser height along the edge of its water is the same to within 1.5 m for 91 to 97 % of the edge:

| Photo | Year | Median height | Within 0.5 m | Within 1 m | Within 1.5 m |
|---|---|---|---|---|---|
| A | 2010 | 333.5 m | 62 % | 83 % | 93 % |
| B | 2013 | 337.7 m | 64 % | 82 % | 91 % |
| C | 2011 | 1110.7 m | 87 % | 95 % | 97 % |
| D | 2013 | 337.8 m | 70 % | 92 % | 97 % |

A, B and D show Lake Mead, C shows Lake Powell.

The accepted interval spans the first and last quarter-pixel samples within 1.5 m of the height of P. Its ends are stored to the nearest tenth of a pixel.

| Shoreline | Length | P to crossing | Level | Level at P, at the crossing | Faint | Longest faint stretch | Slope at P, at the crossing | Line below, above P | Right on | Share of the line |
|---|---|---|---|---|---|---|---|---|---|---|
| A1 | 1.4 km | 0.6 km | 12 of 13 | 0.1 m, 0.2 m | 20% | 154 m | 0.25, 0.26 | 5 m, 13 m | 13 m | 10% |
| A2 | 1.6 km | 0.6 km | 13 of 15 | 0.0 m, 0.1 m | 20% | 49 m | 0.27, 0.32 | 11 m, 14 m | 10 m | 9% |
| B1 | 1.6 km | 0.6 km | 11 of 15 | 0.2 m, 0.2 m | 29% | 122 m | 0.60, 0.32 | 15 m, 9 m | 9 m | 8% |
| C1 | 1.5 km | 0.7 km | 11 of 14 | 0.0 m, 0.0 m | 27% | 87 m | 0.08, 0.11 | 7 m, 10 m | 25 m | 11% |
| D1 | 1.5 km | 0.5 km | 14 of 15 | 0.0 m, 0.1 m | 13% | 24 m | 0.39, 0.39 | 15 m, 14 m | 8 m | 7% |
| D2 | 0.8 km | 0.5 km | 6 of 8 | 0.2 m, 0.2 m | 32% | 53 m | 0.17, 0.39 | 17 m, 5 m | 8 m | 8% |
| D3 | 1.2 km | 0.4 km | 11 of 11 | 0.0 m, 0.1 m | 17% | 31 m | 0.32, 0.38 | 8 m, 17 m | 10 m | 9% |

- Length: along the shoreline from P to the crossing. P to crossing: straight distance.
- Level: pieces of 100 m that fit the others, as described above. Level at P, at the crossing: how far from the same height the first and the last piece fit.
- Faint: share of the shoreline where, averaged over 15 m, the marks on the photo do not run along it. Longest faint stretch: the longest run of such ground.
- Slope: of the ground, as rise over run. Line below, above P: how far the ground at the two ends of the line lies below and above P. The elevation difference from P changes sign once on every segment. Local drops are below 0.5 m.
- Right on: length of the line that counts as right. Share of the line: that length over the whole line, the chance of a random point on the line.

No midpoint passes. The seven intervals are disjoint as fractions of segment length, so one fixed fraction can pass at most one crossing.

## Run

```bash
python authoring/build_assets.py --check tests/gt.json   # recompute the key, the tables above and the earlier water edges
python authoring/build_assets.py --draw authoring/evidence
python authoring/build_assets.py --fetch environment/assets
```

Run from the task directory with NumPy, OpenCV, SciPy and Rasterio. The commands read public tiles listed in `areas.csv`.

## Files

- `areas.csv`: outline, turn and source tiles of the photos. `lines.csv`: the points and lines of the task.
- `evidence/`: the reference shorelines, one image per photo.
- `build_assets.py`: builds the photos, the key and the evidence.
