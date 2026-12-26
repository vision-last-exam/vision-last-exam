# Data Sources & Provenance — `ind-dic-microstrain-001`

## Primary Dataset

- **Title**: *Synthetic image sequences for digital image correlation at large and localized strains with known displacement fields* (Version 1.0)
- **Author**: Christoph Hartmann, Technical University of Munich (ORCID: `0000-0001-7565-3709`)
- **DOI**: `10.5281/zenodo.25243272`
- **Record URL**: `https://zenodo.org/records/25243272`
- **Archive Used**: `fe_seed0.zip` (`https://zenodo.org/records/25243272/files/fe_seed0.zip`, 272.69 MB)
- **Archive SHA-256**: `859891831259f317b017794a942951b51d14c22afcc2bb658036d82ef5cc1705` (verified locally against official Zenodo `SHA256SUMS.txt`)
- **License**: Creative Commons Attribution 4.0 International (**CC-BY-4.0**) for all image and field data (`LICENSE.txt` included in source archive). Companion reader `synthshear.py` is MIT-licensed.

### Citation

> C. Hartmann, *Synthetic image sequences for digital image correlation at large and localized strains with known displacement fields*, version 1.0, Zenodo, 2026. https://doi.org/10.5281/zenodo.25243272

## Physical & Numerical Ground Truth Basis

- **Base Optical Imagery**: A real high-speed camera recording of an unpainted industrial S355MC steel sheet (4 mm thickness, spatial scale ~6.5 µm/px, 1280 × 1024 px, 8-bit grayscale), whose native surface microstructure provides high-frequency optical speckle contrast.
- **Deformation Field**: A 2D plane-strain elastic-plastic finite-element (FE) shear-cutting simulation (`fe_seed0/fe_field.npz`) defined on a structured bilinear mesh (`191 × 201` nodes covering `x ∈ [300, 1268] px`, `y ∈ [25, 636] px`) with additive camera noise (`σ = 0.47` gray levels per frame, rounded to 8-bit).
- **Objective Ground Truth**: For every material point `(X, Y)` and frame `k`, the exact Lagrangian displacement `u(X, Y)` and deformation gradient `F = I + ∂u/∂X` are known directly from the FE nodal displacement field without dependence on any third-party DIC software output.

## Preprocessing & Anonymization

1. **Strict Interior Cropping**: All selected frames are cropped strictly inside the textured steel specimen interior to `x ∈ [500, 1012)` and `y ∈ [70, 550)` (`512 × 480 px`), eliminating all exterior background pixels and sheet boundary edges so no macroscopic boundary motion cues are visible.
2. **Selected Load States & Blind Shuffling**: Reference frame `0` (`reference.png`) and six monotonically increasing elastic-plastic deformation frames `[24, 36, 52, 62, 70, 76]` were extracted and anonymized into a non-monotonic blind order:
   - `case_01.png` ← `frame_062` (load rank 4)
   - `case_02.png` ← `frame_024` (load rank 1)
   - `case_03.png` ← `frame_076` (load rank 6)
   - `case_04.png` ← `frame_052` (load rank 3)
   - `case_05.png` ← `frame_070` (load rank 5)
   - `case_06.png` ← `frame_036` (load rank 2)
3. **Lossless Re-encoding & Metadata Stripping**: Saved as lossless 8-bit grayscale PNGs (`mode="L"`, `optimize=True`, zero EXIF/text metadata chunks). Total size of `environment/assets/` (7 PNGs + `queries.json`) is `0.960 MB` (`959,875 bytes`).
4. **Exact Ground-Truth Calculation**:
   - The 30 queried ROI centers (`q01`..`q30`, 5 per blind case, all `>= 68 px` clear of image borders) are evaluated via exact bilinear FE element interpolation matching `synthshear.py`.
   - The `gauge_region` (`x ∈ [200, 320]`, `y ∈ [100, 380]` in cropped coordinates, corresponding to `x ∈ [700, 820]`, `y ∈ [170, 450]` in source coordinates) mean engineering strain tensor `(eps_xx, eps_yy, gamma_xy)` is computed by exact cell-by-cell 2×2 Gauss-Legendre integration over all bilinear FE elements intersecting the box.

## Tolerance Calibration Rationale

Tolerances in `tests/gt.json` were calibrated empirically across multiple independent sub-pixel DIC algorithms and negative baselines on the finalized cropped PNG assets:

| Method | Disp MAE (px) | Disp Max (px) | `eps_xx` Max | `eps_yy` Max | `gamma_xy` Max | Strain MAE | Reward |
|---|---|---|---|---|---|---|---|
| IC-GN Affine + Green-Gauss (`reference_solver.py`) | `0.00425` | `0.01030` | `0.000011` | `0.000020` | `0.000069` | `0.000012` | `1` |
| ZNCC + 2D Parabolic Peak + OLS Plane Fit (alt sub-pixel) | `0.05394` | `0.15724` | `0.000361` | `0.000201` | `0.000352` | `0.000171` | `1` |
| **Pass Threshold (`gt.json`)** | **`<= 0.10`** | **`<= 0.20`** | **`<= 0.0008`** | **`<= 0.0008`** | **`<= 0.0012`** | **`<= 0.0005`** | — |
| Integer-Pixel-Only ZNCC Block Matching | `0.41244` | `0.71717` | `0.000292` | `0.000842` | `0.005542` | `0.000921` | `0` |
| Zero-Displacement / Zero-Strain Baseline | `3.85597` | `9.50706` | `0.001526` | `0.002169` | `0.014472` | `0.002381` | `0` |

Both high-accuracy IC-GN affine DIC and simpler quadratic-interpolation sub-pixel ZNCC DIC pass cleanly, whereas integer-pixel-only matching, wrong sign conventions, tensor-vs-engineering shear confusions, and zero/visual-guessing baselines all fail decisively.

## Privacy & Content Attestation

- **Zero-Face Policy (`strict_zero_face`)**: Verified visually and programmatically. All 7 images are cropped industrial S355MC steel micrographs containing zero human faces, zero people, and zero personally identifiable information.
- **Audio Removal (`audio_removed = true`)**: Still grayscale PNG imagery only; no audio stream exists.
