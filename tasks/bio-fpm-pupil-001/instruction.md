# Multiplexed Coded-LED FPM Joint Pupil & Rotation Calibration (`bio-fpm-pupil-001`)

Six forward-simulated multiplexed coded-LED Fourier Ptychographic Microscopy (mFPM) intensity montages generated from six distinct real biological tissue fields (`slide_01` through `slide_06`) suffer from three coupled experimental unknowns per slide:
1. A strong six-mode pupil wavefront phase aberration `c = [c_defocus, c_astig_0, c_astig_45, c_coma_x, c_coma_y, c_spherical]` (OSA/ANSI orthonormal Zernike modes, radians).
2. An unknown LED-array rotation angle `theta_deg` (degrees, relative to the nominal `7 x 7` Fourier-grid coordinates).
3. Unknown per-frame LED exposure / flux fluctuations `g_m in [0.70, 1.30]`.

Each specimen also has an unknown complex transmission field `O_s(x, y)` (amplitude and phase). Your goal is to invert the coupled forward optical model per slide and recover both the six signed Zernike aberration coefficients (`zernike_rad`) and the LED-array rotation angle (`theta_deg`). The per-frame exposure gains `g_m` need not be reported.

## Input Files in `/workspace/`

- `slide_01.png` .. `slide_06.png`: Six lossless 16-bit grayscale PNG montages (`384 x 384`, `uint16`). Each montage packs `M = 36` low-resolution intensity frames (`64 x 64` each) in a `6 x 6` row-major grid (zero borders): frame `m` (`0..35`) occupies rows `[r*64 : (r+1)*64]` and columns `[c*64 : (c+1)*64]` where `r = m // 6`, `c = m % 6`. Each slide is linearly scaled so its maximum observed intensity maps to `65535` (unknown positive global scale factor per slide), with Poisson photon shot noise (`peak ~ 40,000` photons) and Gaussian read noise (`sigma ~ 3 e-`).
- `led_geometry.json`: Exact optical constants and coded illumination patterns:
  - `wavelength_m = 532e-9`, `objective_na = 0.10`, `lr_pixel_size_m = 1.845e-6`, `upsample_ratio = 4`
  - `hr_size = 256`, `lr_size = 64`, `na_radius_px = 22.19548872180451` (exact `NA * hr_size * (lr_pixel_size_m / upsample_ratio) / wavelength_m`)
  - `led_shifts_yx_px`: 49 nominal discrete Fourier-grid shifts `[dy, dx]` for the `7 x 7` LED array (`step = 12 px`)
  - `patterns[slide_id]`: 36 lists of `K = 4` LED indices (`0..48`) switched on simultaneously in frame `m = 0..35` (1 brightfield LED + 3 oblique LEDs per frame)
  - `theta_bounds_deg`: `[-16.0, 16.0]`; `frame_gain_range`: `[0.7, 1.3]`

## Exact Forward Optical Model

Using unitary 2D DFT conventions (`norm = "ortho"`):

1. Let `O_hat = fftshift(fft2(O, norm="ortho"))` be the `256 x 256` complex object spectrum.
2. On the `64 x 64` pupil grid (`row i in 0..63`, `col j in 0..63`), define normalized coordinates:
   - `x = (j - 31.5) / na_radius_px`, `y = (i - 31.5) / na_radius_px`
   - `rho = sqrt(x^2 + y^2)`, `theta = atan2(y, x)`, circular aperture `M(i, j) = 1` if `rho <= 1.0` else `0`.
3. Define the six OSA/ANSI orthonormal Zernike modes on `rho <= 1.0` (zero outside):
   - `Z_2^0` (`defocus`): `sqrt(3) * (2*rho^2 - 1)`
   - `Z_2^2` (`astig_0`): `sqrt(6) * rho^2 * cos(2*theta)`
   - `Z_2^-2` (`astig_45`): `sqrt(6) * rho^2 * sin(2*theta)`
   - `Z_3^1` (`coma_x`): `sqrt(8) * (3*rho^3 - 2*rho) * cos(theta)`
   - `Z_3^-1` (`coma_y`): `sqrt(8) * (3*rho^3 - 2*rho) * sin(theta)`
   - `Z_4^0` (`spherical`): `sqrt(5) * (6*rho^4 - 6*rho^2 + 1)`
