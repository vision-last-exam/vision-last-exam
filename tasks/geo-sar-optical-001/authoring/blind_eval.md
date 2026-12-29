# Blind Evaluation & Verification Log — `geo-sar-optical-001`

## 1. Static, Verifier, Robustness & Anti-Shortcut Checks

- `scripts/validate_tasks.py tasks/geo-sar-optical-001`: **PASSED** (`0` errors, `0` warnings).
- `scripts/audit_prompt_examples.py --task geo-sar-optical-001`: **PASSED** (`0` matching examples, `0` periodic series).
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-nan --strict-extreme-values`: **PASSED** (`11/11` probes: `empty_file`, `malformed_json`, `null_root`, `wrong_root_type`, `nan_constant`, `inf_constant`, `neg_inf_constant`, `duplicate_json_key`, `nested_duplicate_json_key`, `unpaired_surrogate`, `huge_integer` — all exit `0`, `reward = 0`).
- `authoring/test_verifier_regressions.py`: **ALL `20/20` PASSED** (including exact inclusive `Decimal` boundaries `20.0 px`, `8.0°`, `0.06` scale, `20.000001`/`8.000001`/`0.060001` rejections, bijection violations, `360.0` / negative angle / zero scale rejections, booleans, `10^350` overflow, duplicate & whitespace-colliding keys, `NaN`/`Infinity`, symlink, `>1 MiB`).
- Popescu–Farid resampling leak audit (`verify_no_resampling_leak()` in `authoring/build.py`):
  - Initial 1:1 `INTER_LINEAR` prototype leaked continuous angles `mod 90°` via a `68.7` `|FFT(|Laplacian|)|` bilinear lattice peak (discovered during adversarial red-teaming on `gpt-6.3-astra`).
  - Final `v3` build uses isotropic Gaussian anti-aliasing (`σ = 1.15` SAR, `σ = 0.85` optical) + `>= 1.344×` Lanczos4 similarity warping, reducing the lattice response across all 16 SAR patches to the noise floor (`max = 3.68`, `0/16` high-frequency global hits).
- `NOP`: `reward = 0`; `Oracle` (`solution/solve.sh`): `reward = 1` (`16/16`).
- Blind text-only & non-visual metadata shortcut (`opt_i`, `[180, 180]`, `0.0°`, `1.0`): **`reward = 0`** (`id_correct = 2/16`, `passed = 0/16`).

## 2. Classical CV & Cross-Modal Script Baselines (Exact Final PNG Assets)

| Baseline | Scene IDs | Full 4-DoF Pass (`<= 20 px`, `<= 8°`, `<= 0.06`) | Reward |
|---|---:|---:|---:|
| `SIFT + RANSAC` *(oracle scene given)* | 16/16* | 0/16 | 0 |
| `ORB + RANSAC` *(oracle scene given)* | 16/16* | 0/16 | 0 |
| `Raw Intensity NCC + Hungarian` (`16×16 × 24 ang`) | 3/16 | 2/16 | 0 |
| `Sobel Gradient NCC + Hungarian` (`16×16 × 24 ang`) | 0/16 | 0/16 | 0 |
| `Canny Edge NCC + Hungarian` (`16×16 × 24 ang`) | 2/16 | 0/16 | 0 |
| `1-Scale CFOG + Roughness ZNCC + Hungarian` (`scale = 1.0`) | 16/16 | 5/16 | 0 |
| `5-Scale 4-DoF CFOG + Roughness ZNCC + Hungarian` | 14/16 | 10/16 | 0 |

## 3. Airgapped Frontier Model Blind Evaluations (`web_search = 0`)

Protocol: Strictly airgapped sandbox (`macOS sandbox-exec` network-denied, `web_search = 0`), blind bundle (`instruction.md` + `manifest.json` + 32 PNGs only; zero access to `tests/`, `solution/`, or `authoring/`), Python + OpenCV + SciPy + Pillow + `view_image`, budget `25` turns / `1200s` wall, reasoning effort `xhigh`.

| Model | Effort | Airgapped | Turns | Wall (s) | Stop Reason | Valid JSON | Scene IDs | Full 4-DoF Pass | Max Center / Angle / Scale Err | Reward |
|---|---|---|---:|---:|---|---|---:|---:|---|---:|
| `gpt-6.3-astra` | `xhigh` | Yes (`web_search=0`) | 25 | 774.8 | `stop` | Yes | 11/16 | 4/16 | `83.95 px` / `179.6°` / `0.070` | **0** |
| `gemini-helium-xhigh` | `xhigh` | Yes (`web_search=0`) | 25 | 637.1 | `max_turns` | Yes | 16/16 | 13/16 | `44.64 px` / `7.5°` / `0.099` | **0** |
| `claude-opus-5-5` | `xhigh` | Yes (`web_search=0`) | 25 | 667.3 | `max_turns` | Yes | 3/16 | 1/16 | `102.48 px` / `57.7°` / `0.140` | **0** |

### Failure Analysis
- **`gpt-6.3-astra` (`reward = 0`, `stop = stop`, `4/16`):** Cleanly submitted a valid bijection after attempting both spectral/structural correlation and visual landmark overlays. Correctly solved 11/16 scene IDs (5 scene swaps) and 4/16 full 4-DoF poses; even on correctly identified scenes it suffered `92.3°` orientation ambiguity (`sar_01`) and `34–53 px` localization drift (`sar_02`, `sar_03`) under combined radar layover and unknown relative scale.
- **`gemini-helium-xhigh` (`reward = 0`, `13/16`):** Implemented multi-scale CFOG descriptors and visual overlays (`1.27M` tokens), recovering 16/16 scene IDs and sub-`3 px` accuracy on clear scenes (confirming unambiguous coordinate/rotation/scale conventions), but failed on 3 queries (`sar_03`: `44.64 px` center drift; `sar_07`: `0.084` scale error; `sar_11`: `0.099` scale error).
- **`claude-opus-5-5` (`reward = 0`, `1/16`):** Struggled with the coupled 4-DoF cross-modal search space (`optical_id × translation × rotation × scale`), recovering only 3/16 scene IDs and 1/16 full 4-DoF poses.
