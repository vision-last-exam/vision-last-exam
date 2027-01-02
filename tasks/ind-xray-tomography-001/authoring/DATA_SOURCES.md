# Data Sources and Provenance (`ind-xray-tomography-001`)

All imaging data in this task come exclusively from three real laboratory X-ray micro-computed tomography (µCT) open-access datasets published by the **Finnish Inverse Problems Society (FIPS)** at the University of Helsinki and hosted on **Zenodo** under **Creative Commons Attribution 4.0 International (`CC-BY-4.0`)**. No synthetic images are used anywhere in the evaluation assets.

---

## 1. Source Datasets and Citations

### Specimen 01 — FIPS Lotus Root Filled with Attenuating Objects
- **DOI**: `10.5281/zenodo.1254204`
- **URL**: `https://zenodo.org/records/1254204`
- **Documentation**: Bubba, T. A., Hauptmann, A., Huotari, S., Rimpeläinen, J., & Siltanen, S. (2016). *Tomographic X-ray data of a lotus root filled with attenuating objects*. arXiv:1609.07299.
- **License**: `CC-BY-4.0`
- **Acquisition Hardware**: Custom-built University of Helsinki µCT scanner with Oxford Instruments XTF5011 Mo-target X-ray tube (50 kV, 1 mA, 1000 ms exposure), Thorlabs CR1/M-Z7 rotation stage, and Hamamatsu Photonics C7942CA-22 flat-panel detector (50 µm pixel pitch).
- **Physical Fan-Beam Geometry**: $D_{so} = 540.0\,\text{mm}$, $D_{sd} = 630.0\,\text{mm}$ ($D_{od} = 90.0\,\text{mm}$), $\Delta s = 0.050\,\text{mm}$, 360 full-circle projections at $1.0^\circ$ angular step.

### Specimen 02 — FIPS Walnut
- **DOI**: `10.5281/zenodo.1254206`
- **URL**: `https://zenodo.org/records/1254206`
- **Documentation**: Hämäläinen, K., Harhanen, L., Kallonen, A., Kujanpää, A., Niemi, E., & Siltanen, S. (2015). *Tomographic X-ray data of a walnut*. arXiv:1502.04064.
- **License**: `CC-BY-4.0`
- **Acquisition Hardware**: Phoenix|Xray Nanotom µCT system (80 kV, 200 µA, 6 × 750 ms averaged exposures) with Hamamatsu Photonics CMOS flat-panel detector (2304 × 2304 pixels, 50 µm pixel pitch).
- **Physical Fan-Beam Geometry**: $D_{so} = 110.0\,\text{mm}$, $D_{sd} = 300.0\,\text{mm}$ ($D_{od} = 190.0\,\text{mm}$), $\Delta s = 0.050\,\text{mm}$, 1200 full-circle projections at $0.3^\circ$ angular step (subsampled cleanly by stride 3 to 400 projections at $0.9^\circ$ step in the workspace asset; all 1200 projections + official `GroundTruthReconstruction.mat` `FBP1200` used for ground-truth reference and cross-verification).

### Specimen 03 — FIPS Carved Cheese
- **DOI**: `10.5281/zenodo.1254210`
- **URL**: `https://zenodo.org/records/1254210`
- **Documentation**: Bubba, T. A., Juvonen, M., Lehtonen, J., März, M., Meaney, A., Purisha, Z., & Siltanen, S. (2017). *Tomographic X-ray data of carved cheese*. arXiv:1705.05732.
- **License**: `CC-BY-4.0`
- **Acquisition Hardware**: Custom-built University of Helsinki µCT scanner with Oxford Instruments XTF5011 Mo-target X-ray tube (40 kV, 1 mA, 1000 ms exposure), Thorlabs CR1/M-Z7 rotation stage, and Hamamatsu Photonics C7942CA-22 flat-panel detector (50 µm pixel pitch).
- **Physical Fan-Beam Geometry**: $D_{so} = 404.3\,\text{mm}$, $D_{sd} = 547.8\,\text{mm}$ ($D_{od} = 143.5\,\text{mm}$), $\Delta s = 0.050\,\text{mm}$, 360 full-circle projections at $1.0^\circ$ angular step (cross-verified against official `GroundTruthReconstruction.mat` `FBP360`).

---

## 2. Official Checksum Verification (`MD5SUMS` & SHA-256)

Every downloaded source file was verified byte-for-byte against the official `MD5SUMS` file published in each Zenodo record:

