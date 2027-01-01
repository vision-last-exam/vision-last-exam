# Three-Sensor 6-DOF 3D Oblique Perspective Terrain-Relative Navigation

## Task Overview

You are given **30 real Earth-observation satellite images** covering **10 distinct high-relief dendritic mountain and canyon terrains** (`15.36 km × 15.36 km` each, `800–1,923 m` vertical canyon relief) observed by **three physically distinct remote-sensing instruments**:

- `/workspace/dem/D01.png` – `D10.png` (`512 × 512` 8-bit grayscale): **Bare-Earth 3D Digital Elevation Model (`Copernicus GLO-30 DEM`)**. Horizontal grid spacing is exactly **`30.0 m/px`** (`x` right in `[0, 511]`, `y` down in `[0, 511]`). Pixel intensity `g ∈ [0, 255]` linearly encodes relative terrain elevation above each tile's floor at a **uniform global scale of `8.0 meters per gray level`**: $Z_{\text{up}}(x, y) = 8.0 \cdot g(x, y)\text{ m}$. These nadir elevation maps contain **no** sunlight, shadows, reflectance texture, or surface material contrast.
- `/workspace/tir/T01.png` – `T10.png` (`192 × 192` 8-bit grayscale): **Oblique 3D Perspective Thermal Infrared Views (`Landsat-8/9 Band 10`, `10.6–11.2 µm`)** formed by exact 3D pinhole perspective reprojection of real co-registered Landsat-8/9 surface temperature observations over the true 3D Copernicus DEM heightfield from an **unknown 6-DOF off-nadir pinhole camera pose** (`off_nadir_deg ∈ [32°, 52°]`, `roll_deg ∈ [-45°, +45°]`, `azimuth_deg ∈ [0°, 360°)`, `slant_range_m ∈ [3600, 5400] m`). The 10 thermal views are independently shuffled and locally contrast-normalized.
- `/workspace/swir/S01.png` – `S10.png` (`192 × 192` 8-bit grayscale): **Oblique 3D Perspective Shortwave-Infrared Views (`Landsat-8/9 Band 7`, `2.11–2.29 µm`)** formed by exact 3D pinhole perspective reprojection of real co-registered Landsat-8/9 SWIR2 reflectance over the same 10 terrains under **independent, spatially offset 6-DOF oblique camera poses** (target ground point `>= 100 px` away from the `TIR` target on the same terrain, with independent azimuth, off-nadir tilt, roll, and slant range), independently shuffled and locally contrast-normalized.

Because bare-earth elevation lacks optical/thermal edges while `TIR` and `SWIR2` intensities are governed by directional solar aspect heating, Lambertian topographic shading, and elevation lapse-rate cooling—and because steep `32°–52°` off-nadir perspectives over `1–1.9 km` deep canyons introduce severe anisotropic foreshortening, keystone scale variation, self-occlusion, and **`15–55 px` of non-planar 3D relief parallax**—standard keypoint matchers (`ORB`/`SIFT`), planar 2D `Sim(2)` multi-scale FFT, and flat-plane 2D homographies fail. Solving the task requires coupling 3D heightfield ray-marching (or Z-buffered 3D DEM perspective projection) with cross-modal directional radiative shading inversion across all 6 camera degrees of freedom.

## Exact 3D Coordinate Frame & Pinhole Camera Model

