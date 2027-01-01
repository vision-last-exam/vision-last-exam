# Blind Evaluation & Anti-Leakage Audit — `phys-mars-thermal-001`

## 1. Frontier Multi-Modal Agent Blind Evaluation (Airgapped Docker `--network=none`)

All three frontier vision+coding agents were evaluated end-to-end inside the exact airgapped task Docker container (`--network=none`, full Python / NumPy / OpenCV / SciPy / Pillow workspace, zero access to `tests/`, `solution/`, or `authoring/`, 28-turn cap, 1800 s wall-clock cap):

| Model | Effort | Turns | Wall Time | Total Tokens | Stop Reason | Valid JSON | ID Match | Joint 5-DoF Pass | Reward |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|
| `gpt-6.3-astra` | `xhigh` | 25 / 28 | 538.8 s | 564,802 | `stop` | Yes | 10 / 16 | **9 / 16 (56.2%)** | **0** |
| `claude-opus-5-5` | `xhigh` | 26 / 28 | 518.8 s | 487,792 | `stop` | Yes | 2 / 16 | **0 / 16 (0.0%)** | **0** |
| `gemini-4-neon` | `high` | 28 / 28 | 1373.9 s | 1,765,971 | `max_turns` | Yes | 7 / 16 | **4 / 16 (25.0%)** | **0** |

**Result: `0 / 3` frontier models pass (`reward = 0` across all three).**

## 2. Automated Verification & Robustness Gates

- Online S3 reproducibility: built directly via `authoring/build.py --fetch-online` from public USGS Astrogeology S3 (`6mpp` MRO CTX + `100mpp` THEMIS Nighttime IR Controlled Mosaics, `Resampling.cubic`).
- `scripts/validate_tasks.py`: **PASSED (0 warnings)**
- `scripts/audit_prompt_examples.py`: **0 matching examples, 0 periodic series**
- `authoring/test_verifier_regressions.py`: **16 / 16 passed** (exact boundary `18.0 px` / `15.0 deg`, strict JSON booleans, duplicate/whitespace keys, non-bijective IDs, NaN/Inf, out-of-range coordinates)
- `scripts/check_verifier_robustness.py` (host + airgapped `--network=none` Docker): **11 / 11 + 11 / 11 passed**
- Harbor `oracle` agent: **1.000** (`1/1`)
- Harbor `nop` agent: **0.000** (`1/1`)

## 3. Anti-Leakage & Classical/Modern CV Red-Team Audit (`authoring/check.py` + 3-deg FFT Suite)

- **PNG Hygiene:** `0 / 32` unexpected PNG chunks; file-size Spearman `rho = +0.185 (p = 0.492)`; balanced `8 true / 8 false` chirality flips; minimum pairwise same-quadrangle separation `>= 485.5 km` (`>= 475.5 km` empty planetary buffer).
- **Isotropic Spectral Audit (random baseline = `22.5°`):**
  - vs. `0°/90°` pixel grid: CTX `psd = 14.6° / cyc = 20.6°`, NIR `psd = 22.7° / cyc = 21.1°`.
  - vs. `true_ang % 90`: CTX `psd = 32.4° / cyc = 26.9°`, NIR `psd = 17.2° / cyc = 21.8°`.
- **Mandatory Same-Modality Convention Self-Check (`CTX_sub <-> CTX_full`):** **16 / 16 (100.0%)**.
- **Classical CV Red-Team (`authoring/check.py`):**
  - Global texture descriptor ID match: **2 / 16**.
  - SIFT + Flip + RANSAC ID match: **0 / 16**.
  - Peak across 128 5-DoF ZNCC feature-bank attacks: **FULL = 3 / 16 (18.8%)**, ID = 3 / 16.
- **Extended 3-deg × 3-scale Vectorized FFT Cross-Modal Suite (verified `16/16` on same-modality):**
  - Raw intensity ZNCC (`±1`): **<= 1 / 16 FULL**.
  - Orientation tensor `(gx^2 - gy^2, 2 gx gy)`: **<= 1 / 16 FULL**.
  - Polarity-invariant Normalized Gradient Fields (`NGF`): **0 / 16 FULL**.
  - Modality-Independent Neighborhood Descriptor (`MIND`): **0 / 16 FULL**.
  - Mid-band DoG (`±1`): **<= 4 / 16 FULL**.
  - Local-RMS fine bandpass `high(a)` (`±1`): **<= 6 / 16 FULL**.
