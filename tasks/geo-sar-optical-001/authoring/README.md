# Authoring Notes — `geo-sar-optical-001`

## Positioning & Motivation

- **Domain:** `D05 Civil & Earth Sciences`
- **Capability:** `III. Super-Decoding`
- **Modality:** `multi_image` (16 RGB optical scenes + 16 grayscale X-band SAR sub-patches = 32 images, `3.68 MiB` total)
- **Originality:** First Synthetic Aperture Radar (SAR) task in Vision's Last Exam. Requires joint cross-modal matching and full **4-DoF similarity transform recovery** (`optical_id`, 2D center `(cx, cy)`, continuous clockwise alignment angle `angle_deg ∈ [0, 360)`, and unknown continuous relative scale `scale ∈ [0.84, 1.22]`) between passive visible-spectrum optical reflectance (Maxar WorldView-2) and active coherent X-band microwave radar backscatter (Capella Space / Metasensing) under multiplicative speckle, non-monotonic contrast reversal, radar shadow, and 53° off-nadir airborne building layover along both north-looking and south-looking passes.

## Provenance & Strictly Objective Selection

- **Dataset:** SpaceNet 6 Multi-Sensor All-Weather Mapping (MSAW), Rotterdam, Netherlands, repackaged in TACO format (`isp-uv-es/spacenet6-taco`, commit `df87d80c04e2`, `CC-BY-SA-4.0`).
- **Objective selection rule (zero solver-based cherry-picking or reverse-filtering):**
  1. `optical_frac >= 0.72` and `sar_frac >= 0.72`
  2. `buildings >= 50` and `building_frac >= 0.11` (dense urban/port geometry)
  3. Pairwise geographic separation `>= 0.50 km` across Rotterdam
  4. Largest interior zero-nodata square `>= 576 × 576` native 0.5 m pixels
  5. First 16 qualifying tiles taken verbatim (`authoring/provenance_manifest.json`).

## Anti-Leak Resampling Design

During blind adversarial testing of an initial 1:1 `INTER_LINEAR` draft, `gpt-6.3-astra` ran a Popescu–Farid (`|FFT(|Laplacian(I)|)|`) resampling detector that recovered a `68.7` bilinear-grid lattice spike, narrowing continuous `[0, 360)` rotations down to 4 exact angles `mod 90°`.

To eliminate this signal completely, `authoring/build.py` applies:
- Isotropic Gaussian anti-aliasing (`σ = 1.15` on float32 quad-pol SAR span, `σ = 0.85` on optical RGB) followed by `1.60×` optical downsampling (`360 × 360` at `0.80 m/pixel`) and `>= 1.344×` combined Lanczos4 similarity warping (`176 × 176` SAR sub-patches at random continuous `scale ∈ [0.84, 1.22]`).
- Programmatic build-time assertions verify both:
  1. `verify_similarity_convention()`: exact 4-DoF clockwise similarity mapping matches pre-filtered north-up SAR (`max_formula_diff = 4.35` intensity levels across all 16 scenes).
  2. `verify_no_resampling_leak()`: Popescu–Farid lattice response across all 16 SAR patches drops from `68.7` down to the noise floor (`<= 3.68`), with `0/16` high-frequency global hits.

## Classical CV & Cross-Modal Script Baselines

Measured on the exact final PNG assets (`authoring/check.py` + multi-scale CFOG benchmark):

| Method | Scene IDs | Full 4-DoF Pass (`<= 20.0 px`, `<= 8.0°`, `<= 0.06`) | Reward |
|---|---:|---:|---:|
| NOP (no file) | — | 0/16 | 0 |
| Blind text-only (`opt_i`, `[180, 180]`, `0°`, `1.0`) | 2/16 | 0/16 | 0 |
| `SIFT + RANSAC` *(oracle scene given)* | 16/16* | 0/16 | 0 |
| `ORB + RANSAC` *(oracle scene given)* | 16/16* | 0/16 | 0 |
| `Raw Intensity NCC + Hungarian` (`16×16 × 24 ang`) | 3/16 | 2/16 | 0 |
| `Sobel Gradient NCC + Hungarian` (`16×16 × 24 ang`) | 0/16 | 0/16 | 0 |
| `Canny Edge NCC + Hungarian` (`16×16 × 24 ang`) | 2/16 | 0/16 | 0 |
| `1-Scale CFOG + Roughness ZNCC + Hungarian` (`scale = 1.0`) | 16/16 | 5/16 | 0 |
| `5-Scale 4-DoF CFOG + Roughness ZNCC + Hungarian` | 14/16 | 10/16 | 0 |
| **Oracle (`solution/solve.sh`)** | **16/16** | **16/16** | **1** |

## Reproduction

```bash
python3 authoring/build.py
python3 authoring/check.py
python3 authoring/test_verifier_regressions.py
```