Use a standard right-handed OpenCV world coordinate frame in meters for each `512 × 512` DEM tile:
- $X = 30.0 \cdot x$ (East / image right), $Y = 30.0 \cdot y$ (South / image down), $Z_{\text{down}}(x, y) = -8.0 \cdot g(x, y)$ (into the ground, so higher peaks have more negative $Z_{\text{down}}$).
- Every oblique query image (`192 × 192`, pixel coordinates $u \in [0, 191]$ right, $v \in [0, 191]$ down) is captured by a calibrated pinhole camera with focal length **$f_x = f_y = 260.0\text{ px}$** and principal point **$(u_0, v_0) = (95.5, 95.5)$**.
- Given a 6-DOF pose `(cx, cy, azimuth_deg, off_nadir_deg, roll_deg, slant_range_m)`:
  1. The camera optical axis intersects the 3D terrain surface (unoccluded) at target point $T = (30.0 \cdot c_x,\; 30.0 \cdot c_y,\; -Z_{\text{up}}(c_x, c_y))$, where $Z_{\text{up}}(c_x, c_y)$ is bilinearly interpolated from `D_i.png` at $(c_x, c_y)$.
  2. With $\psi = \text{radians}(\text{azimuth\_deg})$, $\theta = \text{radians}(\text{off\_nadir\_deg})$, and $\phi = \text{radians}(\text{roll\_deg})$, the unit optical axis pointing from camera toward target is:
     $$\mathbf{f} = (\sin\theta \cos\psi,\; \sin\theta \sin\psi,\; \cos\theta).$$
  3. The camera 3D center is $C = T - \text{slant\_range\_m} \cdot \mathbf{f}$.
  4. The unrolled right and down camera unit axes are $\mathbf{r}_0 = \frac{\mathbf{f} \times (0, 0, -1)}{\|\mathbf{f} \times (0, 0, -1)\|}$ and $\mathbf{d}_0 = \mathbf{f} \times \mathbf{r}_0$ (forming a right-handed basis $\det[\mathbf{r}_0, \mathbf{d}_0, \mathbf{f}] = +1$). Applying roll $\phi$ around $\mathbf{f}$ gives:
     $$\mathbf{r}_{\text{cam}} = \cos\phi\,\mathbf{r}_0 + \sin\phi\,\mathbf{d}_0, \qquad \mathbf{d}_{\text{cam}} = -\sin\phi\,\mathbf{r}_0 + \cos\phi\,\mathbf{d}_0.$$
  5. Pixel $(u, v)$ casts ray $\mathbf{p}(t) = C + t \cdot \text{normalize}\!\left(\mathbf{f} + \frac{u - 95.5}{260.0}\mathbf{r}_{\text{cam}} + \frac{v - 95.5}{260.0}\mathbf{d}_{\text{cam}}\right)$ and samples the first intersection with the 3D DEM heightfield $Z_{\text{down}}(x, y)$.

## Goal & Output Format

Write your answer to `/workspace/answer.json` using the exact schema:

```json
{
  "terrains": {
    "D01": {
      "tir_id": "T04",
      "tir_cx": 212.5,
      "tir_cy": 298.0,
      "tir_azimuth_deg": 142.5,
      "tir_off_nadir_deg": 41.2,
      "tir_roll_deg": -18.5,
      "tir_slant_range_m": 4420.0,
      "swir_id": "S08",
      "swir_cx": 334.0,
      "swir_cy": 184.5,
      "swir_azimuth_deg": 296.0,
      "swir_off_nadir_deg": 47.8,
      "swir_roll_deg": 24.0,
      "swir_slant_range_m": 4890.0
    }
  }
}
```

Requirements:
- Top-level JSON object must contain the single key `"terrains"`.
- `"terrains"` must contain exact keys `"D01"` through `"D10"` (no missing, extra, or duplicate keys).
- `"tir_id"` must form an exact 1-to-1 bijection onto `{"T01", ..., "T10"}` and `"swir_id"` must form an exact 1-to-1 bijection onto `{"S01", ..., "S10"}`.
- All numerical pose fields (`*_cx`, `*_cy`, `*_azimuth_deg`, `*_off_nadir_deg`, `*_roll_deg`, `*_slant_range_m`) must be finite JSON numbers (with positive `slant_range_m` and `0 < off_nadir_deg < 90`).

## Scoring

Strict binary pass/fail (`reward ∈ {0, 1}`):
- `reward = 1` if and only if `/workspace/answer.json` is valid and, for **all 10 terrains** (`D01`–`D10`), all of the following hold simultaneously for **both** `tir` and `swir`:
  - Exact ID match (`tir_id` and `swir_id`),
  - Target ground-point error `hypot(pred_cx - gt_cx, pred_cy - gt_cy) <= 6.0` DEM pixels,
  - Circular azimuth error `min(|pred - gt| mod 360, 360 - (|pred - gt| mod 360)) <= 4.0°`,
  - Off-nadir tilt error `|pred_off_nadir_deg - gt_off_nadir_deg| <= 3.5°`,
  - Circular roll error `min(|pred - gt| mod 360, 360 - (|pred - gt| mod 360)) <= 3.5°`,
  - Slant-range error `|pred_slant_range_m - gt_slant_range_m| <= 250.0` meters.
- Otherwise `reward = 0`.
