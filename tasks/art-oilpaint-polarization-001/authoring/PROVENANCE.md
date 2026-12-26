# Provenance & Solvability Audit: `art-oilpaint-polarization-001`

## 1. Source, License & Zero-Face Audit

- **Dataset**: Hyperspectral and Polarization images of an experimental oil painting
- **DOI**: [`10.5281/zenodo.10814944`](https://doi.org/10.5281/zenodo.10814944) (**CC BY 4.0**)
- **Authors & Companion Paper**: Federico Grillini, Lyes Aksas, Pierre-Jean Lapray, Alban Foulonneau, Jean-Baptiste Thomas, Sony George, and Laurent Bigué, *"Relationship between reflectance and degree of polarization in the VNIR-SWIR: A case study on art paintings with polarimetric reflectance imaging spectroscopy,"* *PLOS ONE*, 19(5): e0303018, 2024 (`10.1371/journal.pone.0303018`).
- **Benchmark Quadrant**: `D10 Arts & Media` × `III. Super-Decoding` × `multi_image`.
- **Privacy (`strict_zero_face`)**: All `40` lossless 16-bit grayscale PNGs (`112×112`, `0.88 MiB`) are cropped strictly from non-figurative impasto brushwork regions (upper ultramarine sky `y in [8, 120]` and lower ochre/crimson/dark impasto drapery `y in [284, 484]`, completely excluding the central figurative motif `y in [121, 283]`). Automated YuNet screening across all 40 tiles and visual inspection confirmed `0` faces (`face_hits = 0`).

## 2. Optical Physics, Ground-Truth Anchoring & Anti-Shortcut Verification

Ground truth is anchored directly to the authors' physical filter-wheel calibration spreadsheet (`theta.xlsx`: `{7.7877°, 51.9893°, 94.9420°, 139.2297°}`) and co-registered `583.15 nm` VNIR / `1665.99 nm` SWIR ENVI reflectance cubes:

1. **Cross-tile illumination-coupled Malus decoding**: On tiles anchored at `7.79°` or `94.94°`, local energy conservation (`I_7.79 + I_94.94 ≈ I_51.99 + I_139.23`) leaves a 2-way orthogonal swap between `51.99°` and `139.23°` (`rms = 259–299` vs `432–443`) that can only be broken by calibrating the global studio polarization azimuth ($\phi_{\text{lamp}} \approx 167^\circ$) from tiles anchored in `{51.99°, 139.23°}` (`167°` vs `114°` — a `53°` azimuth separation).
2. **Continuous Stokes least-squares vs discrete max-min shortcut**: Naive discrete contrast `(I_max - I_min)/(I_max + I_min)` underestimates true Malus pixelwise `mean_dolp` by `0.035–0.145` across all 8 tiles (`0 / 8` within `±0.015`, `reward = 0`).
3. **Fresnel specular-glare stripping vs raw VNIR reflectance shortcut**: Using unstripped VNIR intensity `S0/2` instead of cross-polarized diffuse body reflectance `I_diff = max(a - p, 0)` underestimates `swir_to_diffuse_vnir_ratio` by `27%–75%` across all 8 tiles (`0 / 8` within `±5%`, `reward = 0`).
4. **Blind unsupervised solver (`authoring/reference_solver.py`)**: Achieves **8 / 8** across all four subtasks (`reward = 1`).