4. The complex pupil function for `c = [c_defocus, c_astig_0, c_astig_45, c_coma_x, c_coma_y, c_spherical]` is:
   - `P = M * exp(1j * sum_{k=0}^{5} c_k * Z_k)` (piston, tip, and tilt are fixed to `0`).
5. For LED `l` with nominal shift `[dy_0, dx_0] = led_shifts_yx_px[l]` and slide rotation `theta_rad = radians(theta_deg)`:
   - `dy = cos(theta_rad) * dy_0 - sin(theta_rad) * dx_0`
   - `dx = sin(theta_rad) * dy_0 + cos(theta_rad) * dx_0`
   - Split `(dy, dx)` into nearest integer `iy = floor(dy + 0.5)`, `ix = floor(dx + 0.5)` and fractional residual `fy = dy - iy`, `fx = dx - ix`.
   - Slice `patch = O_hat[128 + iy - 32 : 128 + iy + 32, 128 + ix - 32 : 128 + ix + 32]`.
   - Apply the unitary sub-pixel Fourier phase-ramp shift (with `i, j in 0..63`):
     `ramp(i, j) = exp(-2j * pi * (fy * (i - 32) + fx * (j - 32)) / 64)`
     `O_l = fftshift(fft2(ifft2(ifftshift(patch), norm="ortho") * ramp, norm="ortho"))`
   - Compute `u_l = ifft2(ifftshift(O_l * P), norm="ortho")`.
6. Frame `m` measures the gain-scaled incoherent sum over its `K = 4` active LEDs `S_m = patterns[slide_id][m]`:
   - `I_m = g_m * sum_{l in S_m} |u_l|^2` (up to the unknown positive global slide scale factor, noise, and 16-bit rounding).

Parameter ranges: `defocus in [-2.5, 2.5]`, `astig_0 in [-1.6, 1.6]`, `astig_45 in [-1.5, 1.5]`, `coma_x/coma_y in [-1.3, 1.3]`, `spherical in [-1.1, 1.1]` radians, `theta_deg in [-16.0, 16.0]` degrees, and `g_m in [0.70, 1.30]`. Because the coded illumination patterns break inversion symmetry, the sign of every coefficient and rotation angle is uniquely identifiable.

## Required Output

Write `/workspace/answer.json` with this exact JSON schema (no extra keys, finite real numbers only, no booleans or strings; order of `zernike_rad` is `[defocus, astig_0, astig_45, coma_x, coma_y, spherical]`):

```json
{
  "slides": {
    "slide_01": {
      "zernike_rad": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
      "theta_deg": 0.0
    },
    "slide_02": {
      "zernike_rad": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
      "theta_deg": 0.0
    },
    "slide_03": {
      "zernike_rad": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
      "theta_deg": 0.0
    },
    "slide_04": {
      "zernike_rad": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
      "theta_deg": 0.0
    },
    "slide_05": {
      "zernike_rad": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
      "theta_deg": 0.0
    },
    "slide_06": {
      "zernike_rad": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
      "theta_deg": 0.0
    }
  }
}
```

(The `0.0` values above are format placeholders, not answers.)

## Pass Rule

Binary reward: `reward = 1` if and only if `/workspace/answer.json` is valid strict JSON matching the exact schema above (no duplicate keys, no `NaN`/`Infinity`, no extra or missing keys) and for every single one of the `6` slides:
- all `6` coefficients satisfy `|estimate - ground_truth| <= 0.08` radians (inclusive, with numerical epsilon `1e-9`), and
- `theta_deg` satisfies `|estimate - ground_truth| <= 0.5` degrees (inclusive, with numerical epsilon `1e-9`).

Otherwise `reward = 0`.
