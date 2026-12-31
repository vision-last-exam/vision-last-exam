# Provenance, Reproducibility, Anti-Side-Channel Audit & Solvability — `art-tapestry-reassemble-001`

## 1. Source Provenance & License (`CC0-1.0`)
- **Artwork**: *Panel* (Embroidered silk panel with peonies and birds), The Metropolitan Museum of Art Open Access Collection, `objectID = 70398`, Accession Number `65.239` (native image `2299×1981`).
- **Benchmark Corpus**: `hzafar/TEXMET` (`test` split), published in M. H. Zafar, D. Gigilashvili, and J. Y. Hardeberg, *"TEXMET: A Curated Dataset and Deep Learning Benchmark for Archaeological Textile Reconstruction"* (Eurographics GCH / ACM JOCCH, 2026).
- **License**: **Creative Commons Zero 1.0 Universal (`CC0-1.0`, Public Domain)** — full redistribution and adaptation permitted without restriction. See top-level `NOTICE`.
- **Sanitization**: Pure interior embroidered silk crop (`x0=64, y0=80, SIDE=1760`, native 1:1 with zero resampling) excluding museum mount, accession stamp, Kodak color chart, and outer hem. Zero text, zero human faces (`strict_zero_face`), zero EXIF/GPS/XMP/ICC metadata, zero audio.

## 2. Zero-Leak v2 Deterministic Fragment Construction (`authoring/build_and_cv.py`)
During red-team validation, an initial v1 prototype with a non-integer resize (`1782 -> 1500`, `sym = 1.188`) leaked source-JPEG `8×8` DCT block phase (`step = 11 mod 20` per cell). The final v2 pipeline eliminates all non-visual forensic side-channels mathematically (`I(side_channel; row, col, rot) = 0.000 bits`):
1. **Native 1:1 `16×16` MCU-aligned grid**: `x0 = 64`, `y0 = 80`, `CELL = 352 (= 22×16 = 44×8)`, `SIDE = 1760 (= 5×352)`, `sym = 1.000`. Every cell `(r, c)` has identical `0 mod 16` source block phase.
2. **Museum flat-field illumination calibration**: Fits a 2D linear studio-lighting plane strictly on uniform ochre silk ground pixels before cutting, removing left-to-right softbox falloff (`corr(col, mean_lum)` reduced from `-0.704` to `-0.245`; `corr(rot, mean_lum) = +0.052`).
3. **Pre-cut isotropic JPEG de-blocking**: Applies `σ = 0.90 px` Gaussian pre-filter + `σ = 2.0` isotropic grain to the intact `1760×1760` crop before cutting, erasing original Met JPEG `8×8` DCT block edges, quantization comb harmonics, and `(u, v)` table asymmetry.
4. **Uniform full-period continuous sub-pixel shift**: Applies `(dx, dy) ~ Uniform(-8.0, +8.0)` (full `16 px` MCU torus) via bicubic `warpAffine` and `gain ~ Uniform(0.95, 1.05)` identically to **all 25 fragments (including anchor `frag_06`)**, followed by independent multi-harmonic frayed erosion (`14–28 px/side` -> `28–56 px` missing gap, `8%–16%` of cell width) and post-rotation/post-shift opaque neutral linen mount + `2 px` drop shadow.
5. **Automated Red-Team Forensic Verification (`authoring/redteam_jpeg_audit.py`, `redteam_jpeg_audit.json`)**:
   - Spectral autocorrelation gain at `1.188/8` dropped from `6.88` (v1) to `2.12` (v2 noise floor).
   - Non-zero DCT shift correlation with GT `(row, col)` = `0.000 / 0.000`.
   - Own-file `f=1/8` JPEG phase circular coherence across all 25 fragments = `0.9785` (identical `(0,0)` phase -> `0` bits).
   - Phase-only Hungarian solver accuracy across 20 candidate steps: `3/24 (12.5%)` (random baseline, vs `24/24 = 100%` on v1).
- **Fixed anchor**: Top-left cell `(0, 0)` is assigned randomly shuffled ID `frag_06` (`id = 6`) with `rotation = 0`, removing global 4-fold symmetry while preserving `24! × 4^24 ≈ 1.75 × 10^38` states (`seed = 20270101`).
- **Total asset size**: `1.24 MiB` (`25` `352×352` JPEGs + `1` `overview.jpg`).

## 3. §3.1 Well-Posedness & Visual Audit
- **Solvability Reason (closed inference chain)**: Each `352×352` fragment retains `~75%` crisp intact embroidered silk showing unique combinations of 10+ distinct birds, 20+ coral/cream/variegated peonies, gnarled woody stems, and overlapping olive leaves crossing all 40 interior boundaries. Real woven silk satin warp/weft anisotropy narrows each fragment's orientation to 2-fold (`{0°, 180°}` vs `{90°, 270°}`), after which tracing exact anatomical and botanical trajectories across the `28–56 px` eroded gaps (split coral peony from anchor `frag_06`, blue-backed bird across `(1,1)-(2,1)`, white dove across `(3,0)-(3,1)`, diagonal paradise-flycatcher tail feather across `(3,2)-(3,3)`, black-and-white myna wingtip across `(4,3)-(4,4)`) jointly locks the `5×5` bijection and resolves every 180° flip uniquely relative to anchor `frag_06` at `(0,0,0)`.
- **Programmatic round-trip verification**: Reassembling all 25 loose images via `Image.open(file).rotate(-rotation)` at `(row, col)` from `tests/gt.json` matches the reference eroded tapestry 100% identically.

## 4. Classical CV Baselines (`§2.1(5)`) & Text-Only Baseline (`§4.1`)
All 6 classical CV pipelines (including adversarial foreground-only Gaussian-blurred, centroid-aligned, shift-invariant LAB/NCC matching + ratio-greedy + 2-opt 2D solver) fail completely (`0/24`–`1/24` exact, `0%`–`2.5%` SRA, `reward = 0`; see `authoring/cv_baseline_results.json`). Text-only blind baselines score `reward = 0` (`0/24` row-major, `0/100` random trials; see `authoring/text_only_baseline.json`).
