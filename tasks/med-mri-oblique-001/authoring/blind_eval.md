# Airgapped Blind Evaluation Report — `med-mri-oblique-001`

## Evaluation Protocol

- **Bundle:** Airgapped workspace containing only `/workspace/t1w/patient_01.png`..`patient_16.png`, `/workspace/flair/scan_01.png`..`scan_16.png`, `/workspace/manifest.json`, and `instruction.md` (zero `tests/`, zero `solution/`, zero `authoring/`, zero provenance metadata).
- **Network / Search:** Strictly disabled (`web_search = 0`).
- **Tools:** Local Python execution (`run_python`) and image inspection (`view_image`).
- **Scoring:** Pure-stdlib `tests/evaluate.py` under `python3 -I` (binary `1` iff all 16 scans achieve exact `patient_id` bijection, circular `anterior_angle_deg` error `<= 10.0°`, and exact `superior_quadrant`).

## Flagship Multimodal Agent Results (Final Cyclostationary-Sealed v2 — 16 Patients, `144 × 144`)

| Model | Effort | Reward | `patient_id` | `anterior_angle_deg` | `superior_quadrant` | Full 3-Field Match | Turns | Wall Time | Total Tokens | `run_python` / `view_image` | Stop Reason |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `claude-opus-5-5` | `xhigh` | **0** | 3 / 16 | 16 / 16 | 5 / 16 | **2 / 16** (12.5%) | 22 | 491.0 s | 544,406 | 20 / 16 | `stop` (valid JSON) |
| `gpt-6.3-astra` | `xhigh` | **0** | 9 / 16 | 16 / 16 | 10 / 16 | **9 / 16** (56.2%) | 22 | 599.4 s | 392,495 | 11 / 11 | `stop` (valid JSON) |
| `gemini-helium-xhigh` | `xhigh` | **0** | 2 / 16 | 12 / 16 | 4 / 16 | **1 / 16** (6.2%) | 25 | 905.8 s | 1,711,681 | 20 / 8 | `max_turns` (valid JSON) |

- **Frontier Pass Rate:** **0 / 3 (`0%`)**, with **all 3 submissions valid JSON** and genuinely low per-item full-match accuracy (`6.2%`, `12.5%`, `56.2%` — zero exact-match aggregation inflation).
- **Adversarial Red-Teaming Note (v1 → v2 Hardening):**
  - On an earlier `176 × 176` upsampled draft (v1), `claude-opus-5-5` (`5/16` full, reward `0`) and `gemini-helium-xhigh` (`8/16` full, reward `0`) both failed visually, while `gpt-6.3-astra` discovered a whitened cyclostationary harmonic (`white(im) -> |FFT(|white|^2)|`, `z = 11.4` at `0.25 cycles/px`) leaking the upsampled `1.0 mm` 3D voxel lattice of `T1w` and used it to infer exact `(pitch, roll)` planes.
  - Sealing the resampling leak in final v2 (strictly native/downsampled `144 × 144`, `sigma_3d = 1.45` and `sigma_fl = 1.45` isotropic anti-aliasing, subtle `sigma = 1.8` quantization dither, decoupled independent T1w scale `[0.92, 1.08]`, and `±2.5 mm` through-plane offset) drove the whitened cyclostationary detector down to the pure i.i.d. uniform white-noise floor (`t1w_max_z = 5.99`, `t1w_median_z = 5.38`, `flair_median_z = 5.31` vs white-noise floor `median_z = 5.18`), collapsing `gpt-6.3-astra` to `9/16` (`reward = 0`, `stop = stop`).

## Classical CV & Medical-Registration Baselines

| Baseline | `patient_id` | `anterior_angle_deg` | `superior_quadrant` | Full 3-Field Match | Reward |
|---|---:|---:|---:|---:|---:|
| NOP (empty workspace) | 0 / 16 | 0 / 16 | 0 / 16 | 0 / 16 | 0 |
| Blind text-only (`scan_i -> patient_i, 0°, top_left`) | 0 / 16 | 0 / 16 | 4 / 16 | 0 / 16 | 0 |
| `SIFT + Ratio + Hungarian` | 0 / 16 | 0 / 16 | 6 / 16 | 0 / 16 | 0 |
| `ORB + Ratio + Hungarian` | 1 / 16 | 0 / 16 | 4 / 16 | 0 / 16 | 0 |
| `4-DoF 2D-FFT Raw-NCC + Hungarian` | 4 / 16 | 0 / 16 | 3 / 16 | 0 / 16 | 0 |
| `4-DoF 2D-FFT Inv-NCC + Hungarian` | 3 / 16 | 6 / 16 | 3 / 16 | 0 / 16 | 0 |
| `3-Scale 4-DoF 2D-FFT DarkCSF + Hungarian` | 3 / 16 | 6 / 16 | 7 / 16 | 2 / 16 | 0 |
| `5-Scale 4-DoF 2D-FFT MIND (Heinrich MedIA 2012) + Hung` | 2 / 16 | 13 / 16 | 3 / 16 | 0 / 16 | 0 |
| `5-Scale 4-DoF Soft-Vent + Local-HighPass + Hungarian` | 1 / 16 | 5 / 16 | 2 / 16 | 0 / 16 | 0 |
| `5-Scale 4-DoF 2D-FFT CFOG + Hungarian` | 4 / 16 | 13 / 16 | 4 / 16 | 1 / 16 | 0 |
| **Oracle (`solution/solve.sh`)** | **16 / 16** | **16 / 16** | **16 / 16** | **16 / 16** | **1** |

## Verification & Robustness Suite

- `scripts/validate_tasks.py --pr-base upstream/main`: **PASS** (`0` errors, `0` warnings)
- `scripts/audit_prompt_examples.py --task med-mri-oblique-001 --details`: **PASS** (`0` findings)
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-nan --strict-extreme-values`: **11/11 PASS**
- `authoring/test_verifier_regressions.py`: **22/22 PASS**
