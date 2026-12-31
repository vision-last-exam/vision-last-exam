# Provenance & Deterministic Build (`vle/ind-ti64-fatigue-fractography-001`)

## 1. Source Dataset & License
- **Repository**: U.S. National Institute of Standards and Technology (NIST) Public Data Repository (`https://data.nist.gov/od/id/ark:/88434/mds2-3402`)
- **Persistent ID / DOI**: `ark:/88434/mds2-3402` / `https://doi.org/10.18434/mds2-3402`
- **Title**: *Dataset of Additive Manufacturing Laser Powder Bed Fusion Ti-6Al-4V Subjected to Various Novel Hot Isostatic Pressing (HIP) Treatments* (Derimow et al., NIST Boulder & Gaithersburg, 2024–2025)
- **Official License**: **NIST Open License / U.S. Government Public Domain** (`https://www.nist.gov/open/license`; `source_license = "Public-Domain-US-Government"` in `task.toml`, matching existing NIST task `forensics-ballistics-match-001`). Full attribution is provided in top-level `NOTICE`.
- **Source Subpaths Used**:
  - `Microscopy/RBF Fractography/HT 4/`, `HT 10/`, `HT 14/` (native 16-bit 30 kV thermionic SEM-SE TIFF fractographs, `1024 × 943`)
  - `Rotating Bending Fatigue Testing/S-N_data.xlsx` (ADMET eXpert 9300 four-point rotating-bending fatigue machine ground truth: cycles to failure $N_f$ and failure-location maximum engineering stress $\sigma_{\text{fail}}$)

## 2. Specimen Disjointness, Magnification Alignment & Non-Uniform Split
- All **20 selected specimens** (`6` reference bars + `14` blind query bars) are **strictly distinct physical cylindrical fatigue bars** (6.35 mm gauge diameter; zero bar overlap between `references/` and `queries/`).
- Every selected bar was filtered to a matched SEM horizontal field-width (HFW) window extracted directly from FEI TIFF tag `34682` (`HorFieldsize`):
  - **Overview (`*_overview.png`)**: `5.49–7.09 mm` across all 6 classes (zero scale/magnification shortcut).
  - **Zoom (`*_zoom.png`)**: `1.90–3.19 mm` across all 6 classes.
- To prevent combinatorial pigeonhole elimination, the 14 blind queries follow an undisclosed **non-uniform class distribution**:
  `HT4_LCF: 3`, `HT4_HCF: 2`, `HT10_LCF: 3`, `HT10_HCF: 1`, `HT14_LCF: 2`, `HT14_HCF: 3` (`HT4: 5`, `HT10: 4`, `HT14: 5`; `LCF: 8`, `HCF: 6`), shuffled with fixed seed `20260402` (non-periodic sequence).
- Clear physical separation gap between fatigue-life regimes: every `LCF` specimen failed at $N_f \in [17{,}249,\ 42{,}073]$ cycles ($\sigma_{\text{fail}} \in [674.3,\ 800.0]\text{ MPa}$), while every `HCF` specimen failed at $N_f \in [105{,}318,\ 8{,}545{,}762]$ cycles ($\sigma_{\text{fail}} \in [453.8,\ 750.0]\text{ MPa}$), excluding borderline intermediate bars.

## 3. Lossless Pixel Extraction & Anti-Leakage Verification
- All source TIFF files store 8-bit sensor intensities shifted into 16-bit (`0..65280`, exact multiples of `256`), so `arr // 256` is bit-exact lossless.
- Only the bottom 63-pixel SEM instrument data bar (rows `880..942`, which prints date, HV, WD, Mag, and specimen IDs such as `HT 10 - H2`) is removed; every Overview and Zoom image preserves **100% native 1:1 unscaled sensor pixels (`1024 × 880`)** saved as 8-bit grayscale lossless PNG (`optimize=True, compress_level=9`).
- Total asset size: **`21.95 MiB`** (`23,018,335` bytes across 40 PNG files, well under the `30.0 MiB` Git asset cap).
- All 40 PNG files were verified to contain **`0`** `tEXt`, `zTXt`, `iTXt`, or `eXIf` chunks.

## 4. Reproducibility
Run `authoring/build_and_audit.py` against a local mirror of the NIST `mds2-3402` RBF TIFFs and `S-N_data.xlsx` to reproduce the exact 40 PNGs, SHA-256 verification, 5-model classical tabular ML audit, and file-size/brightness side-channel audit reported in `authoring/ml_and_sidechannel_report.json`.
