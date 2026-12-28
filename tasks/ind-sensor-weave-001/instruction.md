# Diagnose a deinterleaved raw camera readout

One real, stationary exposure survives as 144 grayscale readout planes, all in `/workspace/`. The original is a single-sample-per-photosite mosaic, **not** an RGB raster. Reconstruct the missing address map of all 141 anonymous planes `L001.png` through `L141.png`. Each is a 240 × 240, 16-bit lossless PNG containing linear raw counts (nominal black 1022). There is no interpolation, per-plane gain adjustment, demosaicing or wrapping at a boundary.

Each plane takes one fixed position `(x,y)` from every 12 × 12 sensor tile in a rectangular read window. Every position occurs once, counting the three known planes below. The color filter repeats every six photosites along both axes. Its rows, starting at tile position (0,0), are:

```
GGRGGB
GGBGGR
BRGRBG
GGBGGR
GGRGGB
RBGBRG
```

Coordinates are zero-based with column first, increasing to the right and down. For a PNG pixel at column `i`, row `j`, let `p = j mod 2`. In the undivided sensor image, relative to a common fiducial tile's top left photosite, this pixel samples

```
X = 12 * (a[p] + (239-i if f[p] else i)) + x
Y = 12 * (d + j) + y
```

Each plane independently has integer start offsets `a[0]` and `a[1]` in −5…5 tile columns and `d` in −3…3 tile rows, inclusive. Its two scan direction flags `f[0]`, `f[1]` are integers 0 (forward) or 1 (reverse). The parity is that of the **stored** row before any correction. The common fiducial lies inside a larger exposure; negative coordinates are valid. The three calibration planes have zero offsets and forward scans throughout:

- `R.png`: (6,5)
- `G.png`: (5,5)
- `B.png`: (7,5)

Write `/workspace/answer.json` as a single UTF-8 JSON object with exactly the 141 keys `L001` through `L141` once each, with no extension or padding beyond the stated three digits. Each value is an array of seven JSON integers:

`[x, y, a[0], a[1], d, f[0], f[1]]`

Use `x,y` in 0…11. No floats, booleans, strings for numbers, nulls, nonfinite values, duplicate keys, padded keys, extra fields or calibration entries. The binary reward is 1 only for exact recovery of every entry; all other answers, including missing or malformed files, score 0.
