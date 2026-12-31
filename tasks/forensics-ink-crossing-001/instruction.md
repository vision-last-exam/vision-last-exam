# Which ink crossed last?

Ten surface-sensitive time-of-flight secondary ion microscopy stacks are in `/workspace/assets/case_01/` through `/workspace/assets/case_10/`. Each shows two crossing ink traces. Locate their junction, identify the two tools by their anonymous calibration spectra, and determine which was deposited second. Work offline from the supplied measurements. Tools can recur, and some acquisitions are represented by separate time intervals. Do not assume a pairing schedule or common viewing orientation.

## Reading the evidence

Each directory contains `band_1.png` through `band_8.png`, co-registered 256×256 unsigned 16-bit grayscale **counts**. Read unchanged (e.g. `cv2.IMREAD_UNCHANGED`); an ordinary 8-bit display can look black. Each 2×2 block repeats one measured pixel of a 128×128 raster. Use one copy per block for integration. The first seven images are disjoint flight-time windows, the eighth is the complement; their sum is the total ion count. Windows are consistent within each of two acquisition settings, not a common calibrated mass axis.

`/workspace/assets/references/tool_1.png` through `tool_8.png` are spectra, **not spatial templates**. Each has eight uniform vertical stripes of width 32, left to right in band order. The 16-bit value divided by 65535 gives the mean fractional abundance measured on off-junction arms, rounded to the nearest code. Each tool belongs to one acquisition setting; tools from different settings never occur together. The two settings can be separated by the relative strength of the broad seventh window (below vs above 3% of total ions in these fields and references). An arm need not reproduce its reference exactly: paper, loading and local yield vary. Some tools share major dye peaks, so minor fragment groups and their ratios matter too.

Use the arms away from the overlap to estimate the two axes and their chemical signatures. The junction is where the centerlines extrapolated from opposite arms intersect, not necessarily the brightest pixel. A stroke may bend, fade or approach a corner. In these selected examples, the later deposit tends to retain its surface signature through the junction while the earlier one is attenuated. Compare the **local composition** with both arms, allowing for counting noise and matrix effects; raw brightness is not a measure of order. This criterion is not universal for arbitrary ink pairs.

## Deliverable

Write `/workspace/answer.json` as a single JSON object with exactly the ten case directory names as keys. Each value must contain exactly:

- `junction_xy`: `[x, y]` in the **256×256** image. Pixel centers run from 0 to 255; x increases rightward and y downward from the top left. Use finite JSON numbers in that range.
- `instruments`: two distinct reference stems, in order **[predominantly left–right trace, predominantly top–bottom trace]**. Use the overall axes, not the slope of a short segment.
- `upper_instrument`: the stem of the later deposited tool, one of those two.

Illustrative placeholders only: `{"case_XX":{"junction_xy":[12.3,45.6],"instruments":["tool_X","tool_Y"],"upper_instrument":"tool_Y"}}`.

Reward is 1 only if **all ten** ordered pairs and upper tools are exact and every junction is within Euclidean distance **≤ 18.0 pixels** of the registered reference. Otherwise it is 0. Use unique keys and no extra fields. Limit the UTF-8 answer to 64 KiB.
