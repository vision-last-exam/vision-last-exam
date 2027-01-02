Reconstruct the full examination for each of eight keratoconic eyes from four topographic maps and a shuffled table of instrument measurements. Each acquisition occurs exactly once per set. No maps have been rotated or reflected.

The files are in `/workspace/assets/`. E1.png through E8.png contain paired anterior and posterior elevation panels in that order. K1.png through K8.png contain one axial curvature map each and P1.png through P8.png one thickness map each. On K and P use only the left square. The right square is empty padding. All panels are 388 pixels square with a 7.2 mm field, origin at panel centre, positive x to the right and positive y up. The same central aperture and exclusion mask apply to every panel. Grey is unavailable. Warm colours generally indicate greater elevation or curvature, or thinner tissue. The display scales need not be identical.

The instrument records give the location and thickness of the thinnest point, and the steep meridian measured counterclockwise from horizontal, modulo 180 degrees.

| Record | x (mm) | y (mm) | Thickness (µm) | Steep axis (°) |
|---|---:|---:|---:|---:|
| R1 | -1.5 | -0.6 | 466 | 137 |
| R2 | 1.1 | -1.1 | 503 | 51 |
| R3 | 0.7 | -1.3 | 437 | 10 |
| R4 | -0.1 | -0.6 | 432 | 167 |
| R5 | 1.2 | -1.2 | 415 | 30 |
| R6 | -0.6 | -1.2 | 396 | 143 |
| R7 | -1.2 | -0.7 | 399 | 102 |
| R8 | 1.1 | -1 | 396 | 80 |

For keys E1 through E8 supply `["<K stem>","<P stem>","<R identifier>"]`. Every K, P and R must be used exactly once. All assignments must be exact.

Submit a single UTF-8 JSON object at `/workspace/answer.json`. Use the exact case-sensitive keys and array lengths specified. No extra, missing or duplicate keys. Integers must use integer JSON notation. Floats, booleans, non-finite numbers and null are invalid. A single failure scores 0. A fully correct submission scores 1.
