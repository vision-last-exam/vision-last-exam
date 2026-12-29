# Measure the halftone screen lattice of a real photogravure scan

`/workspace/halftone_scan.png` is a 1700 × 1700 RGB PNG crop of a real, historical halftone photogravure print. Use standard image coordinates: x increases to the right, y increases downward, and pixel centres are at `(x + 0.5, y + 0.5)`.

The printed area is reproduced with a regular halftone dot screen. Its fine periodic structure appears in the grayscale pixel values as a spatial lattice; the portrait content itself is not the target signal. Estimate two parameters of that halftone screen from the full image:

1. `frequency_cycles_per_1000px`: spatial-frequency magnitude of the **strongest** fundamental reciprocal-lattice peak of the halftone screen, expressed in cycles per 1000 pixels.
2. `angle_deg`: orientation of that reciprocal-lattice vector measured from the +x axis toward +y, in degrees, reduced modulo 90° into `[0, 90)`. Use the global 2D Fourier magnitude of the Hann-windowed grayscale image across the full frequency plane (not restricted to a single quadrant); angles that differ by a multiple of 90° describe the same screen orientation and are treated as equivalent.

Write `/workspace/answer.json` with this exact schema:

```json
{
  "frequency_cycles_per_1000px": <number>,
  "angle_deg": <number>
}
```

Requirements:

- Top-level object has exactly the two keys `"frequency_cycles_per_1000px"` and `"angle_deg"`, with finite numeric values.
- `frequency_cycles_per_1000px` is accepted if it is within ±2.5 cycles per 1000 pixels of ground truth.
- `angle_deg` is accepted if its circular difference modulo 90° from ground truth is within ±0.5°.
- Do not add extra keys, comments, strings, booleans, null values, or non-finite numbers.
