# Rebuild a storm archive

An export has mixed the polar velocity scans of five consecutive radar volumes. Restore one time–elevation table and identify the radiosonde flight made during the observations. Each volume is a scan through the same storm, taking roughly five minutes. The atmosphere evolves between volumes. No duplicate, flipped or missing images occur in the retained set.

## Measurements

Each of the 55 full rotations has been split into four consecutive blocks of 90 rays, starting at the original first ray. The resulting 220 grayscale PNGs in /workspace/s001.png through /workspace/s220.png have been shuffled together. There is no padding or overlap. The last ray in a sweep is one degree short of the first ray's direction and is recorded later in time. Each row is a ray. The first bearing is lost independently for every sweep. Bearing increases clockwise, by one degree per row to within 0.2° of the ideal grid. Columns are slant ranges increasing from 2.125 km in steps of 0.25 km.

Zero is an unavailable gate. Other pixel values p encode the measured radial velocity (p − 128)/2 m/s, positive away from the antenna. Measurements wrap modulo twice the Nyquist speed, with 0.5 m/s quantization. Precipitation, local gradients, weak echoes and velocity folding all affect the observations.

The file /workspace/flights.json contains 174 shuffled balloon profiles from a launch pad within 100 m of the antenna. Exactly one was released between the first and last volume starts. The **1-based** flight index identifies it. Each profile contains 49 [eastward, northward] wind vectors in m/s at 200, 300, …, 5000 m above the antenna. The profiles cover similarly windy conditions. Assume effective Earth radius 8494.7 km. Winds have related vertical structure across these volumes, but a drifting balloon samples different air from the radar.

## Surviving scanner notes

Each volume contributes eleven sweeps in increasing elevation. Approximate elevation settings in degrees are 1.76, 2.37, 3.08, 3.96, 5.05, 6.37, 7.95, 9.97, 12.51, 15.62 and 19.52. Each setting occurs exactly once per volume. The first six settings share one Nyquist speed per volume, either 21.03 or 24.26 m/s. The remaining five use 28.69, 30.97, 33.62, 33.62 and 33.62 m/s respectively.

The head continues to rotate during tilt changes. From one retained sweep to the next **within** a volume, the approximate clockwise advances of the first-ray bearing, modulo 360°, are 27, 85, 27, 27, 27, 33, 35, 36, 40 and 43 degrees. Allow up to 10° deviation on the long gap, 6° on each other step. The long gap includes a low rescan excluded from this export. Between successive volumes the start of the 7.95° sweep advances clockwise along a single arc spanning less than 90° in total. A single surviving log entry identifies s042.png as the first quarter of the first volume's 7.95° sweep. Across adjacent volumes, the first bearing at every fixed tilt advances clockwise by less than 50°. These are physical clues, not extra quantities to report.

## Output

Write a regular UTF-8 JSON file /workspace/answer.json of at most 65,536 bytes with exactly two keys. "flight" is an integer in 1 through 174. "volumes" is a list of five lists in chronological order, each containing eleven lists in increasing elevation order. Each of those eleven lists contains four integer sector IDs in acquisition order, starting with the actual first sector of the sweep. Use the numeric part of the filename as the ID, with each of 1 through 220 appearing once across the whole table. Use JSON integers without decimal points or exponents. Do not use booleans, duplicate keys, extra fields, NaN or infinities. Reward is 1 only for the correct flight and exact table. All other answers, including missing or invalid files, score 0.
