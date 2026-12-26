# Data Sources and Provenance (`phys-piv-vortex-001`)

## Upstream Dataset Citation

- **Title**: Five-Frame-Sequence Synthetic PIV (FFS-S-PIV) dataset (Version 2.0.0)
- **Authors**: Ben Yu (ORCID `0009-0008-8844-7021`), Qian Liao (University of Wisconsin-Milwaukee, ORCID `0000-0002-9961-9094`)
- **Repository / DOI**: [https://doi.org/10.5281/zenodo.24900479](https://doi.org/10.5281/zenodo.24900479) (Zenodo Record `24900479`)
- **Archive Used**: `FFS-S-PIV-test.tar` (size `2,949,785,600` bytes, Zenodo official MD5: `1e1db2a4199b5b32cbd555ff8d13e665`)
- **License**: Creative Commons Attribution 4.0 International (**CC-BY-4.0**, [https://creativecommons.org/licenses/by/4.0/](https://creativecommons.org/licenses/by/4.0/))

## Selected Flow Regimes and Integrity Verification

Five diverse CFD/DNS flow regimes were extracted directly from `FFS-S-PIV-test.tar` and anonymized as `flow_01` through `flow_05`. For every pair, ground-truth velocity field fidelity was independently verified by warping `frame_t1` by `(u, v)` from the paired Middlebury `.flo` file (`magic = 202021.25`, float32 `256x256x2`) and confirming strong Pearson correlation against `frame_t0` under `+x` right, `+y` down image coordinates (`I1(x, y) ~ I2(x + u, y + v)`).

| Task Flow ID | Physical Flow Regime | Frame `t0` Tar Member (SHA-256 prefix) | Frame `t1` Tar Member (SHA-256 prefix) | Ground-Truth `.flo` Member (SHA-256 prefix) | Warp Corr (`I1` vs warped `I2`) |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `flow_01` | `SQG` (Surface Quasi-Geostrophic (SQG) geophysical vortices) | `test/SQG/png/SQG_001484_SQG_01485_flow_I1.png` (`31526ed6be5f9b92...`) | `test/SQG/png/SQG_001484_SQG_01485_flow_I2.png` (`d804f2bceb2e7db0...`) | `test/SQG/flo/SQG_001484_SQG_01485_flow_flow12.flo` (`120ab0d786744da7...`) | `0.9693` |
| `flow_02` | `cylinder` (Circular cylinder Karman vortex wake (Re=400)) | `test/cylinder/png/cylinder_001859_cylinder_Re400_00360_flow_I1.png` (`905ee90112d52e5e...`) | `test/cylinder/png/cylinder_001859_cylinder_Re400_00360_flow_I2.png` (`4242630aa6b7cf81...`) | `test/cylinder/flo/cylinder_001859_cylinder_Re400_00360_flow_flow12.flo` (`7cc04289f96cc5e2...`) | `0.8763` |
| `flow_03` | `mhd` (Forced Magnetohydrodynamic (MHD) turbulence (JHTDB)) | `test/mhd/png/mhd_000447_000251_I1.png` (`43d061a85954b832...`) | `test/mhd/png/mhd_000447_000251_I2.png` (`227781c18c03ec1a...`) | `test/mhd/flo/mhd_000447_000251_flow12.flo` (`340ca484c89dac17...`) | `0.9078` |
| `flow_04` | `DNS` (2D/3D Direct Numerical Simulation (DNS) turbulence) | `test/DNS/png/DNS_001978_DNS_turbulence_01979_flow_I1.png` (`7347d1f68fc628f0...`) | `test/DNS/png/DNS_001978_DNS_turbulence_01979_flow_I2.png` (`a472ea60d2d69126...`) | `test/DNS/flo/DNS_001978_DNS_turbulence_01979_flow_flow12.flo` (`6a01b6dac1f29d71...`) | `0.9652` |
| `flow_05` | `homogeneous` (Homogeneous turbulence) | `test/homogeneous/png/homogeneous_000938_homogeneous_000938_I1.png` (`e24e3d147c6e9d1d...`) | `test/homogeneous/png/homogeneous_000938_homogeneous_000938_I2.png` (`d0e10f9a3f7f9fd8...`) | `test/homogeneous/flo/homogeneous_000938_homogeneous_000938_flow12.flo` (`8018d1a9b1902867...`) | `0.9530` |

## Full SHA-256 Checksums

- `flow_01_t0.png` (`test/SQG/png/SQG_001484_SQG_01485_flow_I1.png`): `31526ed6be5f9b920f51fd088e0b02629804139de4a90e04b64517868809dcd3`
- `flow_01_t1.png` (`test/SQG/png/SQG_001484_SQG_01485_flow_I2.png`): `d804f2bceb2e7db006eea0dd075b8290fb97f44b3ff193ccbf44b15a71fee99e`
- Ground-truth flow (`test/SQG/flo/SQG_001484_SQG_01485_flow_flow12.flo`): `120ab0d786744da7d76cd31844c151bae36cd487bef8c672a79bd96b5414459a`
- `flow_02_t0.png` (`test/cylinder/png/cylinder_001859_cylinder_Re400_00360_flow_I1.png`): `905ee90112d52e5e16edcb4ae0d53f8911cca3476ffc7656f4948a80bf7c1fe9`
- `flow_02_t1.png` (`test/cylinder/png/cylinder_001859_cylinder_Re400_00360_flow_I2.png`): `4242630aa6b7cf81f3a53b0a7c7a76a8859e2a590785663d36f30066f7e29844`
- Ground-truth flow (`test/cylinder/flo/cylinder_001859_cylinder_Re400_00360_flow_flow12.flo`): `7cc04289f96cc5e22f5c3614c2b942ce9702807c990f3b8ca4fc6e4fa80f2eb7`
- `flow_03_t0.png` (`test/mhd/png/mhd_000447_000251_I1.png`): `43d061a85954b8325c2e82f51a71643972438e079c73736de2b149425d8be757`
- `flow_03_t1.png` (`test/mhd/png/mhd_000447_000251_I2.png`): `227781c18c03ec1a44e070d55d2e9f260e473f817b13cfa52bc1c6d5debe6ea5`
- Ground-truth flow (`test/mhd/flo/mhd_000447_000251_flow12.flo`): `340ca484c89dac17afc327d93078321c2913fb6c5d0cb91308ca2b00f2c6bfa4`
- `flow_04_t0.png` (`test/DNS/png/DNS_001978_DNS_turbulence_01979_flow_I1.png`): `7347d1f68fc628f08dd78a991cf19912dcf082b0993400b44125c87c8943609b`
- `flow_04_t1.png` (`test/DNS/png/DNS_001978_DNS_turbulence_01979_flow_I2.png`): `a472ea60d2d69126668b16880ebc3cd302a7e2496df639783322886d17428e12`
- Ground-truth flow (`test/DNS/flo/DNS_001978_DNS_turbulence_01979_flow_flow12.flo`): `6a01b6dac1f29d71e76fe4b0d17be8050370e3c466ddee75bac8030c65e436d6`
- `flow_05_t0.png` (`test/homogeneous/png/homogeneous_000938_homogeneous_000938_I1.png`): `e24e3d147c6e9d1d5714552473df58d868d8c2fcb0cf3c8ff1d9b0de894d092b`
- `flow_05_t1.png` (`test/homogeneous/png/homogeneous_000938_homogeneous_000938_I2.png`): `d0e10f9a3f7f9fd84821d59da92bf8e10b63f57f9cc88d34ca18265044c61fdc`
- Ground-truth flow (`test/homogeneous/flo/homogeneous_000938_homogeneous_000938_flow12.flo`): `8018d1a9b1902867a844bc059db204265c6e14e88b574aa1d5372724294a39b4`
- `queries.json` (generated task query manifest): `5f48a18f14036c057b36f0bd914e89b6e72e68aeb8c925657b53454fbc5aa3ed`

## Transformations Applied

1. **Lossless Image Preservation**: Each source tracer-particle PNG pair (`*_I1.png`, `*_I2.png`, 256×256 8-bit grayscale) was copied byte-for-byte without re-encoding, resizing, compression, or intensity modification into `environment/assets/flow_XX_t0.png` and `environment/assets/flow_XX_t1.png`.
2. **Anonymization**: Original scenario names (`SQG`, `cylinder`, `mhd`, `DNS`, `homogeneous`) and source sequence indices were removed from workspace filenames and `queries.json`.
3. **Ground-Truth Extraction**: Exact sub-pixel velocity components `(u, v)` at the 45 interior query points (9 per flow) and `roi_mean_speed` over each `vortex_roi` were read directly from the paired float32 `.flo` ground-truth arrays. Dominant vortex cores `(x_core, y_core)` and circulation signs (`"cw"` for $\omega_z > 0$, `"ccw"` for $\omega_z < 0$ in `+x` right / `+y` down coordinates) were computed from $\omega_z = \partial v/\partial x - \partial u/\partial y$ of the Gaussian-smoothed ($\sigma = 5$ px) ground-truth velocity field, and verified to drift by at most `2.8 px` across smoothing scales $\sigma \in [3, 7]$ px with peak-to-second-peak ratios between `1.32` and `1.96`.

## Zero-Face and Zero-Audio Attestation

- **Face Policy**: `strict_zero_face` — All images are synthetic fluid-mechanics particle image velocimetry frames depicting only luminous tracer speckles on a dark background. Zero human faces, human subjects, text overlays, or personally identifiable information appear in any asset.
- **Audio Policy**: `audio_removed = true` — The task uses lossless static PNG image pairs only; zero audio streams exist.
