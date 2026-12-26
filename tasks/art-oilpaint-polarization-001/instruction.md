You are given **40 lossless 16-bit grayscale imaging-spectroscopy exposures** (`112×112` pixels) of 8 non-overlapping impasto brushwork regions from an experimental oil painting illuminated by a single fixed, partially linearly polarized studio light source, together with `/workspace/calibration.json`:

1. **VNIR polarimetric exposures (`583.15 nm`)**: `/workspace/vnir_tiles/tile_01/` through `/workspace/vnir_tiles/tile_08/`, each containing four co-registered 16-bit PNG exposures (`exp_1.png`, `exp_2.png`, `exp_3.png`, `exp_4.png`) acquired through a 4-position linear polarizer filter wheel set to angles **`{7.79, 51.99, 94.94, 139.23}`** degrees (exact 4-decimal calibrations `{7.7877, 51.9893, 94.9420, 139.2297}` in `/workspace/calibration.json`). Within each tile, the 4 exposure filenames have been independently permuted; `/workspace/calibration.json` discloses **one** anchor exposure and its angle per tile.
2. **Shuffled & rotated deep-SWIR patches (`1665.99 nm`)**: `/workspace/swir_patches/swir_01.png` through `/workspace/swir_patches/swir_08.png`, containing the unpolarized (`S0` average) 16-bit SWIR reflectance images of the exact same 8 `112×112` painting regions, randomly permuted across `"swir_01"` .. `"swir_08"` and each rotated counter-clockwise (`90°` increments, equivalent to `numpy.rot90(aligned_swir, k)` for `k in {0, 1, 2, 3}`, i.e. `swir_rotation_ccw_deg` in `{0, 90, 180, 270}`).

### Polarimetric & Spectral Definitions

At each pixel `(y, x)` that is **unsaturated** across all 4 VNIR exposures (`max_{m=1..4} I_m(y, x) < 65000`), Malus's Law relates the 4 linear-polarizer intensities $I_m(y, x)$ at exact filter-wheel angles $\theta_m$ (in radians) to the local Stokes components $(a, b, c) = (\frac{1}{2}S_0, \frac{1}{2}S_1, \frac{1}{2}S_2)$ via ordinary linear least squares:

$$I_m(y, x) \approx a(y, x) + b(y, x)\cos(2\theta_m) + c(y, x)\sin(2\theta_m), \qquad p(y, x) = \sqrt{b(y, x)^2 + c(y, x)^2}$$

Because all 8 regions were captured under the **same stationary polarized studio illumination**, the dominant specular polarization azimuth $\phi = \frac{1}{2}\operatorname{atan2}(c, b) \bmod 180^\circ$ is globally consistent across all 8 tiles (necessary to break orthogonal-pair symmetries on tiles anchored at `7.79°` or `94.94°`).

For each tile `"tile_01"` .. `"tile_08"`, compute over its unsaturated pixel mask $U = \{(y, x) : \max_m I_m(y, x) < 65000\}$:
1. **`exposure_angles_deg`**: exact bijection mapping `"exp_1"`, `"exp_2"`, `"exp_3"`, `"exp_4"` to `{7.79, 51.99, 94.94, 139.23}`.
2. **`mean_dolp`**: mean pixelwise Degree of Linear Polarization over $U$:
   $$\overline{\text{DoLP}} = \frac{1}{|U|} \sum_{(y,x)\in U} \operatorname{clip}\!\left(\frac{p(y, x)}{\max(a(y, x), 1.0)},\; 0.0,\; 1.0\right)$$
3. **`swir_patch`** and **`swir_rotation_ccw_deg`**: the matched SWIR patch ID (`"swir_01"` .. `"swir_08"`) and counter-clockwise rotation angle (`0`, `90`, `180`, or `270`) that generated `swir_XX.png` from the VNIR-aligned region (so rotating `swir_XX.png` **clockwise** by `swir_rotation_ccw_deg` restores pixel-to-pixel alignment $I_{\text{SWIR}}(y, x)$ with `tile_YY`).
4. **`swir_to_diffuse_vnir_ratio`**: ratio of mean aligned SWIR reflectance to mean **specular-free (cross-polarized) diffuse VNIR reflectance** $I_{\text{diff}}(y, x) = \max\bigl(a(y, x) - p(y, x),\, 0.0\bigr)$ over $U$:
   $$R_{\text{SWIR/diff}} = \frac{\frac{1}{|U|}\sum_{(y,x)\in U} I_{\text{SWIR}}(y, x)}{\frac{1}{|U|}\sum_{(y,x)\in U} I_{\text{diff}}(y, x)}$$

### Output Format

Write `/workspace/answer.json` with the exact JSON schema:

```json
{
  "tiles": {
    "tile_01": {
      "exposure_angles_deg": {
        "exp_1": 7.79,
        "exp_2": 51.99,
        "exp_3": 139.23,
        "exp_4": 94.94
      },
      "mean_dolp": 0.50,
      "swir_patch": "swir_01",
      "swir_rotation_ccw_deg": 90,
      "swir_to_diffuse_vnir_ratio": 10.0
    }
  }
}
```
Include all 8 keys `"tile_01"` through `"tile_08"` under `"tiles"`.

### Grading Requirements

Reward is strict binary `{0, 1}`:
- `"tiles"` must contain exact keys `"tile_01"` through `"tile_08"`.
- For all **8/8** tiles:
  - `"exposure_angles_deg"` must map `"exp_1"` .. `"exp_4"` to `{7.79, 51.99, 94.94, 139.23}` (exact match within `1e-3` deg).
  - `"mean_dolp"` must satisfy `|pred - gt| <= 0.015` (inclusive).
  - `"swir_patch"` (`"swir_01"` .. `"swir_08"`) and `"swir_rotation_ccw_deg"` (`0`, `90`, `180`, or `270`) must match ground truth identically.
  - `"swir_to_diffuse_vnir_ratio"` must satisfy `|pred - gt| / gt <= 0.05` (inclusive `5%` relative tolerance).
- **Reward = 1** if and only if all 8 tiles pass every field; **0** otherwise.
