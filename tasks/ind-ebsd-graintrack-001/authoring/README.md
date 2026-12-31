# Authoring Notes: `ind-ebsd-graintrack-001`

## 1. Scientific Motivation & Task Design

`ind-ebsd-graintrack-001` is a **D04 Industrial Engineering / Level III Super-Decoding** multimodal benchmark grounded in real 3D serial-sectioning correlative microscopy of an additively manufactured **Inconel 625 (IN625)** nickel-based superalloy bar from the **NIST AM Bench 2022** benchmark (`doi:10.18434/mds2-2765`, US Government Public Domain).

In industrial failure analysis and 3D materials characterization, specimens are repeatedly mechanically re-polished after Electron Backscatter Diffraction (EBSD) mapping before high-resolution Scanning Electron Microscope Backscattered Electron (SEM-BSE) inspection. Re-linking each remounted SEM-BSE micrograph to its archived EBSD crystallographic grain requires **3D topological microstructure reasoning across modalities and polishing depth**, rather than rigid 2D image correlation:

1. **16 Completely Disjoint 3D Subvolumes**: Extracted from 4 widely separated pure-equiaxed build heights (`z_bse = 101, 130, 159, 188`, spaced `29` serial sections = `52.2 um` apart; empirical cross-Z EBSD gradient correlation `mean = 0.0025`, `max = 0.0118`) partitioned into 4 strictly non-overlapping `360 x 360 um` XY quadrants (`(60, 34)`, `(424, 34)`, `(60, 394)`, `(424, 394)`), yielding `4 x 4 = 16` statistically independent, `100%` solid-alloy 3D regions (zero epoxy mount border).
2. **Real 3D Serial-Section Polishing Barrier (`Delta z = 9.0 um`)**: Every `bse_i` micrograph is sampled directly from native `0.683 um/px` float32 `BSE_2` detector data at section `z`, while its paired `ebsd_k` reference map is rendered from `EBSD(z - 5)` (`5` physical polishing steps = `9.0 um` earlier). Because real 3D grain boundaries and `{111}` annealing twin planes are inclined to the polishing plane, every boundary shifts laterally by several micrometers in its own plane-normal direction, breaking rigid 2D gradient/edge alignment while preserving recognizable 3D multi-grain constellations and straight twin-band topology.
3. **Non-Invertible Cross-Modal Contrast + Unknown 5-DoF Remounting**: SEM-BSE grayscale intensity is governed by full 3D electron channeling contrast (not a monotonic map of IPF-Z RGB color). Each `224 x 224` circular SEM-BSE micrograph (`200 px` crystal disc, nominal `140 um` physical diameter, `~0.70 um/px` matching the `0.703 um/px` rendered EBSD resolution) undergoes an independent random chirality flip, continuous rotation in `[0, 360)` deg, and `+/- 10%` magnification jitter, and all 16 EBSD maps and 16 BSE micrographs are independently shuffled.
4. **Hardware-Verified 3D Discrete Ground Truth (Zero Tolerance Ambiguity)**: On each `EBSD(z - 5)` map, `24` well-spaced (`>= 24 px` badge separation) strictly interior candidate grains are selected **exclusively from `EBSD(z - 5)`** (zero peeking at `z`) and randomly labeled `G01`..`G24` (eliminating area/spatial ordering priors). Ground-truth 3D continuation of the target grain at `z` is verified directly from raw EBSD Bunge Euler angles across both sections (`< 3.5 deg` cubic `m-3m` disorientation, `>= 140 um^2` 3D overlap, `>= 5.0 um` interior clearance radius on both planes, and rich persisting neighborhood constellation). Output is strictly discrete (`ebsd_id` bijection + exact `grain_id`).

## 2. Human Solvability & Visual QA

Every specimen was visually verified on an aligned 3-column QA contact sheet (`[Blind BSE | Aligned Raw BSE(z) | Aligned EBSD Labeled(z-5)]`) plus full `512 x 512` `ebsd_labeled` inspection:
- All 16 subvolumes exhibit razor-sharp equiaxed electron-channeling facets and straight annealing twins with zero heat-affected-zone dendritic mottling, zero mount borders, and zero clipping.
- Every target grain center `(112, 112)` (indicated by 4 non-occluding white outer-rim ticks outside the `100 px` crystal disc) sits solidly inside a crisp persisting 3D crystal grain (`5.0–10.1 um` overlap radius, diverse area ranks spanning `1..20`) surrounded by unmistakable multi-grain & twin-lamella landmarks.
- All `24` dark-pill white-bordered `G01`..`G24` badges per EBSD map are crisp and strictly non-overlapping.

