# Which fluorescence signals really share a depth?

In a confocal image of mouse kidney tissue, the three brightest signals along a line of sight can come from different layers. Recover the spectrum of **one actual voxel** at each requested lateral position, not three independently projected maxima. Only oblique, spectrally mixed maximum-intensity projections of the same static stack are available.

## Data and coordinates

`/workspace/scan.json` contains:

- `sites`: a mapping from the 24 IDs `P01` through `P24` to `[x,y]` in the original stack.
- `views`: a mapping from each of the 24 grayscale PNG filenames in `/workspace/` to its `weights` and `shear`.

All coordinates are zero-based. Columns `x` increase rightward and rows `y` downward, both from 0 to 511. Acquisition planes `z` run from 0 to 15 in file order. Sampling pitches are 1.24 micrometers laterally and 1.25 micrometers axially. Use the recorded planes, without interpolating or estimating a continuous physical depth.

At each voxel the acquired values `[A,B,C]` are integers from 0 to 4095 inclusive, in band order 450, 515, 605 nm. The projections are computed exports, **not** separate exposures. For each view:

1. At every voxel compute `L = a*A + b*B + c*C` with that view's `weights = [a,b,c]`.
2. For its `shear = [dx,dy]`, the voxel projects to `u = x + dx*(z-7)`, `v = y + dy*(z-7)`. Discard out-of-frame contributions; there is no wrapping, resampling or blur added.
3. At each output pixel `(u,v)`, set `M` to the largest `L` among contributing voxels. The stored unsigned **16-bit** grayscale sample is `16 * floor(M/8)`. There is no further normalization or clipping. Read the stored integers, not an 8-bit display conversion.

## Measurement and grading

For each site, find the plane `z` that maximizes the **unweighted sum** `A+B+C` along the original vertical column `(x,y)`. Each requested column has a unique maximum. Report that plane and its three original band values in acquisition counts.

Write `/workspace/answer.json` as a single UTF-8 JSON object whose keys are exactly the site IDs, each occurring once. Each value must be a four-element array `[z,A,B,C]` of JSON integers within the inclusive ranges above. Key spelling and case must match exactly; whitespace in keys, duplicate keys at any level, extra or missing fields, booleans, decimal or exponent notation, nonfinite values and other types are invalid.

Reward is 1 only if **all** 24 planes are exact and each of the 72 band estimates has absolute error **at most 24 counts**, inclusive. Any other result, including missing or malformed output, scores 0.
