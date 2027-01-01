# geo-talus-lookback-001

D05 · II. Hyper-Capacity. Eight marked points in four rock piles, seen from opposite directions.

## Solvability

Match groups of stones by their relative positions, markings and shared edges, then find the marked point on its stone. Each photo contains hundreds of similar stones, and the viewing direction changes by 106–113°. The surface at every mark is visible in both photos.

| Target | Identifying features |
|---|---|
| T01 | Large pale block with a dark hollow beside its lower edge |
| T02 | Broad pale face of a block whose other face is in shade |
| T03 | Lower half of the yellowish stone right next to T04 |
| T04 | Pale block with a pitted surface, near its upper edge |
| T05 | Small white stone just below a dark hollow |
| T06 | Sunlit face of a separate block at the upper end of a long white stone |
| T07 | Pale slab against the shaded side of a large block |
| T08 | Flat slab with a small brown stone at its foot |

## Ground truth

`measure.py` finds in three ways where the line of sight through each mark meets the stone, and projects the points into B. The target is the mean of the three positions. No outline or position is drawn by hand.

- **Out** matches the marked surface across P and six neighbouring photos.
- **Back** matches the surface at the Out position across B and six neighbouring photos and takes the nearest point on the line of sight.
- **Laser** is where the line of sight meets the dataset's laser map, within 15 cm of the Out point.

Out and Back share no photo, and each searches all depths from 0.8 to 7 m. All three use the poses in `cameras.json`, which are tied to the laser map.

| Target | Out | Back | Laser | Spread | Gap | Radius |
|---|---|---|---|---|---|---|
| T01 | (1121, 331) | (1120, 331) | (1124, 331) | 0.3 cm | 0.3 cm | 36.4 px |
| T02 | (606, 437) | (610, 438) | (610, 438) | 0.5 cm | 1.6 cm | 28.1 px |
| T03 | (257, 458) | (257, 458) | (259, 459) | 0.3 cm | 0.2 cm | 17.8 px |
| T04 | (364, 412) | (364, 412) | (364, 413) | 0.1 cm | 0.2 cm | 19.9 px |
| T05 | (737, 242) | (736, 242) | (734, 242) | 0.4 cm | 0.4 cm | 23.7 px |
| T06 | (955, 251) | (954, 251) | (955, 251) | 0.2 cm | 0.6 cm | 18.0 px |
| T07 | (498, 581) | (495, 582) | (483, 586) | 1.0 cm | 0.8 cm | 46.8 px |
| T08 | (811, 429) | (808, 429) | (800, 431) | 1.1 cm | 0.7 cm | 30.4 px |
| Limit | – | – | – | 2.5 cm | 2.5 cm | – |

- **Spread** is the largest distance of one position from the mean, at the depth of the point.
- **Gap** is the distance between the surface points seen from P and from B. Back is not told the depth from Out, so a small gap means that both photos show the same surface there.
- **Radius** is the 5 cm tolerance at the depth of the point. It is more than four times the largest spread.

T03 and T04 lie on touching stones. Their targets are 116 px apart, and the two circles leave 78 px between them.

`evidence/stones.jpg` has four columns per target: P with the mark, P and B projected onto the stone surface, and B with the three positions (red out, blue back, yellow laser). Every circle has a radius of 5 cm. The two projected photos show the same stone edges around each circle.

## Calibration

The focal length is 1300 px. Measured from the top-left image corner, the principal point is (600, 240) in P1–P3, B1 and B2, (720, 240) in P4 and (720, 80) in B3 and B4.

Each circle covers 0.10–0.72% of a photo. Eight uniformly random guesses yield 0.022 hits on average.

The check requires NumPy and OpenCV. OpenCV 5.1 reproduces the photos and the evidence sheet byte for byte. `--fetch` retrieves 56 source frames (22 MB). `--photos` exports the eight task photos and `--sheet` the evidence sheet.

```sh
python3 authoring/measure.py FRAMES --fetch --check tests/gt.json --photos REBUILT --sheet SHEET.jpg
```

`laser.csv` holds the laser points within 15 cm of each Out point. `--map` cuts them again from `point_cloud_maps/2024-11-11-12-42-47_dlio.ply` (359 MB) in the same dataset revision.
