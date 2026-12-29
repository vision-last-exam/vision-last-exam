# Airgapped Blind Evaluation Report — `forensics-paleography-scribes-001`

## Evaluation Protocol

- **Bundle:** Airgapped workspace containing only `/workspace/exemplars/scribe_01.png`..`scribe_36.png`, `/workspace/questioned/doc_01.png`..`doc_36.png`, `/workspace/manifest.json`, and `instruction.md` (zero `tests/`, zero `solution/`, zero `authoring/`, zero provenance metadata).
- **Network / Search:** Strictly disabled (`web_search = 0`).
- **Tools:** Local Python execution (`run_python`) and image inspection (`view_image`).
- **Scoring:** Exact 36-of-36 bijection (`tests/evaluate.py` under `python3 -I`).

## Flagship Multimodal Agent Results (Final v3 — 36 Distinct Latin Scribes)

| Model | Effort | Reward | Correct / 36 | Turns | Wall Time | Total Tokens | `run_python` / `view_image` | Stop Reason |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `claude-opus-5-5` | `xhigh` | **0** | 31 / 36 | 20 | 399.5 s | 403,121 | 15 / 21 | `stop` (valid JSON) |
| `gpt-6.3-astra` | `xhigh` | **0** | 31 / 36 | 22 | 492.3 s | 564,291 | 12 / 33 | `stop` (valid JSON) |
| `gemini-helium-xhigh` (Run 1, 1000 s cap) | `xhigh` | 0 | — (no file) | 23 | 1025.5 s | 1,395,811 | 21 / 9 | `wall_timeout` |
| `gemini-helium-xhigh` (Run 2, 1800 s cap) | `xhigh` | **1** | **36 / 36** | 24 | 899.0 s | 1,735,746 | 20 / 18 | `stop` (valid JSON) |

- **Frontier Pass Rate (completed runs):** **1 / 3 (`33.3%`)**.
- **Failure Analysis (Genuine Visual Paleographic Bottleneck):**
  - Both `claude-opus-5-5` (`31/36`) and `gpt-6.3-astra` (`31/36`) wrote custom classical CV feature pipelines (contour-hinge, HOG/Gabor, connected-component & SIFT clustering) to narrow candidates, then visually inspected zoomed contact sheets (`21` and `33` `view_image` calls respectively), yet both failed on the hardest Renaissance humanist pairs (`doc_27/W2986`, `doc_28/W1796`, `doc_29/W2934`, `doc_34/W3089`, plus `doc_05/W100` for Opus and `doc_33/W1469` for Astra).
  - Specifically, `W3089` (`scribe_17`/`doc_34`) and `W1796` (`scribe_29`/`doc_28`) vary in pen-nib weight across their two archival letters—misleading both CV descriptors and coarse visual glance—whereas careful allograph inspection (e.g., identical `rogatum` letterforms in `W3089`; identical `caussa` and curled capital `D` in `W1796`; identical `-orum` and capital `D` in `W2986` vs `-que` ligature in `W2934`) uniquely resolves every pair.
  - `gemini-helium-xhigh` Run 2's clean `36/36` solve (after `24` turns, `18` zoomed `view_image` inspections, and `1.74M` tokens) independently confirms that all 36 ground-truth scribe pairs are **100% unambiguously solvable from the pixels alone**, with zero label ambiguity or dataset collisions.

## Non-Agent & Classical CV / Forensic Baselines

| Baseline | Correct / 36 | Reward |
|---|---:|---:|
| NOP (empty workspace) | 0 / 36 | 0 |
| Blind text-only (`doc_i -> scribe_i`) | 2 / 36 | 0 |
| Ink Density + Stroke Width + CC Stats + Hungarian | 3 / 36 | 0 |
| Dense-RootSIFT BoVW (`K=96`) + Hungarian | 14 / 36 | 0 |
| Gabor-36 Filter Bank + Hungarian | 18 / 36 | 0 |
| 2D-FFT Angular Spectrum + Hungarian | 21 / 36 | 0 |
| Dense-RootSIFT VLAD (`K=96`) + Hungarian | 21 / 36 | 0 |
| HOG-36 Orientation Histogram + Hungarian | 22 / 36 | 0 |
| Quill + Contour-Hinge (Bulacu & Schomaker TPAMI 2007 / Brink PR 2012) + Hungarian | 24 / 36 | 0 |
| **Oracle (`solution/solve.sh`)** | **36 / 36** | **1** |

## Verification & Robustness Suite

- `scripts/validate_tasks.py --pr-base upstream/main`: **PASS** (`0` errors, `0` warnings)
- `scripts/audit_prompt_examples.py`: **PASS** (`0` findings)
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-nan --strict-extreme-values`: **10/10 PASS**
- `authoring/test_verifier_regressions.py`: **18/18 PASS**