## 3. Anti-Leakage, Cyclostationary & 11-Baseline Red-Team Audit

Run via `authoring/check.py` (total compressed asset footprint: `8.19 MiB` across 48 stripped lossless PNGs):

- **Whitened cyclostationary spectral peak `z`** (radial-median-detrended log power spectrum inside BSE discs): `bse_median = 2.35`, `bse_max = 3.98` vs. white-noise floor `2.33`.
- **Normalized-Laplacian variance-modulation `|nlap|` FFT peak `z`** (`FFT(|Laplacian(I) / (2 + blur(|Laplacian(I)|))|)` — detects affine resampling pixel-grid variance modulation): `bse_median = 5.08`, `bse_max = 5.89` vs. white-noise floor `5.40` (pre-warp `sigma = 1.20 px` = `0.82 um` bandlimiting + post-warp `sigma = 4.2` isotropic shot noise completely eliminates any spectral resampling lattice).
- **Metadata file-size correlation** (Pearson `r` between `bse_i` PNG size and matched `ebsd_k` PNG size): `r = +0.0198` (file-size rank matching achieves `1/16` EBSD, `0/16` joint).
- **Target grain area-rank spread**: `[1, 1, 1, 3, 3, 3, 4, 4, 4, 5, 8, 9, 10, 11, 11, 20]` (even with an oracle `ebsd_id`, largest-area prior gets only `3/16`).

| # | Classical CV / Adversarial Baseline | Reward | EBSD Bijection | Joint (`ebsd` + `grain`) |
|---|---|---:|---:|---:|
| 1 | Blind identity order + constant `G01` | 0 | 0/16 | 0/16 |
| 2 | Metadata PNG file-size rank + `G01` | 0 | 1/16 | 0/16 |
| 3 | Oracle `ebsd_id` + constant `G01` | 0 | 16/16 | 0/16 |
| 4 | Oracle `ebsd_id` + largest-area grain prior | 0 | 16/16 | 3/16 |
| 5 | Oracle `ebsd_id` + map-center spatial prior | 0 | 16/16 | 1/16 |
| 6 | OpenCV ORB + Hungarian | 0 | 1/16 | 0/16 |
| 7 | OpenCV SIFT + Hungarian | 0 | 0/16 | 0/16 |
| 8 | 16x16 5-DoF Grad-FFT + Hungarian | 0 | 1/16 | 0/16 |
| 9 | 16x16 5-DoF Chamfer (`tau=6`) + Hungarian | 0 | 1/16 | 0/16 |
| 10 | 384-Pole 5-DoF MIND (`5 deg x 5 scales x 2 flips x 9 shifts`) + Hungarian | 0 | 2/16 | 1/16 |
| 11 | 384-Pole 5-DoF CFOG (`5 deg x 5 scales x 2 flips x 9 shifts`) + Hungarian | 0 | 2/16 | 1/16 |

## 4. Verifier Hardening & Reproducibility

- `tests/evaluate.py` is pure Python stdlib with strict lstat regular-file/symlink check, `1 MiB` size cap, strict UTF-8 & unpaired UTF-16 surrogate rejection, `parse_constant` rejection of `NaN`/`Infinity`, `object_pairs_hook` rejection of duplicate and whitespace-colliding keys, exact schema enforcement, and strict 1-to-1 EBSD bijection enforcement.
- `authoring/test_verifier_regressions.py`: `20/20` unit and adversarial probes PASS.
- Upstream `scripts/check_verifier_robustness.py` (`--strict-nan --strict-duplicate-keys --strict-extreme-values`): `10/10` probes PASS.
- Upstream `scripts/audit_prompt_examples.py`: `0` leakage findings.
- Official Harbor CLI verification (`harbor run`): `oracle` = `1.000` (`0` exceptions, `16/16` exact), `nop` = `0.000` (`0` exceptions).
- Airgapped Docker (`--network=none`) verification: `oracle` = `1` (`16/16` exact), `nop` = `0`.

### Reproducing Assets & Checks

```bash
# 1. Rebuild assets deterministically from NIST mds2-2765 raw slices (bse2_{z}.tif, ebsd_{z}.ctf, ebsd_{z-5}.ctf)
python3 authoring/build.py --raw-dir /path/to/nist_mds2_2765

# 2. Run verifier regression suite (20/20) and 11-baseline red-team + cyclostationary audit
python3 authoring/test_verifier_regressions.py
python3 authoring/check.py
```