| Source File | Size (bytes) | Official MD5 (`MD5SUMS` Verified) | SHA-256 |
| --- | ---: | --- | --- |
| `1254204/sinogram.mat` | 3,283,480 | `18f419e8f4e5c0a59a6256fa3444eeb6` (MATCH) | `5981ef6c822456b5f2e54a04c1fb54a57283e0adb840af034e0f5d6b71e2aa7c` |
| `1254204/Lotus_FBP.m` | 1,035 | `e5022971b516a15c306dc8f854888332` (MATCH) | `7c4061e66636dfa638ad597cda28801f6958f2696ee033b01f0730969f319e3d` |
| `1254206/FullSizeSinograms.mat` | 3,930,465 | `b1743cd69d3027c50ad5501373ead2b0` (MATCH) | `0c7737f75203eec5aff257b312560abbdde7bd09ceda5aef9241e75262dc36ac` |
| `1254206/GroundTruthReconstruction.mat` | 9,671,701 | `4730bc6421133b71b755fbd892a8e515` (MATCH) | `88cc17c0b9706a9cf88f615e490d0254e59e89ee88740d293d06c16a1d6005bd` |
| `1254210/FullSizeSinograms.mat` | 6,482,969 | `1d06fb77054bc721572f4563cea02423` (MATCH) | `f24b5d0fa08b641ebf91bbda1515cbd07afff4889fac195bcd9e99f9798ef7d5` |
| `1254210/GroundTruthReconstruction.mat` | 30,647,479 | `3cf954d0f519ce34778a07147e6d32ba` (MATCH) | `19992fcdc74c2c84e513911db58f4a77adf089f41775df0b2ff5bceb2b820c03` |

---

## 3. Anonymization, Calibration, and Blind Angular Shift Pipeline

To prevent memorization of canonical FIPS specimen identities or orientations while preserving 100% genuine laboratory X-ray physics:

1. **Complete Specimen Anonymization**: All workspace assets, filenames, `geometry.json`, and `instruction.md` refer exclusively to `specimen_01`, `specimen_02`, and `specimen_03` with zero mention of specimen names, FIPS, or Zenodo identifiers. No precomputed system matrix `A` or reconstructed slice is exposed in `/workspace`.
2. **Center-of-Rotation (COR) Alignment**:
   - `specimen_01`: Cropped detector rows `0:2221` (exact COR correction specified in official `Lotus_FBP.m`) and projections `0:360`.
   - `specimen_02`: Converted raw X-ray transmission counts in `sinogram1200` to Beer-Lambert line integrals $-\ln(I / I_0(\theta))$ using per-projection flat-field reference $I_0(\theta)$ computed from the air border rows (`0:30` and `-30:`), correcting real X-ray tube flux drift across the 1200-view scan; cropped detector rows `0:2282` (exact COR offset `-7.0 px`, verified against official `FBP1200` to Pearson $r = 0.9766$); subsampled by stride 3 to 400 projections ($0.9^\circ$ step).
   - `specimen_03`: Cropped detector rows `0:2238` (exact COR offset `-1.0 px`, verified against official `FBP360` to smoothed Pearson $r = 0.9936$).
3. **Blind Turntable Angular Shifts**: Each sinogram was cyclically rolled along the projection-angle axis before assigning `angles_deg = [0, step, ...]`, corresponding to a physical rotation of the specimen on the turntable:
   - `specimen_01`: cyclic roll of `137` projections ($137.0^\circ$)
   - `specimen_02`: cyclic roll of `244` projections at $0.9^\circ$ step ($219.6^\circ$, matching `732` projections at $0.3^\circ$ step in full 1200-projection GT)
   - `specimen_03`: cyclic roll of `64` projections ($64.0^\circ$)
4. **Lossless 16-Bit PNG Encoding**: Each calibrated float64 attenuation sinogram was linearly quantized to unsigned 16-bit grayscale PNG (`mode = I;16`) with exact `attenuation_scale` and `attenuation_offset` stored in `geometry.json`:

| Workspace Asset | Dimensions (`H x W`) | Size (bytes) | Max Quantization Error | SHA-256 |
| --- | --- | ---: | ---: | --- |
| `specimen_01_sinogram.png` | `2221 x 360` | 1,258,619 | `2.14e-05` | `4ca69c826a8f6848615e08f791e1b55b01d8ddfe8e36d6bca677c7915c3077d7` |
| `specimen_02_sinogram.png` | `2282 x 400` | 1,435,022 | `7.34e-06` | `8383844105aca6873112e00c2813b29c0245705396ac9b38bc46020d4ca75e0b` |
| `specimen_03_sinogram.png` | `2238 x 360` | 1,266,705 | `1.87e-05` | `9c146fbd8bf77f90e4c771d6ae33a5a957306a4ed160d114af80446aa2f33c6c` |

---

## 4. Privacy, Safety, and Media Policy Attestation

- **`face_policy = "strict_zero_face"`**: All assets are 2D laboratory X-ray CT sinograms of inanimate physical test phantoms (organic and mineral calibration specimens). Zero human subjects, faces, personally identifiable information, or biometric data appear in any source file or generated asset.
- **`audio_removed = true`**: All assets are purely silent 16-bit grayscale PNG images and JSON metadata; no audio streams exist.
