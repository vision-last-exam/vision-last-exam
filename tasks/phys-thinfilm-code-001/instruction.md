# Quantify thin-film thickness from a real interference-color micrograph

`/workspace/bf_interference.png` is a real bright-field optical micrograph (1024×1024) of a NaCl thin film on a germanium substrate. The film thickness produces the visible interference colors. `/workspace/NaCl-Ge-Model.txt` is the corresponding thin-film interference color model: each line is one predicted RGB colour for a thickness from 0 nm to 400 nm in 1 nm steps (row index = thickness in nm).

Estimate the film thickness at these three pixels (x, y) in the 1024×1024 image (origin top-left):

1. `(302, 18)`
2. `(850, 70)`
3. `(748, 438)`

Follow the quantitative method used for this dataset:

- Read the pixel's 8-bit sRGB colour.
- Convert sRGB (IEC 61966-2-1, D65 white point) to CIELAB.
- For each model row, compute the Euclidean distance using **only the a\* and b\* coordinates** (ignore L\*).
- Choose the row with the minimum distance; its row index is the estimated thickness in nm.

Write `/workspace/answer.json`:

```json
{"thickness_nm": [<value for pixel 1>, <value for pixel 2>, <value for pixel 3>]}
```

Rules:

- Exactly one top-level key `thickness_nm`, whose value is a list of three finite numbers in the stated pixel order.
- Integer or float values are accepted; matching uses a ±8 nm tolerance per pixel.
- No extra keys, duplicate keys, or non-finite values.
