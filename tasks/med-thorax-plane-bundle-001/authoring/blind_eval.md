# Airgapped Frontier Self-Evaluation & Adversarial Baseline Report (`med-thorax-plane-bundle-001`)

## 1. Harbor Docker Environment Verification

- **Oracle (`harbor run -p tasks/med-thorax-plane-bundle-001 --agent oracle`):** `reward = 1.000`, `exceptions = 0`, `356.5 s` (`4/4` exact bundles, `24/24` dihedral angles within `±5.0°`, mean error `0.1492°`, max error `0.6030°`).
- **Nop (`harbor run -p tasks/med-thorax-plane-bundle-001 --agent nop`):** `reward = 0.000`, `exceptions = 0`, `11 s`.
- **Verifier Robustness (`scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-extreme-values`):** `11/11` probes PASS (plus `58/58` adversarial fuzz tests in `authoring/fuzz_verifier.py`).
- **Validator & Media Audit (`scripts/validate_tasks.py`, `scripts/prescreen_media.py`, `exiftool`):** `0` errors, `0` warnings, `0` prompt example leaks, `0` periodic series, `16` lossless `224×224` 8-bit grayscale PNGs (`266.7 KiB`, `273,071 bytes`), strictly `[IHDR, IDAT, IEND]` chunks, zero faces (`strict_zero_face`), zero scanner tables.

## 2. Airgapped Frontier Model Evaluation (`GPT-6.3 Astra`, `xhigh` reasoning)

- **Setup:** Isolated Harbor Docker container (`codex` harness, `model = openai/medx/gpt-6.3-astra`, `reasoning_effort = xhigh`, `disable_web_search = true`, `authoring/` excluded from the eval copy, `web_search_calls = 0`, `cpus = 2`, `memory_mb = 3072`, `agent.timeout_sec = 5400`). *(Two earlier attempts aborted on upstream `502 EOF` / HTTP/2 drops on `api.medx-pku.com` at 16 min and turn 1; this completed run experienced zero gateway errors.)*
- **Outcome:** **`reward = 0`** | **`AgentTimeoutError`** at `5414 s` (`1h 30m 14s`), `valid_submission = false` (`missing file: /workspace/answer.json`).
  - Final submitted breakdown: **`0/4` exact bundles**, **`0/24` co-bundle pairs**, **`0/24` dihedral angles**.
  - Usage: `69` shell command executions, `28` saved agent visual renders, `35,123,833` input tokens (`34,679,478` cached), `171,832` output tokens, `$24.30` API cost.
- **Root-Cause Failure Diagnosis:**
  1. Astra correctly inferred the physical problem (separating the 4 Hounsfield windows, matching 1D intersection lines across oblique slices, checking rank-3 Gram eigenvalues of `cos(θ_ij)`), demonstrating well-posedness.
  2. Across `74` distinct 4-slice hypotheses explored, Astra surfaced `2/4` true bundles (`[1, 2, 6, 13]` and `[5, 7, 9, 12]`), never discovered `[3, 4, 8, 16]` or `[10, 11, 14, 15]`, and repeatedly locked onto decoy bundle `[1, 2, 11, 13]` (swapping `slice_06.png` for `slice_11.png`, both lung windows).
  3. On dihedral-angle recovery, Astra relied on coarse Radon centerlines and direct `differential_evolution` pose search (`joint_oriented.py`, `joint_edgeor.py`, `joint_center.py`, `joint_huwin.py`, `joint_reverse.py`) instead of exact clamped common-HU multiscale chord refinement plus `5→6` closed-form tetrahedral completion and Gauss–Lagrange spherical trigonometry, collapsing into degenerate/wrong-chirality local minima (`0.03°`, `155.5°`, `174.0°`) before timing out without writing `/workspace/answer.json`.

## 3. Non-Target Shortcut & Classical CV / ML Baselines (`0/9` Pass)

All 9 attacks in `authoring/classical_cv_baselines.py` (archived in `authoring/baseline_results.json`) scored **`reward = 0`** (`0/4` exact bundles, `0/24` dihedral angles):

| Baseline Attack | `reward` | `bundles` | `co_pairs` | `ang_ok` |
| :--- | :---: | :---: | :---: | :---: |
| 1. 0-px metadata / PNG filesize sort | `0` | `0/4` | `9/24` (`p = 0.033`) | `0/24` |
| 2. Blind prompt-only cyclic + `90°` | `0` | `0/4` | `8/24` | `0/24` |
| 3. Intensity-histogram balanced KMeans + `90°` | `0` | `0/4` | `0/24` | `0/24` |
| 4a. Texture / gradient / Hu-moment KMeans + `90°` | `0` | `0/4` | `2/24` | `0/24` |
| 4b. *[Upper bound]* Supervised LOPO Random Forest | `0` | — | slice acc `1/16` (chance `4/16`) | — |
| 5. SIFT + Lowe ratio + RANSAC homography | `0` | `0/4` | `6/24` | `0/24` |
| 6. ORB + Hamming BFMatcher | `0` | `0/4` | `4/24` | `0/24` |
| 7. OpenCV `phaseCorrelate` | `0` | `0/4` | `4/24` | `0/24` |
| 8. SimpleITK 2D Mattes Mutual Information | `0` | `0/4` | `6/24` | `0/24` |
| 9. Naive unshifted 1D Radon dot-product matmul | `0` | `0/4` | `6/24` | `0/24` |

*(Additional adversarial check: even within-window PNG Deflate byte-size ranking yielded `15/24` co-pairs and `1/4` exact bundle `s0543` due to natural anatomical FOV fill, yet still `0/24` dihedral angles and `reward = 0`.)*

## 4. Independent Fresh-Context Blind Review

Read-only fresh-context reviewer (`@hongxing-pan` persona, full 18-gate audit against `prescreen_rubric.md` + `docs/TASK_DESIGN.md` + raw PNG visual inspection) returned **`VERDICT: [Strong Accept]`** with `0` blocking design/media/schema/verifier/license/collision defects (conditional on this Gate 5 Astra run completing with `reward = 0`).
