# geo-talus-lookback-001

D05 · II. Hyper-Capacity. Eight stones in four piles, seen from opposite directions.

## Solvability

Match groups of stones by their relative positions, markings and shared edges. Each photo contains hundreds of similar stones. When the viewing direction changes by 106–113°, neighbouring blocks help identify stones whose visible faces change. For T06, the broad grey face in P3 and the white end in B3 meet along one ridge. The 6 px margin allows for uncertain edges. Only the nearest target counts, and ties are excluded.

| Target | Identifying features |
|---|---|
| T01 | Yellow stain at one end, white-streaked block against the other |
| T02 | One dark and one pale face, long slab beside it |
| T03 | Yellowish stone right next to T04 |
| T04 | Pale block with a pitted surface |
| T05 | Long slab with a shaded edge, in one row with a mottled block and T06 |
| T06 | Cream block just above the mottled one |
| T07 | Pale slab against the shaded side of a large block |
| T08 | Flat slab with a small brown stone at its foot |

`evidence/stones.jpg` shows P, three intermediate views and B for each target. The cross and ring mark the 3-D positions of the P mark and a central point in the B outline. The bottom strip shows T06 from the side.

## Ground truth

The outlines follow the visible edges in enlarged B photos, with neighbouring frames resolving occlusions. The outlines of T03 and T04 leave a 3–4 px gap along their shared edge. The annotated views distinguish touching stones that depth alone cannot separate.

`measure.py` uses the poses in `cameras.json` to project the measured surface around each P mark into B independently of the outlines. It compares these 3-D points with surface samples from inside each B outline. Each pass must supply at least 20 depth samples per target.

| Target | Landed | Touching | Whole | Shared |
|---|---|---|---|---|
| T01 | 100% | 31 | 89% | 27% |
| T02 | 100% | 42 | 98% | 28% |
| T03 | 100% | 14 | 88% | 38% |
| T04 | 100% | 48 | 100% | 63% |
| T05 | 75% | 11 | 100% | 34% |
| T06 | 93% | 9 | 88% | 28% |
| T07 | 83% | 21 | 98% | 56% |
| T08 | 73% | 27 | 99% | 27% |
| Required | 60% | 5 | 80% | – |

- **Landed** is the fraction of P samples that project inside the B outline or within 3 cm of it at the projected depth.
- **Touching** counts P samples within 3 cm of a measured B point in 3-D.
- **Whole** is the fraction of valid B samples in the largest connected group with adjacent depths differing by less than 2%.
- **Shared** is the fraction of valid B samples whose projected depth in P agrees within 3 cm. It is descriptive only.

## Calibration

The focal length is 1300 px. Measured from the top-left image corner, the principal point is (600, 240) in P1–P3, B1 and B2, (720, 240) in P4 and (720, 80) in B3 and B4.

On the integer pixel grid, each accepted region covers 0.48–2.93% of a photo. Eight uniformly random guesses yield 0.096 hits on average.

The check requires NumPy and OpenCV. `--fetch` retrieves 56 source frames (22 MB). `--photos` exports the eight task photos.

```sh
python3 authoring/measure.py FRAMES --fetch --check tests/gt.json --photos REBUILT
```
