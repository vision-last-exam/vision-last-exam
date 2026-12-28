# Count radial ticks on six coaxial wheels from real CT slices

`/workspace/cipher_slices/` contains 419 lossless 16-bit grayscale PNG images (`slice_0000.png` through `slice_0418.png`), prepared from a CT scan of a historical mechanical assembly with six coaxial wheels. The original acquisition slices were decoded without changing their pixel values.

Each PNG is 417 rows × 191 columns (height × width), uint16. Stack the slices in ascending filename index to form a 3D volume of shape 419 × 417 × 191. The six wheels are coaxial and lie in distinct planes perpendicular to the volume's **column** axis (the 191-pixel-wide horizontal axis of each slice image). In a slice taken through the stacked volume at a fixed column index, each wheel appears as a circular face with radial tick marks around its circumference.

Determine how many evenly spaced radial ticks are on each of the six wheels from the CT data.

Write `/workspace/answer.json` with this exact schema:

```json
{
  "wheel_ticks": [<integer>, <integer>, <integer>, <integer>, <integer>, <integer>]
}
```

Requirements:

- Top-level object has exactly one key, `"wheel_ticks"`, whose value is a JSON array of six integers.
- Order the six counts by increasing wheel position along the volume's column axis: lower column index (left side of each slice image) first, higher column index (right side) last.
- Each count must be a positive integer.
- Do not add extra keys, comments, strings, floats, or null values.
