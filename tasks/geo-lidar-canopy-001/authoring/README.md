# Authoring Notes — `geo-lidar-canopy-001`

## Source Data & Provenance

All 20 curated candidate sites (`authoring/pool20_manifest.json`) are strictly non-overlapping forested Appalachian Plateau valley sites in Northcentral Pennsylvania (UTM Zone 17N, `EPSG:32617`, minimum pairwise center-to-center distance `1,592 m` vs. `866 m` nominal optical disc diameter -> `>= 702 m` empty edge buffer between adjacent discs).

- **Bare-Earth Airborne LiDAR DTM (2 m):** USGS 3DEP `3dep-lidar-dtm` (`PA_Northcentral_B3_2019` / `PA_Northcentral_B2_2019`, US Federal Public Domain) via Microsoft Planetary Computer STAC.
- **Aerial Optical Imagery (0.6 m native, resampled isotropically to ~3.8 m/px):** USDA NAIP 4-band aerial orthophotos (`naip`, US Federal Public Domain) via Microsoft Planetary Computer STAC. All 16 default task sites come from a **single peak-summer leaf-on flight date (`2022-06-25`)** with `>= 97.1%` NDVI vegetation cover, zero DTM nodata, and zero buildings or road grids.

## Modality Rendering & Anti-Leakage Design

1. **Isotropic Chiba-Style RRIM (`lidar_01..lidar_16`):**
   - Computed exclusively from bare-earth LiDAR ground elevations `z(x, y)` via rotation- and reflection-invariant operators: multi-scale Topographic Position Index (`0.55 * TPI_36m + 0.45 * TPI_90m`) controlling luminance (bright convex ridges, dark concave valleys) and unsigned slope magnitude `|∇z|` controlling crimson saturation.
   - **Zero directional hillshade** is used, and each `240 × 240` NAIP optical disc is rotated to a uniform random continuous azimuth, eliminating any north-up or sun-azimuth prior.
2. **Single-Hop Warping, Spectral Equalization & Separate Unseeded Dither:**
   - Both the `240 × 240` NAIP optical discs and `132 × 132` LiDAR RRIM sub-ROIs are pre-filtered isotropically and sampled in a single geometric warp from the native `2.0 m/px` UTM rasters, followed by matched post-warp Gaussian PSF equalization (`sigma = 0.65 px`) and subtle additive noise (`std = 1.4` intensity units) drawn from a **strictly separate, unseeded OS-entropy generator (`dither_rng = np.random.default_rng()`)**.
   - Geometry/shuffling also defaults to fresh OS entropy (`--seed None`), preventing any PRNG-state or pixel-noise seed-recovery shortcut.
   - All 32 PNG assets are metadata-stripped (`0/32` unexpected ancillary chunks).

## Reproducing & Verifying

```bash
# Rebuild assets directly from public Planetary Computer STAC (requires rasterio, pyproj, planetary-computer, scipy, opencv-python-headless, pillow)
python3 authoring/build.py --fetch-online

# Run PNG hygiene, spectral leak audit, same-modality self-check, and 140+ cross-modal classical-CV attacks
python3 authoring/check.py

# Run verifier boundary and schema regression tests
python3 authoring/test_verifier_regressions.py
```
