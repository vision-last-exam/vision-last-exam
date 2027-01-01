# Blind calibration of a seismic array

## Source and rights

This is a new inverse problem on public federal measurements, not a
simulation. The signals are NC.HHZ vertical broadband velocity records.
The [network registration](https://www.fdsn.org/networks/detail/NC/),
[network DOI](https://doi.org/10.7914/SN/NC) and
[archive description](https://ncedc.org/ncsn/) identify the producer as
USGS Menlo Park. [NCEDC](https://ncedc.org/aws-public-dataset.html) is the
archive, not a blanket license for all contributing networks. Only USGS
network NC instruments are used; no Berkeley network, map, site design,
photograph or external plotted image is used. The location source for all
events in [ComCat](https://doi.org/10.5066/F7MS3QZH) is `us`.
See `NOTICE` for attribution, changes, 17 USC 105(a) and the Interior
Department's public-domain statement. The graphics are newly drawn from
instrument observations. No logos, human subjects, video or audio.

`records.json` freezes the exact requests, SHA-256 hashes of response
bodies, station/channel identifiers, ComCat event IDs, origin times,
epicentres, depth, magnitude and catalogue horizontal errors. Preserve its
insertion order: station entries give strip order, `control_sites` gives
survey order and event entries give panel order. All are private authoring
data. FDSN station and data selection services are v1; queries use UTC.
The archive returned 100 Hz, azimuth 0, dip −90°, M/S response units for
these channels. For sites crossing equipment epochs the coordinates agree.
The original queries included a larger candidate network; `build.py` uses
only the named 17 channels (including location codes).

The starting pool covered 24 large, geographically diverse teleseisms
and 22 stations. Selection considered coverage, aperture, usable P energy,
failure of some individual lags but recovery of the wavefront, and stability
against independent targets. This is a curated challenge, not a random
sample or a claim of accuracy on arbitrary earthquakes. To reproduce the
permutations, use Python 3.12 `random.Random(9683071524)` and shuffle the
following three lists in succession with the same generator:

```
AFD BBGB GBB GDXB GWKB JCD JLO KCPC KMR LDH LTC MCUC MDPB MHD NMTB NSM PMPB
KMR LDH PMPB MDPB JCD AFD GWKB GBB
us6000rtdt us7000qx2g us6000qw1a us6000quy1 us7000qd1y us6000q41n us6000q3nw us7000pntq us6000pxvx us7000pcdl us6000pjny us7000nzf3 us7000nr0v us7000n9dt us7000n7n8 us6000nith us7000n05d us6000n8tq us6000pfw7
```

## Rebuild and independent references

From the task directory, use fresh paths outside the task. Network access
is for the authoring rebuild only. The raw waveform batches total 7,598,080
bytes. `--verify-catalogues` also checks original bulk response hashes and
every selected field against those responses. These live catalogues can
change as events or station histories are revised; omit that flag to use
the frozen extracts. Waveform hashes are always checked, including cached
files. Investigate any re-packing or revision rather than silently
substituting newer data.

```sh
uv run --no-project --python 3.12 --with obspy==1.5.2 --with numpy==2.5.5 \
  --with scipy==1.18.1 --with pillow==13.0.0 --with requests==2.34.2 \
  python authoring/build.py /tmp/nc-cache /tmp/nc-rebuild --verify-catalogues
diff -rq /tmp/nc-rebuild/environment/assets environment/assets
cmp /tmp/nc-rebuild/tests/gt.json tests/gt.json
```

The nominal phase used to select windows was the first `P` from ObsPy
TauP `iasp91` at catalogue depth and spherical distance to (38.4° N,
121.6° W). Each 175 s batch starts 65 s before the predicted arrival
floored to whole UTC seconds. Its URL freezes those endpoints. There is
no station-specific centering, synthetic delay, rearrangement in time,
phase label or waveform substitution. The build detrends and tapers 5%
at each end, applies a four-corner zero-phase 0.045–1.8 Hz Butterworth
filter, then linearly samples UTC offsets 15.00 through 119.95 s in 0.05 s
steps (columns 0–2099). Each 97-pixel strip has centre 48; the absolute
99th percentile maps to 38 pixels, clipped at 46. Gray grid and zero lines
are distinct from the black trace. Missing or gapped records are blank.

`reference()` uses only the original station inventory and ComCat
parameters, never the waveforms, phase predictions or oracle. Row identities
come from intact miniSEED headers before rendering. For radius 6371 km,
site x is longitude difference in radians times radius and cosine of the
reference latitude, y is latitude difference times radius. The source
bearing is the initial spherical great-circle azimuth at the reference
point, not the apparent array azimuth. Catalogue locations are independent
of this timing fit; this does not assume that a global catalogue excludes
all NC observations. The selected distances span 30.70°–91.40° and ComCat
horizontal errors span 3.70–10.13 km. Even assigning the entire quoted
error transverse to the path gives a first-order angular scale of at most
0.104° (`error / (R sin distance)` in radians). This is a scale estimate,
not a hard statistical bound. Six-decimal target rounding contributes
at most 0.0000005 in either unit.

The rebuild from cached source responses matched all PNGs and `gt.json`
byte for byte. The 19 grayscale 2100 × 1649 PNGs total 924,404 bytes;
SHA-256 of their concatenated file bytes in ascending order is
`fbcd3730c6b2db4b4e7ac887bd057f0b30fdb7349d4e24170622d8fdec2181d3`.
Only IHDR/IDAT/IEND chunks are present. PNG compression is lossless; fps
is not applicable. The public image contains only the records and grid.

## Why the inverse problem closes

Zoom resolves ink, not the lost station names, unknown phase associations,
source directions or station delays. There are 317 live traces (six
missing), 665,700 plotted sample columns and 2,489 within-event pairs.
Several events have very similar incident directions. No common time
zero, universal first extremum, single reliable reference trace or known
source direction is supplied. In particular, prominent later oscillations
can correlate at the wrong cycle. Manual work would have to reconcile
subsecond delays across hundreds of strips, reject inconsistent arrivals,
and solve both the site geometry and incident directions. This is a
workload argument and measured baseline evidence, not a human trial.

The oracle reads only public PNGs and the control list from the prompt.
Black-ink centroids give signed traces. Correlating the tapered coherent
0.055–0.45 Hz band, then enforcing pairwise lag consistency, gives an
event-by-station delay matrix. To first order its entries are event offset
plus station static plus the dot product of horizontal slowness with
position. Robust double centering and repeated rank-two fits accommodate
missing data and cycle mistakes. The first three singular values after
robust completion are 118.81, 49.12 and 2.18 seconds. Median and p90
absolute fit residuals are 0.093 and 0.309 s; 16 exceed one second.

The two station factors determine the map up to an affine transform.
For the recovered orthonormal station embedding the oracle minimizes
the Frobenius norm of residuals from mapping surveyed positions to
assigned rows. Partial least-squares costs are lower bounds on every
extension. Branch and bound thus covers all 17P8 = 980,179,200 injections,
including reflections, with unique best cost 0.039184 and second cost
0.054599. This uniqueness claim is for the stated objective on these
images, not a theorem for arbitrary 3-D Earth models. Inverse calibration
locates the other stations. The smallest pairwise map separation in
maximum-coordinate norm is 26.074 km: two ±12 km acceptance boxes cannot
overlap. A uniform blind tie guess alone succeeds with probability
1/980,179,200.

Negative fitted gradients point back toward sources. Where median timing
residual exceeds 0.5 s the oracle instead evaluates all pair correlations
at common trial slownesses (0.035–0.085 s/km, 0.001 steps) and bearings
(1° steps). This can recover energy hidden by wrong single-pair peaks.
On all 19 panels, the best such beam beats every direction more than 10°
from it by at least 0.1855 in mean normalized correlation. Beam-only
directions are within 5.002° of all catalogue references. No sign ambiguity
remains because the displayed time axis has a known direction.

## Offline checks

Run from this task directory, optionally passing an existing temporary
parent directory to `check.py`. It creates and removes a disposable copy
of the public workspace and invokes both shell entry points.

```sh
uv run --no-project --python 3.12 --with numpy==2.2.6 --with scipy==1.15.3 \
  --with pillow==11.2.1 python -B authoring/check.py
```

Native Python 3.12, both the pinned runtime packages and the source-build
NumPy/SciPy/Pillow versions, produced the following results:

- Oracle 1, nop 0. All 42 invalid cases exited normally with 0 reward.
  Twelve numeric boundary cases include exact positive/negative limits and
  decimal excesses of 1e−44. Exactly 65,536 bytes passed; one more failed.
- Exact ties, maximum coordinate error 7.686 km, maximum circular error
  3.440°. All 19 leave-one-event-out fits recovered the same ties and
  stayed within 7.806 km per coordinate.
- A time column is 50 ms, about 0.59–1.43 km along an incident ray at
  the given slownesses. Twelve seeded independent ±1/0-column lag
  perturbations kept all ties correct and errors below 7.872 km and 3.700°.
  The limits allow for station effects, curvature and phase selection,
  not just pixel quantization. A 6° turn at 0.05 s/km moves the wavefront
  by about 1.05 s over a 200 km transverse baseline.
- Text-only default 0; shuffled event order 0. Even granting all true
  positions and ties, largest absolute peak recovered 7/19 bearings,
  single-reference correlation 17/19, independently shuffled timing rows
  1/19. Dropping the beam rescue gave 18/19. All scored 0.

The repository validator passed with no warnings. Harbor 0.31.0 with Docker
on Linux arm64 independently returned oracle 1 and nop 0. The PR description
reports the separate blind model trial. Human review remains pending.

## Distinction from other tasks

The v0.2 tree and open issue/PR search were checked on 2026-12-28.
`geo-blast-distance-001` uses a visible event and audiovisual propagation
delay; here no source time or distance is observed or requested.
`geo-shaketable-drift-001` measures periodic structural response and
`geo-multicam-layout-001` matches photographs to known plan pins.
[Spatial DOA](https://github.com/vision-last-exam/vision-last-exam/pull/217)
concerns microphone rotation and audio-video synchronization; the
[sonar proposal](https://github.com/vision-last-exam/vision-last-exam/pull/176)
matches calibrated optical and sonar views. Here there is no audio,
second imaging modality or surveyed array layout to register directly.
The core ambiguity is the joint unknown seismic travel-time field and
receiver geometry, with an unordered, incomplete set of survey controls.
