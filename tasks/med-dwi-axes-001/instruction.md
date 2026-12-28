# Recover a diffusion MRI gradient table

A diffusion MRI export has lost most of its gradient table. Recover the nominal
diffusion-encoding **axis** of every unlabeled volume, in the instrument
reporting frame defined by three surviving entries. This is acquisition
quality control, not diagnosis.

`/workspace/c1.png`, `c2.png`, `c3.png` and `/workspace/q01.png` through
`/workspace/q61.png` are 64 distinct acquisitions of the same brain in one
single-shell series (b = 1000 s/mm²). Acquisition order has been shuffled.
Each 288 × 256 grayscale PNG is a mosaic of 24 consecutive axial crops: four
rows of six tiles, read left to right then top to bottom, each 48 pixels wide
and 64 high. Voxels are 2 mm isotropic. Read as **16-bit**: divide by 64 for
the original linear magnitude signal. The crop and scaling are common to all
volumes. Expect noise, motion and distortion; no motion correction has been
applied here. There is no b=0 image.

The acquisition sampled the sphere approximately uniformly up to sign.
Diffusion in tissue is anisotropic: changing the gradient changes the
attenuation pattern throughout the volume. The frame for the following
Cartesian triples is orthonormal but arbitrarily rotated relative to the
image grid. Use the same frame for your answers. These are the only known
directions; lengths and overall signs are immaterial.

```
c1   78242  -30546   42218
c2  -55824   51060   55796
c3   78106   44826  -26920
```

Write `/workspace/answer.json` as one UTF-8 JSON object containing exactly
the 61 keys `q01` through `q61` (no extensions or calibration entries). The
following is schematic; expand the omitted keys and replace all placeholders:

```
{
  "q01": [<x>, <y>, <z>],
  ...,
  "q61": [<x>, <y>, <z>]
}
```

Each value must be a nonzero vector of exactly three JSON integers, each in
[-1000000, 1000000] inclusive, in x,y,z order. For example, scale a unit
direction by 100000 and round its components to integers. Decimal points,
exponents, booleans and strings are not accepted as integers. Keys must match
literally, without padding. Duplicate keys, missing or extra entries, invalid
JSON and nonfinite values fail.

Reward is 1 only if **all 61** estimates pass, otherwise 0. For estimate `v`
and recorded direction `g`, the acute or right angle between the unoriented
lines must be at most **arctan(1/10)** (approximately 5.711 degrees). The
exact inclusive test is `100 * ||v × g||² <= (v · g)²`. Thus `v` and `-v`
are equivalent; independently flipping individual coordinates generally is
not. The target is the recorded nominal encoding, not an anatomical fiber
direction or a motion-adjusted direction.
