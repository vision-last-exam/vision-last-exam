# Author notes for Lost over Bennu

## What is measured

An optical map records reflectance and shadows. OLA independently measures
range. Both products depend on geodetic control. The challenge is to recover
the location and heading of a thin strip from only three samples across its
width. An optical feature may be a boulder, its shadow or a change in albedo.
A rotated swath also changes the apparent illumination in swath coordinates.

The reference is the location used to sample the gridded laser data. It
does not come from matching images, from the reference solver or from an
estimate of the spacecraft trajectory. These are constructed footprints
on a single real site. Overlap and common registration errors mean the 24
trials should not be interpreted as independent navigation experiments.

## Rebuilding from the archive

Use the direct links in ../NOTICE. Save the TIFF, FITS and FITS XML label
as bennu.tif, tile.fits and tile.xml in a separate directory. From a fresh
copy of the task root, run the following with RAW set to its absolute path.
The build overwrites the derived rasters and reference file.

    manifest="$PWD/authoring/sha256.txt"
    (cd "$RAW" && sha256sum -c "$manifest")
    python authoring/build.py "$RAW"
    python authoring/check.py

The build was tested with Python 3.12, NumPy 2.4.4, rasterio 1.5.2,
astropy 8.0.2 and OpenCV 4.13.0. All 25 PNGs and gt.json matched byte
for byte on a separate build. The label is for inspecting plane definitions.
Only the 25 PNGs enter the task image.

1. Extract the optical window with column and row offsets 23900 and 7120.
2. Read latitude, east longitude and radius in km from the first three
   planes of the OLA tile. Use the mosaic's equirectangular projection with
   250 m reference radius, longitude origin 180 degrees, upper left corner
   (-785.4, 392.7) m, and 0.05 m pixel pitch. Shift by half a pixel to
   address pixel centers. Distances are projected map distances.
3. Accumulate radius in mm with bilinear weights. Normalize by the
   accumulated weights and fill cells below weight 0.01 with OpenCV
   Navier-Stokes inpainting, radius 3. Resampling the fill mask like the
   height field gives about 0.72% mean interpolation weight on filled
   cells across the queries and at most 2.91% for one query.
4. Draw integer centers from [520,1079] by [460,1009] in the covered
   interior, with uniform headings and a fixed seed. Sample a 49 by 257
   grid using bilinear interpolation. Subtract its median, round to mm,
   add 32768 and retain rows 0, 24 and 48. No samples saturate.
   Record the two ends of row 24 to four decimal places in the reference file.

## Scoring and controls

The 16 pixel radius is 0.8 map meters. A pilot comparison of optical
texture with modeled shading suggested a residual displacement of roughly
9 pixels. A dense control using all 49 rows located 24 of 24. The sparse
configuration and threshold were selected during development, before
the model runs. The first four-track pilot was comparatively easy for models that finished.
Increasing the cross-track spacing to 24 pixels makes interpolated normals
unreliable between tracks. The original solver did poorly on this input.

The reference uses a directional Fourier filter inspired by a successful
four-track pilot submission. It approximates relief by shifting the phase
of local image texture along an estimated lighting axis. It searches every
2 degrees on a reduced atlas using three sparse lines, then refines the
top 48 proposals in half-degree steps. It combines relief agreement with
a slope versus brightness check. A soft prior favors the middle of the
atlas. These are development choices tuned on this site. No swath labels
or source products are read at inference. The solver found 21 of 24 in
Harbor. P07, P10 and P20 matched other terrain. See oracle.json.

The two endpoint tests are inclusive and ordered. Three missed swaths are
allowed, but every entry must be well formed. The check script exercises
this boundary, malformed submissions and a fixed horizontal line through
the map center for all queries (0/24). For a fixed heading, the first
endpoint of any pixel-blind guess constrains the center to at most 33 by
33 integer locations out of 560 by 550. This gives a per-query upper bound
of 0.354% under the sampling distribution, even before testing the other
end. For independent draws a union bound for the task is
C(24,21) times (1089/308000)^21. This is a design calculation. Published
answers and the generator must be withheld from the solver.

## Blind evaluation protocol

Each model received the exact instruction and a fresh offline container
with the original assets and the task's Python environment. The harness
offered a shell (120 seconds per command, 6000 output bytes) and an optional
image viewer. Models could also process the original PNGs directly in code.
The external Responses gateway was asked for high reasoning effort and
priority service. The first runs had 85 turn indices. The harness could
retry the last index twice. The longer gpt-6.2-sol retry had 160 indices.
A file recovered at the limit is explicitly flagged as turn_limit.
It is scored separately from final submissions. These are individual
gateway runs. The underlying model identities are not independently
attested. Service tiers are recorded as returned.

The evaluation file includes input hashes, final predictions, per-endpoint
errors and usage as returned by the gateway. Run the check script to rescore
the predictions offline. A failed request, an unfinished run or a missing
submission does not count as a localization failure.

## Error analysis

For each valid file we also recomputed distances from the coordinates with
Python math.dist. The official grade always uses 16 pixels. The 20-pixel
column tests sensitivity to the tolerance. The last column counts swaths
with at least one endpoint more than 100 pixels away.

| Model ID | Stop | Within 16 | Within 20 | Over 100 |
| --- | --- | ---: | ---: | ---: |
| gpt-6-astra | final | 20 | 21 | 3 |
| gpt-6.3-astra | final | 23 | 24 | 0 |
| gpt-6.2-astra | final | 24 | 24 | 0 |
| gpt-6-sol | turn_limit | 6 | 6 | 18 |
| gpt-6.2-sol | turn_limit | 18 | 18 | 6 |
| gpt-6.2-sol | final | 19 | 19 | 5 |

The gpt-6-astra run searched rotations, calibrated brightness against slope
and compared overlapping profiles. It completed without any command
timeouts. Its worst endpoint errors on P02, P10 and P15 were 332, 731
and 432 pixels. The respective heading errors were 41, 93 and 123 degrees.
These poses select different terrain. On P04 the midpoint was only
11 pixels from its target, but a heading error of 3.5 degrees put one end
18.5 pixels away. This last miss determines the binary result.

The first gpt-6.2-sol file had six large mismatches and was recovered at
the turn limit during further search. It is excluded from evidence based
on completed runs. The gpt-6.1-sol run exhausted the turn budget without
creating an answer and has no score in this table.

The fresh gpt-6.2-sol retry returned a final answer after 117 responses,
with no command timeout. It used optical and slope comparisons and tried
to reconcile crossings between swaths. All five misses (P02, P06, P10,
P15 and P18) have a worst endpoint error above 320 pixels. P06 had a
heading error of only 5.9 degrees but a center displacement of 677 pixels.
For P02, P10 and P15, the heading errors were about 121 degrees. Both
this run and gpt-6-astra selected distant false matches for these three
swaths. The reference solver and gpt-6.2-astra recovered all three.

These are individual attempts on a selected site. They document a
specific failure mode and do not estimate a population pass rate.

The gpt-6-sol attempt also reached the turn limit, leaving a 6/24 file.
The gpt-5.6-sol attempt ended on a gateway error without an answer. Neither
is counted as a completed model failure.
