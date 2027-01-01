# Authoring Notes — `phys-mars-thermal-001`

## Source Data & Provenance

All 20 curated candidate Martian terrain fields (`authoring/pool20_manifest.json`) are 100% gap-free (`0` nodata pixels in both instruments), seam-free, high-relief planetary landscapes (`10 km × 10 km` native footprint, minimum pairwise center separation `>= 400 km` empty planetary buffer) drawn across equatorial Mars quadrangles (`MC16 Memnonia`, `MC18 Coprates / Valles Marineris`, `MC22 Mare Tyrrhenum`, `MC23 Aeolis`) from two independent **NASA / USGS Astrogeology U.S. Public Domain** orbital mosaics sharing the exact Equirectangular Mars projection (`R = 3,396,190 m`, central meridian `180° E`):

1. **MRO CTX Controlled Equatorial Mosaics (`6 m/px` native, Robbins et al., 2023):** Afternoon visible-wavelength optical reflectance (`~42 m/px` at `240 × 240`) dominated by fine aeolian texture, directional solar shadows, and visible surface albedo.
2. **Mars Odyssey THEMIS Controlled Nighttime Thermal IR Mosaics (`100 m/px` native, Band 9 `12.57 µm`, ~4 AM local solar time):** Pre-dawn thermal-inertia radiative emission with zero sunlight, zero directional shadows, and `~2.4×` coarser native thermal resolution — naturally decoupling fine `1–2 px` optical edges from rocky vs. dusty thermal-inertia units while preserving unmistakable kilometer-scale scarps, grabens, canyon walls, mesas, and ejecta halos.

## Anti-Leakage & Verification Design

- **Independent solar-azimuth randomization:** Every `240 × 240` CTX disc is rotated by a fresh uniform continuous angle, decoupling afternoon solar shadow orientation from the paired pre-dawn thermal-IR sub-ROI pose (`flip`, `angle_deg`).
- **Matched per-disc luminance equalization, single-hop warping & separate unseeded dither:** Both modalities are equalized in interior mean/std, pre-filtered isotropically, warped in a single cubic hop from `480 × 480` native tiles, smoothed with a matched post-warp Gaussian PSF (`sigma = 0.65 px`), and dithered (`std = 1.4`) using a strictly separate, always-unseeded OS-entropy RNG (`dither_rng = np.random.default_rng()`). Geometry/shuffling also defaults to fresh OS entropy (`--seed None`). All 32 PNG assets are metadata-stripped (`0/32` unexpected chunks).

## Reproducing & Verifying

```bash
# Rebuild directly from public USGS Astrogeology S3 GeoTIFFs
python3 authoring/build.py --fetch-online

# Run PNG hygiene, isotropic spectral audit, same-modality self-check, and 128+ cross-modal CV attacks
python3 authoring/check.py

# Run verifier boundary and schema regression tests
python3 authoring/test_verifier_regressions.py
```
