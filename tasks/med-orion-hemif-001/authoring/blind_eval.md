# Blind Evaluation & Anti-Leakage Audit — `med-orion-hemif-001`

## 1. Frontier Multi-Modal Agent Blind Evaluation (Airgapped Docker `--network=none`)

All three frontier vision+coding agents were evaluated end-to-end inside the exact airgapped task Docker container (`--network=none`, full Python / NumPy / OpenCV / SciPy / Pillow workspace, zero access to `tests/`, `solution/`, or `authoring/`, 28-turn cap, 1800 s wall-clock cap):

| Model | Effort | Turns | Wall Time | Total Tokens | Stop Reason | Valid JSON | ID Match | Joint 5-DoF Pass | Reward |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|
| `gpt-6.3-astra` | `xhigh` | 25 / 28 | 555.5 s | 446,322 | `stop` | Yes | 7 / 16 | **6 / 16 (37.5%)** | **0** |
| `claude-opus-5-5` | `xhigh` | 25 / 28 | 554.1 s | 581,706 | `stop` | Yes | 1 / 16 | **0 / 16 (0.0%)** | **0** |
| `gemini-4-neon` | `high` | 28 / 28 | 1447.7 s | 1,513,357 | `max_turns` | Yes | 7 / 16 | **7 / 16 (43.8%)** | **0** |

**Result: `0 / 3` frontier models pass (`reward = 0` across all three).**

## 2. Automated Verification & Robustness Gates

- `scripts/validate_tasks.py`: **PASSED (0 warnings)**
- `scripts/audit_prompt_examples.py`: **0 matching examples, 0 periodic series**
- `authoring/test_verifier_regressions.py`: **16 / 16 passed** (exact boundary `18.0 px` / `15.0 deg`, strict JSON booleans, duplicate/whitespace keys, non-bijective IDs, NaN/Inf, out-of-range coordinates)
- `scripts/check_verifier_robustness.py` (host + airgapped `--network=none` Docker): **11 / 11 + 11 / 11 passed**
- Harbor `oracle` agent: **1.000** (`1/1`)
- Harbor `nop` agent: **0.000** (`1/1`)

## 3. Anti-Leakage & Classical/Modern CV Red-Team Audit (`authoring/check.py` + 3-deg FFT Suite)

- **PNG Hygiene:** `0 / 32` unexpected PNG chunks; file-size Spearman `rho = -0.199 (p = 0.460)`; balanced `8 true / 8 false` chirality flips; minimum pairwise field separation `>= 6,191.8 px` (`>= 3,119.8 px` empty tissue buffer).
- **Isotropic Spectral Audit (random baseline = `22.5°`):**
  - vs. `0°/90°` pixel grid: H&E `psd = 18.2° / cyc = 12.6°`, mIF `psd = 17.8° / cyc = 18.4°`.
  - vs. `true_ang % 90`: H&E `psd = 19.9° / cyc = 17.8°`, mIF `psd = 25.2° / cyc = 25.6°`.
- **Mandatory Same-Modality Convention Self-Check (`H&E_sub <-> H&E_full`):** **16 / 16 (100.0%)**.
- **Classical CV Red-Team (`authoring/check.py`):**
  - Global stain/fluorescence descriptor ID match: **1 / 16**.
  - SIFT + Flip + RANSAC ID match: **1 / 16**.
  - Peak across 144 5-DoF ZNCC feature-bank attacks: **FULL = 1 / 16 (6.2%)**, ID = 3 / 16.
- **Extended 3-deg × 3-scale Vectorized FFT Cross-Modal Suite (verified `16/16` on same-modality):**
  - Stain deconvolution (`H`, `E`, `H - E` vs. `log1p(mIF)`): **<= 1 / 16 FULL**.
  - Local-RMS fine bandpass `high(a)` (`±1`, gray & hematoxylin): **<= 1 / 16 FULL**.
  - Orientation tensor `(gx^2 - gy^2, 2 gx gy)`: **<= 1 / 16 FULL**.
  - Polarity-invariant Normalized Gradient Fields (`NGF`): **0 / 16 FULL**.
  - Modality-Independent Neighborhood Descriptor (`MIND`): **0 / 16 FULL**.
