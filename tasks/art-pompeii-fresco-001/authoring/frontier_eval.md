# Frontier & Classical Baseline Evaluation Log — `art-pompeii-fresco-001`

## Ground-Truth Verification & Anti-Aliasing Fix (v2)
- Source: **RePAIR** (*"Re-assembling the past: The RePAIR dataset and benchmark for real world 2D and 3D puzzle solving"*, NeurIPS 2024 Datasets & Benchmarks Track, Italian Institute of Technology & Pompeii Archaeological Park; `Zenodo 15800029`, `CC-BY-SA-4.0`).
- Selected two visually rich Roman wall frescoes with substantial WWII plaster erosion and missing mortar gaps:
  - `panel_a`: `puzzle_0000016_RP_group_15` (17 real fragments; leaping golden stag in red lozenge + yellow/red floral frieze + green vine & berries; anchor `a_01` = central stag fragment).
  - `panel_b`: `puzzle_0000003_RP_group_3` (12 real fragments; yellow Roman bird + blue rosette + red ribbon border + dark dado; anchor `b_01` = central blue-green stem fragment).
- **2D FFT Resampling-Artifact Elimination (v2)**: All 29 RGBA fragment PNGs (including upright anchors `a_01` and `b_01`) are generated directly from the native `2.5×` high-resolution RePAIR PNGs (`3517×3517` and `2780×2780`) using a single-pass pipeline: premultiplied isotropic Gaussian pre-filtering (`σ_pre = 1.65` native px, attenuating raw pixel-grid harmonics by `< 10^-20`), combined order-3 inverse affine rotation + `0.40×` downsampling (eliminating any `1×` intermediate rotated grid), smooth anti-aliased alpha ramp, and subtle isotropic RGB sensor dither (`σ = 1.5` gray levels).
  - Round-trip reconstruction audit (`authoring/roundtrip_v2_panel_{a,b}.jpg`): `2.044/255` (`panel_a`) and `1.998/255` (`panel_b`) MAE including the `σ = 1.5` sensor dither floor (`~1.20/255`), total unpacked asset size `2.27 MiB`.
  - **Adversarial 2D FFT Mod-90° Audit (`authoring/fft_artifact_audit.json`)** using `GPT-6.3 Astra`'s exact multi-channel (`alpha`, `gray`, `R-B`) locally-normalized high-pass lattice detector (`signal.py`):
    - **Before fix (v1)**: `17 / 27` exact `mod 90°` hits (`err <= 1.0°`, `s >= 1.6`), `max_s@GT = 4.05`, `median_s@GT = 1.82`.
    - **After fix (v2)**: **`0 / 27` hits** at `f = 1.0`, **`0 / 27`** on `alpha`-only, **`0 / 27`** across `f = 0.8, 1.0, 1.25, 2.5`; `max_s@GT = 1.42` (below random background peaks `1.79`), `median_s@GT = 1.08` (pure noise floor).

## Classical CV & Baseline Audit (All `reward = 0`)
| Baseline | `panel_a` | `panel_b` | Total | Reward |
|---|---:|---:|---:|---:|
| Zero-pose baseline (`angle=0, dx=0, dy=0`) | 0/16 | 0/11 | 0/27 | 0 |
| Pairwise SIFT Lowe-ratio matching to anchor | 0/16 | 0/11 | 0/27 | 0 |

## Blind Airgapped Frontier Model Evaluations (All `reward = 0`)
| Model | Version / Budget | `panel_a` | `panel_b` | Total | Reward |
|---|---|---:|---:|---:|---:|
| **GPT-6.3 Astra (`xhigh`)** | **v2 (FFT-clean)**, strictly OS-airgapped (`network_access=false`, `web_search=disabled`), `36m09s`, `391,648` tokens | **14/16** | **9/11** | **23/27** (`85.2%`) | **0** |
| **GPT-6.3 Astra (`xhigh`)** | v1 (pre-fix, with `lattice.py` FFT mod-90° aid), `45m59s`, `348,078` tokens | 13/16 | 7/11 | 20/27 (`74.1%`) | 0 |
| **Gemini Neon (`XHigh`)** | v1 (sterile offline subagent, pure visual previews, ~1h40m) | 4/16 | 1/11 | 5/27 (`18.5%`) | 0 |

### Diagnostic Summary (v2 FFT-Clean Re-Evaluation)
- **Empirical Confirmation of FFT Fix**: In the v2 blind run (`authoring/eval_astra_v2_{answer,report}.json`), `GPT-6.3 Astra (xhigh)` immediately probed the 2D FFT of iterated Laplacians (`spectrum.py`) across all 29 fragments, observed flat noise (`3.0–4.9` background peaks across all fragments with zero lattice spikes), abandoned FFT orientation recovery entirely, and relied purely on visual pigment/contour/crack matching (zero `0.00°` angular errors; matched angular errors ranged `0.30°–5.04°`).
- **Both Panels Still Failed (`reward = 0`)**: Despite `36m09s` and `391,648` tokens of exhaustive visual contour/pigment matching, Astra still failed **both panels** (`23 / 27`, `reward = 0`): inverting `a_13` upside-down (`178.84°`, `359.46 px` error) and misplacing `a_15` (`142.44°`, `168.51 px` error) in `panel_a`, and inverting `b_02` (`178.41°`, `358.44 px` error) and `b_05` (`168.12°`, `95.25 px` error) in `panel_b`.
