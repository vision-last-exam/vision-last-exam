# Two-arm fiber cross-identification and redshift inversion (0.2.0)

This revision retains the same 24 galaxies, the original blue CCD inputs
and the same inclusive redshift tolerance. The red camera is now supplied
as anonymous calibrated strips. The correspondence is itself scored.
No targets were substituted or removed in response to matching errors.

## Source, rights and transformations

DESI Collaboration, [Data Release 1](https://ui.adsabs.harvard.edu/abs/2026AJ....171..285D/abstract),
spectroscopic production `iron`, spectrograph 0, observing night 20210507.
The [DESI data license](https://data.desi.lbl.gov/doc/acknowledgments/)
explicitly permits redistribution, modification and commercial use under
CC BY 4.0. `NOTICE` preserves attribution, required acknowledgments, changes,
technical citations and the [full license](https://creativecommons.org/licenses/by/4.0/legalcode.txt).
No people, overlays, identifying FITS headers, audio or synthetic scenes.

All source paths below append to
`https://data.desi.lbl.gov/public/dr1/spectro/redux/iron/`:

- `preproc/20210507/00087539/preproc-b0-00087539.fits.gz` and
  `preproc/20210507/00087539/preproc-r0-00087539.fits.gz`:
  first short comparison-lamp exposure of the nightly arc series. HTTP byte
  range 0–58999999 inclusive per file.
- `preproc/20210507/00087599/preproc-b0-00087599.fits.gz` and
  `preproc/20210507/00087599/preproc-r0-00087599.fits.gz`:
  simultaneous science exposure of bright-program SV3 tile 497, approximately
  520 s. Range 0–67999999 per file. The [exposure log](https://data.desi.lbl.gov/public/dr1/spectro/redux/iron/exposure_tables/202105/exposure_table_20210507.csv)
  distinguishes the science and lamp observations.
- `tiles/cumulative/497/20210507/redrock-0-497-thru20210507.fits`:
  entire 475,200-byte file. The catalog is used only for authoring and verification.
- Audit only: `exposures/20210507/00087599/psf-b0-00087599.fits`,
  `exposures/20210507/00087599/psf-r0-00087599.fits`,
  `exposures/20210507/00087599/psf-z0-00087599.fits` (complete) and
  `preproc/20210507/00087599/preproc-z0-00087599.fits.gz` (bytes 0–67999999).

`build.py:HASHES` pins SHA-256 of each exact downloaded range, not the remainder
of the gzip file. `calibration.py:HASH` pins the complete PSF files. The byte
prefixes decompress far enough for all requested rows. No online dependency
exists at solve or grade time.

The inputs start from primary detector images (preprocessed, before fiber
extraction or sky subtraction). For each camera take rows `[0,3840)` and 216
columns `[center-108, center+108)` and use the same region in lamp and science:

- A: original fibers 0–24; blue/red centers 216/204.
- B: 475–499; centers 3860/3860.
- C: 50–74; centers 603/591.
- D: 425–449; centers 3475/3475.

The public two-digit offset adds to the first fiber. `build.py` shuffles
bundle aliases and then the requested labels with Python seed 190378.
It encodes `round(24576 + 4000 asinh(signal/8))` as unsigned 16-bit grayscale
with no clipping. Blue crops are unchanged. The maximum code error is
0.5 count, i.e. an asinh-coordinate error of 0.000125, about 0.001 linear
unit near zero. Eight 216×3840 and one 168×3580 PNG, 13,274,825 bytes;
only IHDR/IDAT/IEND chunks. Frame rate does not apply to still exposures.

The red camera has no public detector address, lamp chart or bundle label.
`build.py:red_strips` decodes the same intermediate 16-bit CCD codes as
in the original export. The lamp-only fits in `solution/invert.py:calibration`
provide instrument geometry; no galaxy fits, catalog shifts or model answers
are used to calibrate the strips. Sharp positive excursions above 2.5 times
the nonnegative 5×3 median plus 24 are replaced by that median. Sample the
nearest column and three neighbors each way; interpolate each track linearly
onto 5710–7499.5 Å in 0.5 Å steps. Subtract the median over all 25 fibers
within each original bundle at each wavelength and relative column. An
earlier exploratory export interpolating both axes before cleaning did not
recover all pairs. The delivered version cleans before interpolation and
retains the seven samples separately. This is a processed sensor export,
not a second raw CCD crop or a claim of calibrated physical flux.

An independent Python shuffle (seed `0x302C97F5F7392D4EE241FD91414EADE0`)
assigns strip numbers 1–24 to the already fixed target list before scoring.
Concatenate the strips in that order and encode with the same intensity law.
The label is the **export slot**, determined by that transaction and the
physical fiber record, not the inverse fit. Neither shuffle seed nor source
addresses are shipped in the solver's environment. A development permutation
using a date was discarded to avoid a calendar guess. The same exposures
and previously disclosed selection limits apply; this is not a new holdout.

## Full-record truth and independent checks

The target is the survey's spectroscopic redshift, not a distance inferred
from a cosmological model. `build.py` joins fiber to TARGETID in FIBERMAP,
checks the matching exposure in EXP_FIBERMAP and takes REDSHIFTS.Z by
TARGETID. It prints the exact sample IDs, redshifts and errors. These are
pre-existing DESI measurements (Redrock 0.17.0, galaxy template 2.6) from
the full three-arm reduction, not estimates from the PNGs or oracle.
All 24 have `SPECTYPE=GALAXY`, zero ZWARN and COADD_FIBERSTATUS, DELTACHI2
at least 435 and reported ZERR below 0.000100. The same exposure contributes
to both products: this is a separate **full-record reduction**, not a second
night or a claim of statistically independent noise. Samples were curated
for recoverability with distinct intervals, competing absorption/emission
systems and usable support after truncation. Performance on these examples
is not an estimate of survey completeness.

The z camera is entirely withheld. As a corroboration only, `calibration.py`
extracts it separately using the released science PSF and a five-column box,
removes the continuum and median bundle spectrum and smooths at 1.5 Å sigma.
Of 13 emission-winning targets, 10 have predicted H-alpha well within the
7500–9600 Å test band. In a ±4 Å window about each catalog prediction, the
peak offsets range from −3.12 to +0.54 Å, with peak/local robust scale
ratios 5.0–40.2 (rounded). This targeted check is not a blind significance test.
The withheld observations never enter the public-input solution.

## Calibration, uniqueness and error budget

The approximate lamp atlas and nominal row priors were obtained from common
arc peaks on the DESI exposure calibration scale, rounded to 0.1 Å and
approximated with one quadratic per camera. They contain no galaxy
measurements. The barycentric factor is `1 + v/c` with `v ≈ −18.03 km/s`
(Astropy radial velocity correction at MJD 59342.27162233 plus half of
519.627 s, tile center 194.881°, +24.683°, longitude −111.59989°, latitude
+31.96403°, elevation about 2.1 km). Only the rounded factor is needed.

On blue the oracle finds the 25-spot lattice at each fiducial, rejects sharp local
defects, fits each fiber's column and vacuum wavelength as functions of row,
then extracts cross-trace profiles in the other exposure. It suppresses
particle hits and, after rectification, estimates shared narrow sky features
across fibers. Red uses a centered seven-pixel weighted profile and local
continuum subtraction. Each blue spectrum below 5710 Å is combined with
each red strip at and above 5710 Å. It tests both broad stellar absorption and narrow nebular
emission over 10,201 shifts with a penalty for an isolated bright peak.
Matching [O II] alone or mistaking a sky residual for [O III] can favor a
different redshift; multiple lines of the right sign and width break the alias.

- Against exposure-specific XTRACE/YTRACE Legendre models on every used row
  of 200 traces, maximum deviations were 0.395 pixel or less across-trace
  and 0.507 Å or less spectrally. Sampling is about 0.494–0.621 Å/row.
  At the shortest template wavelength, adding a whole row and the maximum
  calibration discrepancy corresponds to `Δz < 0.000304`; a half grid step
  is 0.000025. Combined with the catalog's largest formal error this remains
  below ±0.00060. These are scales, not a bound on all astrophysical offsets.
- For each of the 576 edges retain the best common shift score. Maximize
  the sum over a bijection. Forbid each chosen edge in turn and optimize
  the remaining graph anew. Every distinct matching misses at least one
  chosen edge, so the best of the 24 restricted optima is the exact
  runner-up, including changes along cycles of any length. The gap is
  0.84264 score units. A uniform absolute perturbation below 0.84264/48
  on every edge cannot change this winner. This is a conditional bound
  on the statistic, not a noise confidence interval.
- The best matching agrees with all 24 held-out export assignments. On
  those edges the smallest gap to any grid value outside the catalog
  tolerance is 0.32893 or greater. Median absolute error is 0.00007372,
  maximum 0.00028274. The minimum catalog separation is 0.00128714.
  These tests certify a unique assignment and within-tolerance shifts
  for this measured objective, not uniqueness over arbitrary galaxy spectra.
- Magnification cannot straighten the curved traces or separate weak
  lines from sky remnants. Inspect the 25 blue lamp spots near row 1346,
  the common atmospheric feature near 5578.9 Å across blue science fibers,
  and the seven-column strip boundaries around red rows 1184–1311, where
  residual atmospheric features may recur. A repeated sky line is not
  enough to identify the correct galaxy. This is not a human-subject study.

## Reproduction and controls

From this task directory, use a cache outside the repository. Rebuilding
replaces generated PNGs (including removal of superseded red bundle PNGs)
and `tests/gt.json`. Run in a clean copy with Python 3.12:

```sh
science() {
  uv run --no-project --python 3.12 --with astropy==8.0.3 --with requests==2.34.2 \
    --with numpy==2.2.6 --with scipy==1.15.3 --with pillow==11.2.1 python -B "$@"
}
science authoring/build.py /tmp/desi-cache
science authoring/calibration.py /tmp/desi-cache
science authoring/check.py /tmp/desi-cache
```

The first two use public archives or cached files; `check.py` itself is
offline and only needs the solver packages. It exercises the actual shell
entrypoints in a temporary workspace. Oracle 1, Nop 0; 39 malformed/wrong
inputs, a symlink, the byte limit, reordered keys and both sides of both
inclusive decimal boundaries are checked. The independent source rebuild
matched all nine PNGs and `tests/gt.json` byte for byte.

- Text-only order and midpoint: 0/24. A random bijection has probability
  `1/24!` even given all correct redshifts. Correct shifts with a cyclic
  reassignment: 0/24 joint answers.
- Independent maxima reuse strips and get 17/24 pairs. Ordering the two
  independently estimated lists by shift gives only 3/24 matches. Even
  with pairing supplied, blue alone recovers 20/24 shifts and red 13/24.
- `check.py` also changes red aperture weights and permutes the red strips
  again; see `CONTROL_RUN.txt` for the literal outcomes. No partial credit.

## Position and review status

D01 Physical Sciences, III. Super-Decoding: optical instrument inversion.
This is an in-place revision of the existing task. Unlike
[transit photometry](https://github.com/vision-last-exam/vision-last-exam/pull/208)
or [solar magnetograms](https://github.com/vision-last-exam/vision-last-exam/pull/314),
the inference is neither temporal photometry nor field-map recovery.
Unlike [diffraction indexing](https://github.com/vision-last-exam/vision-last-exam/pull/9)
or [hologram refocusing](https://github.com/vision-last-exam/vision-last-exam/pull/21),
the lattice is a comparison-lamp calibration, not the answer. There is
no proper-motion matching, audio or plotted spectrum. The scientific
contribution here is the new cropped two-arm inference problem, not the
original data or DESI pipeline.

GPT-6.3 Astra assisted with design, coding, testing and writing. Harbor
0.31.0 on Linux arm64 Docker scored Oracle 1 and Nop 0. The model trial is
reported separately in the submission description. Human review is pending.
