# Authoring Notes — `med-orion-hemif-001`

## Source Data & Provenance

All 20 curated candidate microscopic tissue fields (`authoring/pool20_manifest.json`) are strictly non-overlapping full-tissue fields (`3,072 × 3,072` native full-resolution pixels, `~1.0 mm` FOV, minimum pairwise center-to-center distance `>= 5,200 px` -> `>= 2,128 px` empty buffer between adjacent fields; zero slide borders, zero surgical ink, zero large tissue tears) drawn from the **single same-day clinical scanning batch (`2022-01-06`, slides `CRC02`, `CRC03`, `CRC04`)** of the **ORION Colorectal Cancer (CRC) Same-Section Multiplex Immunofluorescence & H&E Atlas** (*Lin et al., Nature Cancer 4:1036–1052, 2023*, DOI `10.1038/s43018-023-00576-1`, `CC BY 4.0`, publicly hosted at `s3://lin-2023-orion-crc/data`).

Each Orion whole-slide pair captures 19-channel multiplexed immunofluorescence FIRST and then stains the **exact same FFPE tissue section** with brightfield H&E on the same glass slide, co-registered at single-cell precision (`0` serial sectioning drift).

## Modality Rendering & Anti-Leakage Design

1. **Single-Marker Pan-Leukocyte Immunofluorescence (`CD45`, `mif_01..mif_16`):**
   - Rendered exclusively from the single real **CD45** pan-leukocyte fluorescence channel after per-slide linear autofluorescence (`AF1`) regression subtraction, dark-floor clipping, and realistic sCMOS pedestal + read-noise dither, mapped through the perceptually uniform `viridis` colormap.
   - **Pan-nuclear Hoechst/DAPI DNA stain, epithelial Pan-CK cytokeratin, proliferative Ki-67, smooth-muscle SMA, and raw AF1 autofluorescence are strictly excluded.** Because CD45 illuminates immune infiltrates (lamina propria corridors, lymphoid follicles, and peritumoral stromal bands) while epithelial crypts, tumor nodules, smooth muscle, and collagen remain dark, it eliminates linear H&E stain-deconvolution (`H`, `E`, `H-E`), fine-bandpass (`high(a)`), orientation-tensor, polarity-invariant boundary-gradient (NGF), and MIND shortcuts while preserving unmistakable colorectal histological negative-space architecture for human pathologists.
2. **Reinhard Lab Chromaticity Equalization, Single-Hop Warping & Separate Unseeded Dither:**
   - All 16 H&E brightfield discs undergo Reinhard Lab chromaticity equalization across slides to eliminate any slide-level stain-tint shortcut.
   - Both `240 × 240` H&E discs and `104 × 104` mIF sub-ROIs are pre-filtered isotropically and sampled via a single-hop cubic inverse warp from `480 × 480` native tiles, followed by matched post-warp isotropic Gaussian PSF (`sigma = 0.65 px`) and subtle additive noise (`std = 1.4`) drawn from a **strictly separate, always-unseeded OS-entropy generator (`dither_rng = np.random.default_rng()`)**.
   - Geometry/shuffling also defaults to fresh OS entropy (`--seed None`), preventing any PRNG-state or noise-dither seed-recovery shortcut. All 32 PNG assets are metadata-stripped (`0/32` unexpected chunks).

## Reproducing & Verifying

```bash
# Rebuild directly from public AWS S3 ORION-CRC OME-TIFFs (requires rasterio, opencv-python-headless, scipy, pillow)
python3 authoring/build.py --fetch-online

# Run PNG hygiene, spectral audit, same-modality convention self-check, and 144+ cross-modal CV attacks
python3 authoring/check.py

# Run verifier boundary and schema regression tests
python3 authoring/test_verifier_regressions.py
```
