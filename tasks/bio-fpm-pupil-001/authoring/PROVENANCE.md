# Provenance — `bio-fpm-pupil-001`

## Source Specimens (Real Biological Microscopy Fields)

All six high-resolution (`256 x 256`, `0.46125 um/px`, `118.08 um` FOV) complex biological transmission fields stored in `authoring/fields_256.npz` were reconstructed from real experimental Fourier Ptychographic Microscopy (FPM) datasets published by Pengming Song and Guoan Zheng (Smart Imaging Lab, University of Connecticut) in [`SmartImagingLabUConn/Fourier-Ptychography`](https://github.com/SmartImagingLabUConn/Fourier-Ptychography) (`LICENSE.txt`: GNU General Public License 2.0, reproduced verbatim in `NOTICE`; related citation: *Biomedical Optics Express* 16(11), 4701–4715, 2025, DOI: `10.1364/BOE.577400`).

| Slide ID | Upstream `.mat` file | Upstream SHA-256 | Specimen | HR Crop `(y0, x0, size)` |
| :--- | :--- | :--- | :--- | :--- |
| `slide_01` | `Data/blood_aberration.mat` | `4843ca588d9ca90f308cb9567380e9ddb56ef69a0355063cc40daf90b16f85fb` | Human peripheral blood smear | `(128, 128, 256)` |
| `slide_02` | `Data/bloodsmear_green.mat` | `fbe057677f2de81934ab0108d2659cb02440ad4aff5851322cdcda4e51fdd858` | Human peripheral blood smear (distinct FOV) | `(128, 128, 256)` |
| `slide_03` | `Data/HE_green.mat` | `c8e635c972b81a94ac7ffec1d23e67c2d7d61b30309b2aa96aca511a6dd843d6` | H&E stained histology section | `(150, 150, 256)` |
| `slide_04` | `Data/IHC_green.mat` | `2baf658b4d8ea1150fd53340e39b7f68b343682dbb47ea86b8a2ed39ae1916e2` | IHC stained histology section | `(150, 150, 256)` |
| `slide_05` | `Data/MouseKidney_green.mat` | `c137e357ab88e2a1908631008fa4b8e10d107eb27c46d27b5ce59fe7fad3ea66` | Mouse kidney renal tubules (tile A) | `(100, 100, 256)` |
| `slide_06` | `Data/MouseKidney_green.mat` | `c137e357ab88e2a1908631008fa4b8e10d107eb27c46d27b5ce59fe7fad3ea66` | Mouse kidney parenchyma (disjoint tile B; gap 84 px) | `(440, 440, 256)` |

## Ground-Truth Pupil Aberrations, Rotation Angles, and Forward Simulation

- `slide_01` scales an **unnormalized** Zernike polynomial fit (`2r^2 - 1`, `r^2 cos 2th`, ...) of UConn's pre-calibrated `blood_aberration.mat` complex `aberration` array (`630 nm`, `128 x 128`) by `1.35x`, rounds it, and applies those numeric values directly as OSA/ANSI orthonormal Zernike coefficients at `532 nm`: `[+2.160, -0.945, +0.108, +0.743, +0.230, -0.122]` rad.
- `slide_02` through `slide_06` are drawn deterministically (`numpy.random.default_rng(20261231)`) with signed OSA/ANSI orthonormal coefficients spanning `|Z_2^0| in [1.65, 2.35]`, `|Z_2^2| in [0.75, 1.35]`, `|Z_2^-2| in [0.65, 1.25]`, `|Z_3^±1| in [0.60, 1.10]`, `|Z_4^0| in [0.50, 0.90]` rad.
- Measured directly on the `1560`-pixel circular pupil disk (`rho <= 1.0`), actual pupil wavefront errors across the six slides span **`1.762–2.558` waves P-V (`11.07–16.07` rad)** and **`0.398–0.469` waves RMS (`2.50–2.95` rad)**.
- Per-slide LED-array rotation angles `theta_deg` are drawn deterministically (`numpy.random.default_rng(20261232)`) with `|theta_deg| in [4.5, 15.5]` deg:
  - `slide_01`: `+5.29°`, `slide_02`: `-10.27°`, `slide_03`: `+12.31°`, `slide_04`: `-6.44°`, `slide_05`: `+8.26°`, `slide_06`: `-12.87°`.
- Per-frame LED exposure / flux jitter `g_m` is drawn deterministically (`numpy.random.default_rng(88000 + slide_idx)`) uniformly on `[0.70, 1.30]`.
- Forward model: canonical multiplexed coded-LED FPM (Tian et al., *Optica* 2014) with continuous unitary sub-pixel Fourier phase-ramp rotation calibration (Sun et al., *Optics Express* 2016), `wavelength = 532 nm`, `NA_obj = 0.10`, `lr_pixel_size = 1.845 um`, `4x` upsampling (`HR = 256x256`, `LR = 64x64`, `NA_radius = 22.19548872180451 px`), `7x7` nominal LED grid (`step = 12 px`, synthetic `NA = 0.262`), `M = 36` patterns of `K = 4` mutually incoherent LEDs (1 brightfield + 3 oblique per frame), Poisson shot noise (`peak = 40,000` photons), Gaussian read noise (`sigma = 3 e-`), and lossless 16-bit PNG quantization scaled per slide (`[0, 65535]`).
- Full byte-reproducible generation command: `python3 authoring/generate.py` (with optional `--rebuild-fields <mat_dir>` to regenerate `authoring/fields_256.npz` from the upstream `.mat` captures).
