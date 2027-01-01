You are inspecting **6 Cassegrain primary mirror blanks** (`mirror_01` through `mirror_06`) measured with an uncalibrated piezo-driven double-pass He-Ne Fizeau interferometer ($\lambda = 632.8\text{ nm}$).

### Input Files

`/workspace/images/` contains 30 `512x512` 8-bit grayscale interferograms (`5` frames per mirror):
- `/workspace/images/mirror_01_frame0.png` .. `/workspace/images/mirror_01_frame4.png`
- ...
- `/workspace/images/mirror_06_frame0.png` .. `/workspace/images/mirror_06_frame4.png`

### Optical Setup & Definitions

- Each mirror's clear glass is an annular aperture centered at `(256, 256)` (outer radius `R = 220 px`, inner central obscuration radius `58 px`), divided into **4 physically disconnected quadrants** by four opaque spider vanes (`16 px` full width centered on `x = 256` and `y = 256`).
- For each mirror, the 5 frames are recorded at **unknown, non-uniform piezo reference-flat phase shifts** $\delta_k$ (`k = 0..4`) under the standard double-pass Fizeau sign convention $I_k \propto A + B\cos(\frac{4\pi}{\lambda}h + \delta_k)$ (positive surface height $h$ moves toward the reference flat). Only the phase-step direction between the first two frames is guaranteed: $\delta_1 - \delta_0 \in (20^\circ, 90^\circ)$ (exact step angles vary per mirror and are unknown).
- Using normalized aperture coordinates $\rho = r / 220$, $\theta = \operatorname{atan2}(y - 256, x - 256)$ (`x` rightwards, `y` downwards), every continuous mirror surface across all 4 quadrants consists of:
  1. An unknown carrier tip/tilt plane,
  2. One dominant signed low-order Zernike aberration from:
     - `"defocus_pos"`: $+c\,(2\rho^2 - 1)$, $c > 0$
     - `"defocus_neg"`: $-c\,(2\rho^2 - 1)$, $c > 0$
     - `"astigmatism_0"`: $+c\,\rho^2\cos(2\theta)$, $c > 0$
     - `"astigmatism_90"`: $-c\,\rho^2\cos(2\theta)$, $c > 0$
     - `"coma_x"`: $+c\,(3\rho^3 - 2\rho)\cos\theta$, $c > 0$
     - `"trefoil_x"`: $+c\,\rho^3\cos(3\theta)$, $c > 0$
  3. One localized sub-wavelength phase-only polishing pit (a negative surface depression of depth ~`20-25 nm`) located inside one of the 4 clear quadrants. Raw images also contain amplitude-only optical dust specks (`A`/`B` attenuation with zero phase change).

### Required Output

For each mirror (`mirror_01` through `mirror_06`), recover:
1. `aberration`: exact dominant signed Zernike class string from the 6 classes above.
2. `pv_nm`: tilt-removed Peak-to-Valley surface error (nm) over the clear inner evaluation glass (`62 <= r <= 200 px`, `|x - 256| >= 10 px`, `|y - 256| >= 10 px`). Fit one plane by unweighted least squares to the total surface height at these same pixels across all four coherently stitched quadrants. Subtract that plane and report the maximum minus the minimum residual over those pixels.
3. `defect_xy`: `[x, y]` pixel coordinates of the buried phase-only polishing pit center.

Write a single UTF-8 JSON object to `/workspace/answer.json` with exact single top-level key `"mirrors"` (no duplicate keys and no extra keys):

```json
{
  "mirrors": {
    "mirror_01": {
      "aberration": "<aberration_class>",
      "pv_nm": <number>,
      "defect_xy": [<x_px>, <y_px>]
    },
    "mirror_02": {
      "aberration": "<aberration_class>",
      "pv_nm": <number>,
      "defect_xy": [<x_px>, <y_px>]
    },
    "mirror_03": {
      "aberration": "<aberration_class>",
      "pv_nm": <number>,
      "defect_xy": [<x_px>, <y_px>]
    },
    "mirror_04": {
      "aberration": "<aberration_class>",
      "pv_nm": <number>,
      "defect_xy": [<x_px>, <y_px>]
    },
    "mirror_05": {
      "aberration": "<aberration_class>",
      "pv_nm": <number>,
      "defect_xy": [<x_px>, <y_px>]
    },
    "mirror_06": {
      "aberration": "<aberration_class>",
      "pv_nm": <number>,
      "defect_xy": [<x_px>, <y_px>]
    }
  }
}
```

### Scoring Rules

Strict binary reward (`1` or `0`): `reward = 1` if and only if **all 6 mirrors** simultaneously match `aberration` exactly, `|pv_nm - gt_pv_nm| <= 15.0` nm, and `hypot(x - gt_x, y - gt_y) <= 6.0` px (both inclusive, evaluated before rounding). Otherwise `0`.
