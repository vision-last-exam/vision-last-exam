# Recover a seismic array from anonymous record sections

You have recordings of 19 distant earthquakes from the same 17 stations.
The station names and earthquake labels are gone. Eight site surveys survive,
but even their links to the traces are missing. Recover those links, locate
the other nine stations, and determine the direction to each earthquake.

## Records

`/workspace/panel01.png` through `/workspace/panel19.png` are lossless
2100 × 1649 grayscale seismograms. Each panel contains one earthquake.
The 17 equal strips, **numbered 1 to 17 from the top**, are in the same
station order throughout. Each strip is 97 pixels high. Black ink is
vertical ground velocity, positive up; gray lines mark zero and 5-second
intervals. A strip with no black ink is missing, not a zero measurement.

Time increases to the right at 20 pixels per second, synchronized across
each panel. The absolute start time differs between panels and is unknown.
The traces were bandpassed at 0.045–1.8 Hz, individually scaled and
clipped at the plotting limits. Amplitudes are not comparable between
stations. The window includes the direct compressional (P) wave, expected
near 50 seconds at the map origin. Not all traces show a clean onset:
there is noise, later energy, and some channels have little useful signal.

At this aperture the incident P wave from each event is approximately
planar. Its horizontal travel-time gradient points away from the source,
with magnitude roughly 0.035–0.085 seconds/km, varying with event. Allow
for persistent station delays and departures from a plane due to Earth
structure and wavefront curvature. The targets are surveyed locations and
catalogue directions, not the exact parameters of a fitted plane.

## Reference frame

All locations use one local map in km with x east and y north. It is an
equirectangular projection centered on the reference point, using radius
6371 km and east scale fixed at the reference latitude. All sites are
within 330 km of the origin. Bearings are the initial great-circle
directions **from the map origin toward the epicentres**, clockwise from
north (east = 90°), in `[0, 360)`. No geographic lookup is needed.

These are the eight surveyed sites, in **survey order**, as `[x, y]` km:

```
[-183.752050,  200.392717]
[ 219.656077,  -85.368015]
[ -64.972753,  155.814115]
[  69.604215, -242.860395]
[  54.989594,   60.708093]
[ -77.755721,   72.559137]
[   1.603775,  234.832788]
[ -50.236742, -152.232193]
```

## Submission and scoring

Write `/workspace/answer.json` as a regular, non-symlink UTF-8 JSON file
of at most 65,536 bytes. Use one object with exactly these keys. This is
a schematic; replace placeholders and expand all arrays.

```
{
  "ties": [<row>, ..., <row>],
  "locations": [[<x>, <y>], ..., [<x>, <y>]],
  "bearings": [<degrees>, ..., <degrees>]
}
```

- `ties`: eight distinct integer row numbers (1–17, no decimal point or
  exponent), in the survey order above. Each must be correct.
- `locations`: nine pairs for the **remaining rows in increasing row
  number** after removing the eight ties. The absolute error of each
  coordinate separately must be **≤ 12 km**.
- `bearings`: 19 bearings in ascending panel number. The smaller angular
  distance around the circle must be **≤ 6°** for each.

Location and bearing references are rounded to six decimal places. Entries
must be finite JSON numbers; strings, booleans, nulls, duplicate or padded
keys, missing or extra entries and malformed files are invalid. Reward is
1 only if every requirement passes; otherwise it is 0.
