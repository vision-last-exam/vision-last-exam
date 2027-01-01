# Authoring Guide: `med-petct-mip-001`

## Concept & Novelty (Non-5DoF 3D-to-2D Projective Nuclear Medicine Inversion)

`med-petct-mip-001` tests cross-modal **3D-to-2D projective tomographic inversion** (`R^3 -> R^2`): given 16 shuffled 4-panel orthogonal anatomical CT reference sheets (`CORONAL ANT`, `CORONAL MID`, `CORONAL POST`, `MID-SAGITTAL`, with independent per-sheet framing scale `[0.92, 1.08]` and vertical offset `[-20, +20] mm`) and 16 independently shuffled orthographic `[18F]FDG-PET` Maximum Intensity Projections (**MIPs**) rendered from unknown continuous 3D camera orbit azimuths `azimuth_deg in [0, 360)` and unscored 3D elevation tilts `phi in [-22, -6] U [+6, +22] deg` under unscored nuisance isotropic scale jitter (`[0.85, 1.15]`) and horizontal/vertical shift jitter (`+/-26 mm`), the solver must recover:
1. the exact 1-to-1 patient bijection (`ct_01`..`ct_16`), and
2. the continuous 3D camera orbit azimuth `azimuth_deg in [0, 360)` within `<= 16.0 deg` circular error.

Both CT and PET volumes are resampled using `C2`-continuous cubic B-splines (`spline_filter(..., order=3)`) with isotropic 2D post-render Gaussian PSF (`0.75 px` PET, `0.80 px` CT) and a fixed-canvas smooth top/bottom border fade on PET MIPs, eliminating discrete 4 mm / 5 mm slice-spacing FFT scale side-channels and hard vertical-clip edge side-channels.

Unlike 2D planar registration or template-matching benchmarks, the human torso organ and lung-tumor constellation (`Heart`, `Liver`, `Left/Right Kidneys`, `Urinary Bladder`, and `Hypermetabolic Thoracic Tumor`) is genuinely 3D chiral, so 2D lateral lesion position on a PET MIP is mathematically coupled with the unknown 3D viewing azimuth `theta` (e.g., a right-upper-lobe tumor viewed posteriorly near `180 deg` sits on the same image side as a left-upper-lobe tumor viewed anteriorly near `0 deg`).

## Data Provenance & Single-Scanner Homogeneity

- **Source Dataset:** ENHANCE.PET 1.6k (*Scientific Data* 2026, DOI `10.1038/s41597-026-07218-y`), hosted anonymously on AWS Open Data (`s3://enhance-pet-1-6k`, `us-west-2`).
- **License Purity:** Exclusively drawn from the **Azienda Ospedaliero Universitaria Careggi** (`CC BY 4.0`) clinical lung-cancer cohort. The non-commercial AutoPET Challenge subset (`CC BY-NC 4.0`) is strictly excluded.
- **Zero Cross-Scanner Confounding:** All 16 patients were acquired at the same clinical center on the exact same hybrid scanner model (**Philips GEMINI TF TOF 16**, `4.0 mm` isotropic TOF PET, `5.0 mm` CT).
- **`strict_zero_face`:** All ENHANCE.PET 1.6k volumes are pre-defaced, and `build.py` additionally enforces a deterministic anatomical torso crop strictly starting `>= 10 mm` inferior to the MOOSE-segmented pulmonary apices (`z_top <= z_lung_top - 4 mm`) down `581 mm` through the pelvic urinary bladder, excluding 100% of head, face, chin, neck, and raised limbs.

## Reproduction

```bash
# Requires: nibabel, numpy, scipy, pillow, opencv-python-headless
python3 authoring/build.py --fetch-online --raw-dir /path/to/cache_dir
python3 authoring/check.py
python3 authoring/test_verifier_regressions.py
```

By default, `build.py` draws fresh OS entropy (`os.urandom(32)`) for permutation, azimuths, and nuisance scale/translation jitter, applies `+/-1` LSB pixel dither from a strictly separate unseeded OS-entropy RNG, strips all non-critical PNG metadata chunks, and records zero RNG seeds in `provenance.json`.
