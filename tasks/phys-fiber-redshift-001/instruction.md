# Redshifts from a fiber spectrograph

Recover the dimensionless spectroscopic redshift `z` of each of these 24 galaxies:

```
A03 D01 D05 B21 B12 D00 A04 A22 A14 C05 A05 B20
C22 A19 B09 C12 C07 B16 B22 D13 C18 B06 D19 B10
```

All targets have `0.02 ≤ z ≤ 0.53`. Some have conspicuous nebular emission;
others are dominated by stellar absorption. Do not assume an ordering or a
common redshift for nearby fibers.

## Detector images

`/workspace/assets/{bundle}_{arm}_{exposure}.png` contains 16 grayscale
16-bit CCD crops, 216 columns by 3840 rows. Bundles are `A` through `D`;
the blue and red camera arms are `b` and `r`. Each `arc` image is a comparison
lamp exposure and its corresponding `sky` image is the on-sky observation
**including the galaxies**. Convert an unsigned pixel code `p` to a linear
detector signal with `8 sinh((p − 24576) / 4000)` in floating point. The
images have not been straightened, sky-subtracted or flux-calibrated.

Pixel centers are zero-based from the top left. Wavelength increases downwards.
The main bundle in each lamp image is the uninterrupted group of 25 spots at
a bright lamp line, spaced about 7.3 columns apart. Ignore any fragments of
neighboring bundles across a wider gap. The two digits of each target label
are its fiber index **00 to 24 from left to right within that group**. Index
order is preserved through both arms and exposures. Fibers curve, lamp-line
rows vary across the bundle, and the spectrograph can drift slightly between
exposures. Other fibers can contain stars, sky, galaxies or very little light.
Sky lines, particle strikes and detector defects can be brighter than the targets.

## Calibration information

All wavelengths here are in vacuum Å. Approximate positions of the lamp-line
groups are given by the nominal camera models below (`y` in rows, `λ` in Å).
The errors can be tens of rows; use the images for precision calibration.
These lists contain selected prominent lines, not every lamp feature.

- `b`: with `d = λ − 4359.5`, `y ≈ 1346 + 1.654 d + 0.000044 d²`.
  Lamp lines: 3651.2, 4047.8, 4359.5, 4679.5, 4801.3, 5087.2, 5462.3, 5771.3.
- `r`: with `d = λ − 7034.4`, `y ≈ 2698 + 1.930 d + 0.000067 d²`.
  Lamp lines: 5792.3, 5854.1, 5946.5, 6031.6, 6144.8, 6268.3, 6404.1,
  6508.4, 6600.8, 6680.1, 6718.9, 6931.4, 7034.4, 7175.9, 7247.2,
  7386.1, 7441.0.

Atmospheric emission includes 5578.9, 6302.0 and 6365.5 Å where covered.
For galaxy features, the barycentric correction for this observation is
`1 + z ≈ 0.999940 × λ_observed / λ_rest`, with the observed wavelength on
the detector's local vacuum scale. Relevant approximate rest wavelengths:

- Emission: [O II] 3727.1/3729.9, [O III] 4960.3/5008.2, [N II] 6549.9/6585.3,
  [S II] 6718.3/6732.7. The longer [O III] and [N II] components are typically
  about three times stronger than their respective shorter components.
- Hydrogen (emission or absorption): 4102.9, 4341.7, 4862.7, 6564.6.
- Absorption: Ca II 3934.8/3969.6, G band near 4305, Mg near
  5168.8/5174.1/5185, Fe near 5271, Na near 5891.6/5897.6.

Features may blend, disappear in noise or lie outside the recorded bands.
The strongest individual peak need not belong to the galaxy.

## Output and scoring

Write a regular file (not a symlink) at `/workspace/answer.json` containing a
single UTF-8 JSON object of at most 65,536 bytes, mapping every listed target ID
to its redshift, e.g.
`{"A03": <number>, "D01": <number>, ...}`. Use exactly those 24 keys once
each, with no extra keys or key padding. Values must be finite JSON numbers,
not strings, booleans or null. Invalid or missing submissions score 0.

Reward is 1 only if **all 24** values satisfy `|z − z_reference| ≤ 0.00060`
against the full spectroscopic reduction, inclusive with no rounding;
otherwise it is 0.
