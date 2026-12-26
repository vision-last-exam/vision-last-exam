# Inline Digital Hologram Wavefront Refocusing & Target Geometry Recovery

## Overview

`/workspace` contains ten blind single-channel 16-bit grayscale PNG images (`holo_01.png` through `holo_10.png`) together with their calibrated optical bench parameters in `/workspace/optics.json`.

Each PNG records an **inline (Gabor) digital hologram** intensity pattern $I(x, y)$ at a flat digital image sensor located at axial distance $z$ downstream from a thin object plane illuminated by a unit-amplitude monochromatic plane wave ($U_0 = 1$). Because of free-space Fresnel/Angular-Spectrum diffraction over distance $z$, the raw sensor images consist of overlapping concentric interference fringes rather than focused object silhouettes. Individual frames may also exhibit realistic camera noise (such as photon shot noise, readout noise, or dark-current noise).

Your task is to numerically reconstruct the complex optical wavefront at the object plane ($z = 0$) for each hologram and recover the exact geometry and optical properties of every hidden micro-object in the field of view, writing your final answer to `/workspace/answer.json`.

## Workspace Inputs

- `/workspace/optics.json`:
  - `wavelength_m`: monochromatic illumination wavelength $\lambda$ in meters (`5.32e-7` m).
  - `pixel_pitch_m`: uniform square sensor pixel pitch $\Delta x = \Delta y$ in meters (`4.65e-6` m).
  - `propagation_distance_m`: axial propagation distance $z$ from object plane to sensor plane in meters (`0.02` m).
  - `image_width_px`, `image_height_px`: image dimensions (`224` x `224` pixels).
  - `intensity_bit_depth`: `16` (linear raw sensor intensity counts stored losslessly as `uint16` PNGs; read without 8-bit down-conversion, e.g., `cv2.IMREAD_UNCHANGED` or `PIL.Image.open`).
  - `cases`: ordered list of `{"case_id", "filename"}` entries (`holo_01` through `holo_10`).

## Optical Acquisition & Sign Convention

1. **Specimen model**: Each object plane contains isolated, non-overlapping, border-free, weakly absorbing, positive-phase elliptical micro-objects embedded in a uniform unit background ($U_{\text{bg}} = 1$, transmission $|U| \le 1$, phase shift $\Delta\phi > 0$).
2. **Forward diffraction model**: The complex object field $U_{\text{obj}}(x, y)$ propagates to the sensor plane via periodic 2D discrete Fourier-domain Angular Spectrum propagation on the native $224 \times 224$ grid with forward transfer function:
   $$H_{\text{fwd}}(f_x, f_y; z) = \exp\!\left(+i \frac{2\pi}{\lambda} z \sqrt{1 - (\lambda f_x)^2 - (\lambda f_y)^2}\right)$$
   for propagating spatial frequencies $(\lambda f_x)^2 + (\lambda f_y)^2 \le 1$, and zero for evanescent frequencies. The sensor records linear intensity proportional to $|U_{\text{sensor}}(x, y)|^2$ (plus optional camera noise).

## Coordinate & Geometric Conventions

- **Pixel coordinates**: Standard image coordinates $(x, y)$, where `x` is the horizontal column index (`0` = leftmost, `223` = rightmost, increasing right) and `y` is the vertical row index (`0` = topmost, `223` = bottommost, increasing down).
- **Per-object geometric metrics** (computed from each recovered object's foreground binary pixel set $S = \{(x_i, y_i)\}_{i=1}^{A}$ in the refocused object plane):
  - `centroid_x`, `centroid_y`: arithmetic means $\bar{x} = \frac{1}{A}\sum x_i$, $\bar{y} = \frac{1}{A}\sum y_i$.
  - `area_px`: foreground pixel count $A = |S|$.
  - `major_axis_px`, `minor_axis_px`: inertia-equivalent uniform ellipse diameters $4\sqrt{\lambda_1}$ and $4\sqrt{\lambda_2}$, where $\lambda_1 \ge \lambda_2 > 0$ are the eigenvalues of the $2 \times 2$ central pixel covariance matrix:
    $$\Sigma = \frac{1}{A} \sum_{i=1}^{A} \begin{pmatrix} (x_i - \bar{x})^2 & (x_i - \bar{x})(y_i - \bar{y}) \\ (x_i - \bar{x})(y_i - \bar{y}) & (y_i - \bar{y})^2 \end{pmatrix}$$
  - **Aspect ratio**: $r = \text{major\_axis\_px} / \text{minor\_axis\_px}$.
  - **Orientation (`most_elongated_orientation_deg`)**: angle $\theta \in [0, 180)$ in degrees measured clockwise from the positive $+x$ axis in image coordinates, given by $\operatorname{atan2}(v_y, v_x) \bmod 180^\circ$, where $(v_x, v_y)$ is the eigenvector of $\Sigma$ corresponding to $\lambda_1$.
- **Per-hologram distinguished objects**:
  - `largest_area_centroid`: `[centroid_x, centroid_y]` of the object with the largest `area_px`.
  - `highest_phase_centroid`: `[centroid_x, centroid_y]` of the object with the largest mean positive phase shift $\Delta\phi$ above background in the refocused object plane.
  - `most_elongated_centroid`: `[centroid_x, centroid_y]` of the object with the largest aspect ratio `major_axis_px / minor_axis_px`.
  - `most_elongated_orientation_deg`: major-axis orientation angle $\theta \in [0, 180)$ of that most elongated object.

## Output Schema (`/workspace/answer.json`)

Write a single UTF-8 JSON file at `/workspace/answer.json` with **exact** keys (no extra keys, no duplicate keys, no `NaN`/`Infinity`):

```json
{
  "cases": {
    "holo_01": {
      "object_count": 5,
      "total_object_area_px": 820,
      "largest_area_centroid": [123.45, 67.89],
      "highest_phase_centroid": [45.67, 189.01],
      "most_elongated_centroid": [88.12, 134.56],
      "most_elongated_orientation_deg": 125.1,
      "objects": [
        {
          "centroid_x": 45.67,
          "centroid_y": 189.01,
          "area_px": 150,
          "major_axis_px": 18.2,
          "minor_axis_px": 10.5
        }
      ]
    }
  }
}
```

Include entries for all ten cases (`holo_01` through `holo_10`). Within each case, `objects` must contain exactly `object_count` entries (sorting by `(centroid_x, centroid_y)` is recommended, though objects are matched 1-to-1 to ground truth by optimal minimum-distance centroid assignment).
