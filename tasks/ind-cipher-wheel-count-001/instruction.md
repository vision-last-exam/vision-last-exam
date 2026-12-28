# Count the division ticks on six hidden cipher wheels from real CT slices

`/workspace/cipher_slices/` contains 419 lossless 16-bit grayscale PNG images (`slice_0000.png` through `slice_0418.png`), converted without changing pixel values from the reconstructed CT DICOM stack of the six-wheel cipher assembly from a historical Hagelin CD-57 cipher machine in the Deutsches Museum collection.

Each PNG is 417 rows × 191 columns (height × width), uint16, with 0.155109 mm isotropic pixel spacing; stack the slices in ascending filename index to form a 3D volume of shape 419 × 417 × 191. The six cipher wheels are coaxial and lie in planes perpendicular to the volume's **column** axis (the 191-pixel-wide horizontal axis of each slice image); each wheel appears as a circular wheel face in a slice taken along the stacked volume at a fixed column index.

Each wheel has evenly spaced radial division ticks around its circumference. The number of division ticks on an installed wheel is one of the standard Hagelin wheel sizes:

`25, 26, 29, 31, 34, 37, 38, 41, 42, 43, 46, 47`

The six installed wheels are distinct standard sizes. Determine the division count of each of the six installed wheels from the CT data.

Write `/workspace/answer.json` with this exact schema:

```json
{
  "wheel_counts": [<integer>, <integer>, <integer>, <integer>, <integer>, <integer>]
}
```

Requirements:

- Top-level object has exactly one key, `"wheel_counts"`, whose value is a JSON array of six integers.
- Order the six counts by increasing wheel position along the volume's column axis: lower column index (left side of each slice image) first, higher column index (right side) last.
- Each count must be one of the standard wheel sizes listed above.
- Do not add extra keys, comments, strings, floats, or null values.