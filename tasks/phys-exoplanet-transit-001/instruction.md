# Recover a transit and resolve four blended stars across six pointings

A telescope was repointed five times during a single observing run. One star tracked throughout the run underwent a complete planetary transit. Use only the observations in `/workspace/assets` to reconstruct the pointing history, identify the tracked sources, separate the light of close visual pairs and measure the transit. The repointings, plate registration and window identities are intermediate steps: you must carry them out from the data to obtain the final measurements, but only the final physical quantities listed under **Answer and scoring** are graded.

## Science exposures

`series.json` is a chronological array of 353 records: `frame` names the image, `t_sec` is its midpoint in seconds since the **start** of the first exposure, and `airmass` is dimensionless. All exposures last 30 s. A segment is a contiguous run at one pointing, numbered 1–6 in time order; the five repointings between segments are not marked in the files and must be recovered from the data.

All images are single-channel 16-bit PNGs. A numbered image has 640 rows and 160 columns. From top to bottom its four 160 × 160 planes are `L`, `8B`, `8D10`, `40000G`. Each plane contains 25 windows of 32 × 32 pixels arranged in a 5 × 5 grid. Read slots in row-major order starting at the top left. The grid is not a sky map. Corresponding windows on all four planes have the same position and orientation.

- `L`, `B` and `D10` are 3 × 3 spatial sums of native detector samples for the light, master bias and 10 s master dark **including bias**, respectively. `G` is a dimensionless, sky-derived illumination response. With storage multipliers removed, the calibrated signal is $(L-3D_{10}+2B)/G$ in ADU per binned pixel.
- If all three calibration windows in one slot are entirely zero, copy those three decoded windows from the preceding exposure at that slot. This lossless repeat encoding never crosses a segment boundary. Light samples are always literal.
- Windows follow the field in discrete crop steps of four binned pixels; the star is not necessarily at the center. Within a segment each slot tracks a fixed source and has its own fixed, unknown square symmetry (quarter turns and/or reflection). At each repointing the subset of sources, slot order and orientations can change.

## Sky catalog and plates

`catalog_sky.json` gives 45 sources, `S01`–`S45`, as tangent-plane coordinates $[\xi,\eta]$ in arcseconds with an arbitrary origin. Each segment tracks **25 distinct IDs** from this catalog. Other stars may appear in a window or plate. The nominal untransformed detector has 0.654 arcsec per binned pixel: a displacement $(u,v)$ in columns and rows maps to $0.654 R(-133.2^\circ)(u,v)^T$ on the tangent plane, with $R$ defined below.

`plate_A.png` through `plate_F.png` are six unordered 1280 × 1280 wide-field images, one per segment. Each combines the central 11 exposures of that segment (for even lengths use the later middle exposure as the center). These are calibrated, smoothed, sky-level aligned, resampled median stacks. The stored intensities are twice the stacked signal rounded to integer units, with zero outside coverage. Use the science exposures, not the plates, for photometry. The plates are not graded directly; register each plate to the catalog to relate the windows of its segment to catalog IDs.

Pixel coordinates $x,y$ increase rightward and downward. Set $\xi'=-\xi$ if the plate is mirrored and $\xi'=\xi$ otherwise. With an unknown translation $b$, the plate geometry is

$$\binom{x}{y}=b+\frac{s}{1.40}R(\theta)\binom{\xi'}{\eta},\qquad
R(\theta)=\begin{pmatrix}\cos\theta&-\sin\theta\\ \sin\theta&\cos\theta\end{pmatrix}.$$

Each plate's segment, parity, angle $\theta$ in $(-180,180]$ degrees and scale $s$ in $[0.78,1.24]$ are unknown; at unit scale one plate pixel spans 1.40 arcsec. Translations and individual window symmetries are not reported.

## Photometry

**Blended pairs.** The tracked primaries S33, S17, S29 and S05 have fainter companions S21, S24, S32 and S27, respectively. The companions are not separately tracked. Resolve both components in two dimensions using the empirical point-spread function (PSF) of stars in the same exposures, allowing for local changes in seeing or PSF width. Report each primary's instrumental magnitude minus that of the isolated standard S07. Use the primary alone, not the integrated blend. For each primary $p$ use **all exposures in segments tracking it**, with the identical set $T_p$ for S07:

$$\Delta m_{p,07}=-2.5\log_{10}\frac{\sum_{i\in T_p}F_{p,i}}{\sum_{i\in T_p}F_{07,i}}.$$

Here $F$ is calibrated, sky-subtracted stellar flux on a common PSF normalization, before atmospheric correction. Segment coadds are acceptable if the sums retain exposure weighting. These are observed instrumental differences, not catalog magnitudes.

**Transit.** Identify the host and measure the effective symmetric trapezoid in its differential light curve over the whole run, accounting for transparency and differential extinction. Report first contact (start of dimming), midpoint and fourth contact (end of recovery) in the `t_sec` system. The two ramps have equal duration. Depth is the positive fractional loss at the flat bottom relative to the contemporaneous out-of-transit baseline, in ppm, not a squared radius ratio.

## Answer and scoring

Write one UTF-8 JSON object to `/workspace/answer.json` (maximum 64 KiB). Replace the placeholders below and do not include ellipses. The object must contain exactly the two blocks shown, with exactly the keys shown: the four deblended magnitude differences and the five transit parameters.

```json
{
  "deblended_mag_diff": {
    "S33_minus_S07": 0.0, "S17_minus_S07": 0.0,
    "S29_minus_S07": 0.0, "S05_minus_S07": 0.0
  },
  "transit": {
    "transit_star_id": "Snn",
    "t_ingress_sec": 0.0, "t_mid_sec": 0.0, "t_egress_sec": 0.0,
    "transit_depth_ppm": 0.0
  }
}
```

**Binary reward:** the host ID must match exactly, and every numeric value must lie within its inclusive absolute tolerance: 0.012 mag per magnitude difference, 420 s per contact, 200 s for the midpoint, and 1500 ppm for the depth. Use finite JSON numbers for measurements, never strings or booleans. Missing, extra, duplicate or whitespace-padded keys are invalid.
