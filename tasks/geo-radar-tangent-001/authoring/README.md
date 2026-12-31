# Registering parallel and circular radar surveys

D05 Civil & Earth Sciences, III. Super-Decoding. A straight B-scan has travel and two-way time axes, while a circular recording also has an unknown starting bearing and an uncertain lap length. The task recovers the location of one traverse in the field. It scores a single integer.

## Solvability

The nominal north tangent lies at y = 180 + 105 = 285 cm, and the direction conventions distinguish it from the south tangent. Estimate lap lengths from repeated echoes, align the two time bases on the early arrivals and compare the residual waveforms wherever a circular pass approaches a straight line. A chain of relative angles between neighbouring circles and a one-to-one assignment of straight lines constrain the same registration, recovering all 22 source positions. At that fitted geometry an integer certificate excludes every other answer across all line permutations and all eleven starting bearings on a two-degree grid.

## Independent record

Guoqiu Fan, [Root System Scanning Data with Ground Penetrating Radar (GPR) in Shandong Province, China, 2024](https://doi.org/10.5281/zenodo.14783997). The instrument surveyed a single poplar root zone using rectangular and concentric layouts. The source describes the direction, spacing, radii and centre. The fixed coordinate is encoded in the DZT acquisition name. `Grid_AlongX_Y285.DZT` maps to `Y08.png`. `Y16.png` is the adjacent line at 300 cm. The question specifies the surveyed layout because a hand-pushed antenna can deviate from its nominal path.

All 22 positive-x passes and all 11 clockwise loops are included. The query uses the positive-y tangent to the median of the eleven recorded radii. The straight-file order is the original random draw for these records, generated once by NumPy with seed 14783997. Each of 22 files is equally likely under a uniform guess.

Run `python authoring/rebuild.py "scanning dataset.zip" assets` with NumPy and Pillow. The script checks the published archive checksum and ZIP member CRCs. It reads the unsigned 16-bit samples following the 1,024-byte header, drops the trace counter and marker slots, and transposes the remaining 510 samples. It retains 740 traces per straight line, the minimum recorded length, and the complete circular records. The script verifies pixel equality when reading back each PNG. No measurements were synthesized or rescaled. See NOTICE for the licence and attribution.

## Registration checks

The solver estimates the common delay from early returns and accounts for the 16 and 17 ns acquisition windows. It suppresses the line-wide median waveform and limits the influence of large amplitudes. Each angular sector casts votes for straight-line positions according to proximity in the map. The solver tests 180 common rotations, alternates a chain dynamic program and linear assignment, and searches 15,309 combinations of scale, centre column, vertical registration and effective radius correction per calibration pass. It extracts the queried file only after fitting the entire map.

* The fitted scale was 1.80 traces per cm, the centre column 350, the effective y centre 187.5 cm and the radial correction +10 cm. These are image registration estimates. They do not change the nominal survey coordinates. The outermost ring has weak closure evidence, with correlation about 0.109.
* With calibration, timing, periods and scoring fixed, the maximum was 0.406891. When Y08 was excluded from 285 cm the maximum was 0.393047 at Y16. The [integer check](CERTIFICATE.md) gives a lower bound of 0.013844 on this gap, including changes to all starting angles.
* With registration free to change, forced fits for all 22 files found Y03 at 0.405846 and Y16 at 0.403260. These scores are attained alternatives, without a global bound across geometries. Y03 moves the estimated y centre by one grid step. The fitted Y08 map also gave the strongest agreement of neighbouring parallel lines among the 22 profiled maps in each of four delay windows.
* With the full registration fixed, dropping each ring separately and each pair of rings retained Y08 in 11/11 and 55/55 cases. Removing one straight file's votes at a time retained Y08 in 21/22 cases. Removing Y08 itself changed the answer. These are conditional checks.
* With calibration re-estimated, 11 of 12 combinations of time window, delay, smoothing, strip width, angular coupling and waveform coding recovered Y08. Eight recovered all 22 locations. Narrowing the spatial weighting from 7 to 5 cm produced Y03. A first attempt using only nominal intersection points produced Y16. A separate dense fit using a common mid-recording bearing recovered Y08 over a grid of 810,810 calibrations.

To repeat the profile checks, copy the public images to a writable directory and run the following from the task directory. These auxiliary checks use the same Python dependencies as the reference solution.

```sh
python -IB solution/solve.py "$WORKSPACE" > fit.json
python -IB authoring/rivals.py "$WORKSPACE" fit.json rivals.json
python -B authoring/reoptimize.py "$WORKSPACE" fit.json rivals.json refitted.json
python -B authoring/ablate.py "$WORKSPACE" fit.json ablate.json
python -B authoring/order_check.py "$WORKSPACE" refitted.json adjacent.json
```

## Controls and offline trials

Straight-file dimensions and PNG chunk counts are uniform. The files have no ancillary chunks or trailing data. A first-file guess gives Y01. Numeric filename order places Y17 at the queried coordinate. Ascending and descending compressed-size rankings give Y19 and Y14. Some early-wave statistics carry positional information. For example, 17 of 67 tested early-window absolute-amplitude rankings hit Y08, with a median of only 3/22 correct coordinates across the map.

Comparing a local straight segment to the circle at arbitrary bearing and optimizing its time lag yielded 0/72 hits. The most frequent local prediction was Y16 in 64/72 settings. Applying one-to-one assignment to these same local scores also gave 0/72 hits and selected Y16 in 65/72 settings. These variations share observations and are not independent model trials.

Three fresh GPT-6.3 Astra High sessions used a Windows MXC code sandbox with network access disabled, web search disabled, Python and image inspection available. The inputs were the prompt and the same 33 PNGs. All input hashes remained unchanged. All three sessions completed and returned valid numbers within the 90-minute limit.

| Trial | Seconds | Code calls | Web searches | File | Score |
| --- | ---: | ---: | ---: | ---: | ---: |
| 45 | 238.06 | 11 | 0 | Y16 | 0 |
| 46 | 493.86 | 24 | 0 | Y08 | 1 |
| 47 | 147.42 | 10 | 0 | Y16 | 0 |

The two errors selected the same neighbouring traverse. Its resemblance in local comparisons is measurable. The final numbers alone cannot establish which method the model used. These are repeated runs on one survey. Human performance has not been measured.
