# Verifying a mixed storm archive

## What was measured

The five successive KDVN Level II volumes begin at 23:02:21, 23:08:02, 23:13:43, 23:19:06 and 23:24:30 UTC on 21 May 2024. Retain every 360-ray sweep containing velocity in each file and its first 240 range gates. Divide the rays into four consecutive 90-ray sectors, without duplication, gaps or synthetic values. Only the association with the headers is withheld. The scanner notes summarize measured progression bounds for this archive, not general specifications of all radars. One first-sector ID from the actual acquisition fixes global phase and chronology. All other filenames were shuffled. Exact time, tilt and quadrant come from the original record order, independently of wind fitting.

USM00074455 in the NCEI IGRA v2.2 archive is within 100 m of the antenna. Its nominal 22 May 00 UTC sounding was released at 23:05 UTC on 21 May. The release time, not a similarity metric, identifies the target. Launch candidates include qualifying 00 UTC soundings from nominal years 2019–2025, with valid release time, at least 12 usable levels, coverage of 200–5000 m above the antenna and mean speed from 19 to under 29 m/s through 3200 m. The builder converts wind-from directions to components and subtracts antenna altitude (259 m). It interpolates at 100 m intervals and rounds the exported components to 0.01 m/s. No similarity-based filtering of flights or sectors was performed.

## Recovery and diagnostics

The measured velocities and missing gates at adjacent rays determine a useful seam cost. Match outgoing to incoming edges jointly. Verify that all resulting cycles have length four, then treat each rotation as having an unknown quarter-turn. The one-row greedy seam control gets 204/220 edges and one true successor ranks 18th. Global matching gives 220/220 under supports of 1, 3 and 5 rows. The score separation for any changed edge under the one-row assignment is 15.72. This solves only cyclic grouping.

The surviving wind signature is a folded first angular harmonic. Fit it in range bands with each measured speed limit, then compare the resulting direction and speed gradients with candidate flight profiles at effective beam heights. Solve for rotation analytically for each flight, cycle and tilt. The best two flight residuals under the tilt-count relaxation are 2.657 and 3.501 m/s. Relative start bearings are known modulo 90° until the tilt transitions, time progression and one origin tag are applied. Enumerate admissible paths, exploit the falling coverage at the four highest elevations in this storm, and solve a disjoint cover with no reused sector. Physical progression between volumes rules out invalid path pairs.

This case was developed openly on this storm. Timing costs alone put the two best fits close together. The final estimator also includes the independent shape residual for low-angle sweeps sharing a speed code, in units of the 4 m/s robust fit scale. This widens the separation from about 0.068 to 1.679. The reported header labels are unchanged. The optimum is empirical under this estimator, not a proof that turbulent wind equals a balloon trace. Using every second or every third ray for wind fitting also reproduces 220/220 and the same launch. Only the wind fit is subsampled. The seams still use all sector boundaries.

## Rebuild

Download the five files named in NOTICE under one directory. Save the station zip separately. Use Python 3.12, MetPy 1.7.1, NumPy, Pillow and SciPy. From the task root

```sh
python authoring/build.py /data/radar /data/USM00074455-data.txt.zip /tmp/rebuilt
python authoring/check.py
```

The live station archive can change. The packaged profiles freeze the evaluated snapshot. Every Level II file has a checked SHA-256 digest. All PNG sizes are equal. Selecting the first, most central or highest-mean-speed profile without images fails. Even an otherwise perfect table with a uniform guess of the flight has probability 1/174. The strict criterion is one coherent, shared trajectory across all five scans. No individual per-panel recognition score is used to set the acceptance threshold.
