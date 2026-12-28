# Two-arm fiber redshift inversion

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

Only the primary detector image (preprocessed, before fiber extraction or sky
subtraction) is used. Rows `[0,3840)` are unchanged. For each camera, take 216
columns `[center-108, center+108)` and use the same region in lamp and science:

- A: original fibers 0–24; blue/red centers 216/204.
- B: 475–499; centers 3860/3860.
- C: 50–74; centers 603/591.
- D: 425–449; centers 3475/3475.

The public two-digit offset adds to the first fiber. `build.py` shuffles
bundle aliases and then the requested labels with Python seed 190378.
It encodes `round(24576 + 4000 asinh(signal/8))` as unsigned 16-bit grayscale
with no clipping. No interpolation or drawing. The maximum code error is
0.5 count, i.e. an asinh-coordinate error of 0.000125, about 0.001 linear
unit near zero. Lossless PNG, 16 × 216×3840, 24,158,319 bytes (23.04 MiB);
only IHDR/IDAT/IEND chunks. Frame rate does not apply to still exposures.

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

The oracle finds the 25-spot lattice at each fiducial, rejects sharp local
defects, fits each fiber's column and vacuum wavelength as functions of row,
then extracts cross-trace profiles in the other exposure. It suppresses
particle hits and, after rectification, estimates shared narrow sky features
across fibers. It tests both broad stellar absorption and narrow nebular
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
- The observed median absolute error is 0.00007372 and maximum 0.00028274.
  The smallest separation between catalog values is 0.00128714, so no
  acceptance windows overlap. In the oracle statistic the smallest gap to
  another local peak more than 0.0015 away is 1.74301 (B22, competing
  shift 0.33645); even counting shoulders, the smallest gap outside the
  accepted interval is 0.25368. These are empirical score differences,
  not posterior probabilities or a proof over arbitrary source spectra.
- Magnification cannot integrate the missing contrast or straighten a trace
  bending up to 19.1 columns across several fiber pitches. For the 11
  absorption-winning targets, 43 of 66 individual samples at the first six
  stellar features have magnitude below one local scale even *after*
  extraction and sky suppression (`check.py`). The inference depends on
  aggregating the profile across rows, wavelengths and detectors. This is
  quantitative difficulty evidence, not a human-subject study.

## Reproduction and controls

From this task directory, use a cache outside the repository. Rebuilding
overwrites only generated PNGs and `tests/gt.json`. In a shell:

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
entrypoints in a temporary workspace. Native results: oracle 1, nop 0;
symlink rejected; 25 malformed/wrong inputs and six exact/inside/outside
decimal boundary probes passed. Requantizing every exposure to 12 bits
still gave 24/24. All of the following scored 0 under the real verifier:

- Text-only prior midpoint, cyclic reassignment and shuffled wavelength
  samples: 0/24 each. Independent uniform guesses over the stated interval
  pass with probability `(0.0012/0.51)^24 ≈ 8.3e-64`.
- Strongest smoothed peak interpreted as [O III] 5008.2: 2/24.
  Emission-only templates: 15/24; absorption-only: 12/24.
- Blue alone: 20/24; red alone: 12/24. Fixing fiber columns: 12/24.
  A common linear wavelength law per bundle/arm: 0/24.
  Omitting particle rejection and clipping: 18/24.
  Omitting common sky suppression: 13/24.

## Position and review status

D01 Physical Sciences, III. Super-Decoding: optical instrument inversion.
Checked the v0.2 task directory and open issues/PR titles. Unlike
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
