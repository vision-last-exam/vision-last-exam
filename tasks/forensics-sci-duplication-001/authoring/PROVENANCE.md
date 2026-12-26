# Provenance & Solvability Audit: `forensics-sci-duplication-001`

## 1. Source, License & Zero-Face Audit

- **Dataset**: Recod.ai Scientific Image Integrity Dataset (RSIID)
- **Zenodo Record**: [`10.5281/zenodo.15095089`](https://zenodo.org/records/15095089) (**CC BY 4.0**)
- **Authors & Companion Paper**: João Phillipe Cardenuto and Anderson Rocha, *"Benchmarking scientific image forgery detectors,"* *Science and Engineering Ethics*, vol. 28, no. 4, 35, 2022 (`10.1007/s11948-022-00391-4`).
- **Benchmark Quadrant**: `D12 Forensics & Authentication` × `I. Micro-Perception` × `multi_image`.
- **Privacy (`strict_zero_face`)**: All `24` lossless `512×512` grayscale PNG panels (`3.54 MiB`) come from 12 distinct `BBBC019` cellular microscopy source IDs (`0` human subjects or clinical portraits). Automated YuNet screening across all 24 panels at `score_thresh = 0.55` returned **`0` detections**.

## 2. Ground-Truth Alignment & Anti-Shortcut Verification

- **8 official RSIID inter-panel overlap forgeries** (`2 × rot90_cw`, `2 × rot180`, `2 × rot90_ccw`, `2 × hflip`, with overlap areas down to `2.45%` and `4.01%` of the frame plus exposure shifts) were verified to satisfy exact mask Jaccard `1.00000` and pixel-level correlation `0.975–1.000` between `T(panel_A[mask_A])` and `panel_B[mask_B]`, with shared base 90-degree rotations distributing overlap strips across all four corners/edges.
- **4 authentic same-assay control pairs** were cropped from disjoint quadrants (`[0:512, 0:512]` vs `[512:1024, 512:1024]`) of 4 distinct pristine `1024×1024` microscopy slides with matched orientation and brightness offsets (`ΔB ∈ [-18, +24]`), defeating marginal histogram, noise-level, or semantic cell-similarity shortcuts (`reward = 0`).
- **Blind unsupervised forensic solver (`authoring/reference_solver.py`)**: 1024×1024 zero-padded linear FFT cross-power phase correlation + SIFT translation voting + overlap high-pass Pearson verification recovers **12 / 12** classifications, **8 / 8** geometric disguises, and **8 / 8** homologous duplicated coordinates (`reward = 1`).
