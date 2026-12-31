# Airgapped Blind Evaluation Report — `med-mri-oblique-001`

## Evaluation Protocol

- **Bundle:** Airgapped `--network=none` Docker workspace containing only `/workspace/t1w/patient_01.png`..`patient_16.png`, `/workspace/flair/scan_01.png`..`scan_16.png`, `/workspace/manifest.json`, and `instruction.md` (zero `tests/`, zero `solution/`, zero `authoring/`, zero provenance metadata).
- **Network / Search:** Strictly disabled (`--network=none`, `web_search = 0`).
- **Tools:** Local Python execution (`run_python` with NumPy/OpenCV/SciPy/Pillow) and image inspection (`view_image`).
- **Scoring:** Pure-stdlib `tests/evaluate.py` under `python3 -I` (binary `1` iff all 16 scans achieve exact `patient_id` bijection, circular `anterior_angle_deg` error `<= 10.0°`, and exact `superior_quadrant`).

## Flagship Multimodal Agent Results (Current Sign-Fixed v3 — 16 Patients, `144 × 144`)

| Model | Effort | Reward | `patient_id` | `anterior_angle_deg` | `superior_quadrant` | Full 3-Field Match | Turns | Wall Time | Total Tokens | `run_python` / `view_image` | Stop Reason |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `gpt-6.3-astra` | `xhigh` | **0** | 7 / 16 | 16 / 16 | 9 / 16 | **7 / 16** (43.8%) | 21 | 368.0 s | 358,575 | 14 / 7 | `stop` (valid JSON) |
| `gemini-4-neon` | `high` | **0** | 9 / 16 | 15 / 16 | 5 / 16 | **4 / 16** (25.0%) | 24 | 961.0 s | 1,147,021 | 18 / 9 | `max_turns` (valid JSON) |

- **Frontier Pass Rate (v3):** **0 / 2 (`0%`)**, with both submissions valid JSON and low per-item full-match accuracy (`25.0%`, `43.8%`).
- **Coregistration Sign Fix (v2 → v3):**
  - Fixing the double-negated vertical phase-shift term in `coreg_t1_center` (`wc + dx_c * e0 + dy_c * e1`) reduced mean vertical coregistration residual across all 16 OpenNeuro `ds003592` pairs from `0.79 mm` to `0.22 mm` and improved gradient correlation on `14 / 16` pairs (mean `0.6513` → `0.6694`) with identical `tests/ground_truth.json`.
  - Whitened cyclostationary spectral power remains at the i.i.d. white-noise floor (`t1w_max_z = 6.69`, `t1w_median_z = 5.36`, `flair_max_z = 6.70`, `flair_median_z = 5.32` vs white-noise floor `median_z = 5.18`).
- **Earlier v2 Reference (prior to `coreg_t1_center` vertical sign fix):**
  - `claude-opus-5-5` (`xhigh`): `reward = 0` (`id = 3/16`, `angle = 16/16`, `quad = 5/16`, `full = 2/16` = 12.5%, 22 turns, 491.0 s, `stop`).
  - `gpt-6.3-astra` (`xhigh`): `reward = 0` (`id = 9/16`, `angle = 16/16`, `quad = 10/16`, `full = 9/16` = 56.2%, 22 turns, 599.4 s, `stop`).
  - `gemini-helium-xhigh` (`xhigh`): `reward = 0` (`id = 2/16`, `angle = 12/16`, `quad = 4/16`, `full = 1/16` = 6.2%, 25 turns, 905.8 s, `max_turns`).
- **Adversarial Red-Teaming Note (v1 → v2 Hardening):**
  - On an earlier `176 × 176` upsampled draft (v1), `gpt-6.3-astra` discovered a whitened cyclostationary harmonic (`white(im) -> |FFT(|white|^2)|`, `z = 11.4` at `0.25 cycles/px`) leaking the upsampled `1.0 mm` 3D voxel lattice of `T1w`. Sealing the resampling leak (native/downsampled `144 × 144`, `sigma_3d = 1.45` and `sigma_fl = 1.45` anti-aliasing, `sigma = 1.8` dither, decoupled scale `[0.92, 1.08]`, and `±2.5 mm` through-plane offset) drove the cyclostationary detector down to the white-noise floor.

## Classical CV & Medical-Registration Baselines (v3 Rebuilt Assets)

| Baseline | `patient_id` | `anterior_angle_deg` | `superior_quadrant` | Full 3-Field Match | Reward |
|---|---:|---:|---:|---:|---:|
| NOP (empty workspace) | 0 / 16 | 0 / 16 | 0 / 16 | 0 / 16 | 0 |
| Blind text-only (`scan_i -> patient_i, 0°, top_left`) | 0 / 16 | 0 / 16 | 4 / 16 | 0 / 16 | 0 |
| `SIFT + Ratio + Hungarian` | 2 / 16 | 0 / 16 | 4 / 16 | 0 / 16 | 0 |
| `ORB + Ratio + Hungarian` | 1 / 16 | 0 / 16 | 6 / 16 | 0 / 16 | 0 |
| `4-DoF 2D-FFT Raw-NCC + Hungarian` | 8 / 16 | 0 / 16 | 4 / 16 | 0 / 16 | 0 |
| `4-DoF 2D-FFT Inv-NCC + Hungarian` | 3 / 16 | 6 / 16 | 3 / 16 | 0 / 16 | 0 |
| `3-Scale 4-DoF 2D-FFT DarkCSF + Hungarian` | 3 / 16 | 5 / 16 | 7 / 16 | 2 / 16 | 0 |
| `5-Scale 4-DoF 2D-FFT MIND (Heinrich MedIA 2012) + Hung` | 2 / 16 | 11 / 16 | 3 / 16 | 0 / 16 | 0 |
| `5-Scale 4-DoF Soft-Vent + Local-HighPass + Hungarian` | 1 / 16 | 6 / 16 | 4 / 16 | 0 / 16 | 0 |
| `5-Scale 4-DoF 2D-FFT CFOG + Hungarian` | 6 / 16 | 14 / 16 | 2 / 16 | 1 / 16 | 0 |
| **Oracle (`solution/solve.sh`)** | **16 / 16** | **16 / 16** | **16 / 16** | **16 / 16** | **1** |

## Verification & Robustness Suite (v3 Rebuilt Assets)

- `harbor run -a oracle`: **1.000** (`0` exceptions)
- `harbor run -a nop`: **0.000** (`0` exceptions)
- `scripts/validate_tasks.py`: **PASS** (`0` errors, `0` warnings)
- `scripts/audit_prompt_examples.py --task med-mri-oblique-001 --details`: **PASS** (`0` findings)
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-nan --strict-extreme-values`: **11/11 PASS**
- `authoring/test_verifier_regressions.py`: **22/22 PASS**
