Recover the spatial relationship of partial T-cell marker fields to eight full skin microscopy acquisitions from cutaneous T-cell lymphoma and inflammatory controls. Quantify excess CD3 fluorescence near keratin. Do not assign diagnoses or count cells.

In `/workspace/assets/`, F1.png through F8.png are reference fields with red = cytokeratin 14, green = CD45 and blue = CD4. T1.png through T8.png contain CD3 in red and CD8 in green. Correspondences can differ across markers. Use both CD4 and CD45 as evidence and estimate the acquisition geometry, without correcting any marker-specific displacement. Each T originates from a different F in the same acquisition frame. All are 512 by 512, unsigned 8-bit per channel. Pixel centres start at (0,0) at the top left, with x rightward and y downward.

Use the circular tile region centred at (256,256) with radius 192 inclusive. Ignore padding. A tile offset (u,v) from that centre maps to the reference as follows, with a measured clockwise in degrees and z an integer scale percentage.

```
X = x + (z/100) * (u cos(a) - v sin(a))
Y = y + (z/100) * (u sin(a) + v cos(a))
```

For each tile pixel use weight max(red minus 100, 0). Mark it near keratin if the reference has a red value at least 100 within a square of radius 8 in both axes around (X,Y) rounded independently to nearest integers, half up. Use reference pixels only. The percentage p is 100 times the sum of near weights divided by total weight in the circle, rounded to nearest integer, ties to even.

Return keys F1 through F8 with values `["<tile stem>",<a>,<z>,<x>,<y>,<p>]`. Use every tile exactly once. Tile must be exact. Require a in 0 through 359 with circular error at most 3 degrees, z in 83 through 113 with error at most 3 units, x and y in 0 through 511 with Euclidean centre error at most 6 pixels, p in 0 through 100 with error at most 4 percentage points. All bounds are inclusive. Percentages are judged against the reference transform.

Submit a single UTF-8 JSON object at `/workspace/answer.json`. Use the exact case-sensitive keys and array lengths specified. No extra, missing or duplicate keys. Integers must use integer JSON notation. Floats, booleans, non-finite numbers and null are invalid. A single failure scores 0. A fully correct submission scores 1.
