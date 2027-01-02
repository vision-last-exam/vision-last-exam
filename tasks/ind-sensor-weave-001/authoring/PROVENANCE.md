# Reconstructing sensor addresses, not camera identity

## Full-record evidence and rights

One real photograph of a porch, [raw.pixls.us](https://raw.pixls.us/) item
1178, Fujifilm X-T20 DSCF0527.RAF (14-bit, compressed, 3:2, catalog date
2017-03-08). [Direct download](https://raw.pixls.us/getfile.php/1178/nice/Fujifilm%20-%20X-T20%20-%2014bit%2014bit%20compressed%20%283%3A2%29.RAF).
The record-specific CC0 1.0 declaration and original hash are reproduced in
`source.json` from [the catalog](https://raw.pixls.us/json/getrepository.php).
See `NOTICE` for license terms and changes. RAF SHA-256:
`a23045101b2912e64f154100d646c228c0d16585d21e95e0d1a006e537f7784c`.

No image was synthesized. We use a controlled readout experiment, not a
claim about a hardware malfunction or the device's internal bus. LibRaw
0.22.2 supplies the undemosaiced 6032 × 4028 visible raster, RGB index
layout and black point. In this single exposure the sampled bounds are
x=180…3179 and y=492…3443, inclusive, relative to its stored visible raster.
There is no face or identifying tag in the distributed tiles. No rotation
by EXIF, tone mapping, color interpolation, resizing or clipping is applied.
These are spatial samples, not independent cameras, frames or time points.

The fiducial tile is at (240,528). Address the original pixel using the
formula in the prompt plus that origin. The recorded color site, the first
and last addresses on each parity, and each first row are retained in
`addresses.json`. Integer division of those endpoint addresses by the
stride, together with the sign of their difference, gives the original
read window and scan directions. The program computes truth from these
addresses before any registration. This is the intact sensor record and
the controlled extraction map, **not** the output of an image estimator.
The public three probes fix the spatial origin for each spectral response.

## Reproduce

From this task directory on Python 3.12 (use fresh output paths):

```sh
uv run --no-project --python 3.12 --with rawpy==0.28.0 --with numpy==2.5.5 --with pillow==13.0.0 python -B authoring/build.py /tmp/weave-cache /tmp/weave-copy
diff -rq environment/assets /tmp/weave-copy/environment/assets
cmp tests/gt.json /tmp/weave-copy/tests/gt.json
cmp authoring/addresses.json /tmp/weave-copy/authoring/addresses.json
python3 -B authoring/check.py
```

Only the first command may need the network. Alternatively cache the
original bytes as `1178.RAF`. Hashes are checked in either case. The seeded
permutation and window parameters are author-only. The final check runs in
the task's Python environment, using the Dockerfile dependencies.

## Signal and discrimination

Within each color group, even and odd rows look like nearly the same
undersampled scene with different column offsets. Split them, compare both
read directions to the corresponding calibration rows, then estimate the
relative lag using both neighboring rows to suppress slanted-edge bias.
Roll only for analysis; the margin of 12 pixels discarded on all sides
before the fine fit exceeds the window displacements. Cross-correlation
recovers a coarse shift. Fit linear phase ramps against a common spectrum,
iterating alignment separately per color. Convert residual shifts to raw
photosites and minimize the total squared wrapped distance to the available
color sites; carry whole-tile corrections into the integer address offsets.

The candidate-grid assignment is unique for these fitted displacements:
forbid each winning edge in turn and minimize again. Any different
permutation must lack at least one winning edge. The minimum increase in
sum of squared raw-pixel residuals is 5.688 (red), 1.307 (green) and 4.718
(blue). This is a certificate for the discrete assignment conditional on
the registration, not a proof about arbitrary scenes. Flat fields would
be ambiguous. Retuning the spectral annulus from 0.030–0.180 to
0.025–0.165 or 0.035–0.190 cycles per stored pixel preserves every result.
So does removing three low-order bits. PNG storage itself preserves every
raw count. Exact discrete grading is appropriate because the address map
is categorical; a one-site error selects a different physical sample.

At native scale the spatial signal is a twelfth of one plane pixel per
photosite, confounded by aliasing, color and opposite scan directions.
Magnification cannot restore unmeasured samples. Independent local address
choices give 121/141 correct tuples, one shared delay per lane gives 12/141,
and text-only defaults or rotating identities give 0/141. This is a
quantitative difficulty proxy, not a human speed trial. Even with perfect
read directions and offsets, random phase assignment has probability
1/141! without color, or 1/(31! 79! 31!) given the three color groups.

Unlike [sub-aperture ordering](https://github.com/vision-last-exam/vision-last-exam/pull/81),
there is no viewpoint or disparity. Unlike [PRNU attribution](https://github.com/vision-last-exam/vision-last-exam/pull/279),
the physical device is common to all lanes. No spectral fingerprint,
compression-history label or camera gallery determines the answer.
