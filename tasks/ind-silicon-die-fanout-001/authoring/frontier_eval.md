# Frontier Evaluation & Anti-Shortcut Evidence — `ind-silicon-die-fanout-001`

## Summary Table

| Evaluator / Baseline | Environment & Isolation | Reward | Nets Passed | Gate Recall (TP / GT) | FP | FN | F1 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Oracle (`solution/solve.sh`)** | Reference verification | **`1`** | `8 / 8` | `18 / 18` (`100.0%`) | `0` | `0` | `100.0%` |
| **Nop (no answer)** | Empty workspace | **`0`** | `0 / 8` | `0 / 18` (`0.0%`) | `0` | `18` | `0.0%` |
| **All-Empty Prior** | Predict `[]` for all nets | **`0`** | `2 / 8` (neg only) | `0 / 18` (`0.0%`) | `0` | `18` | `0.0%` |
| **Classical CV (`M1` flood-fill + slot detector, `t=95/110/125`)** | Non-VLM OpenCV pipeline | **`0`** | `0 / 8` | `0 / 18` (`0.0%`) | `12–39` | `18` | `0.0%` |
| **`GPT-6.3 Astra (xhigh)`** | Strictly OS-airgapped (`network_access=false`, `web_search=disabled`), full Python/CV, `33m41s`, `498,177` tok | **`0`** | **`5 / 8`** (failed `N01`, `N03`, `N08`) | `15 / 18` (`83.3%`) | `1` | `3` | `88.2%` |
| **`Gemini Neon (XHigh)`** | Strictly airgapped, full Python/CV + seam-normalized `HP-POLY` contrast maps | **`0`** | **`0 / 8`** | `4 / 18` (`22.2%`) | `13` | `14` | `22.9%` |
| **Blinded Local Gate Control (`GPT-6.3 Astra xhigh`)** | Strictly OS-airgapped, 18 blinded 4-choice panels (true enhancement gate vs. same-die depletion pull-up, buried contact, M1-to-poly via) | — | — | **`18 / 18` (`100.0%`)** | `0` | `0` | **`100.0%`** |

## Per-Net Breakdown (Frontier Models)

| Net ID | Region | GT Gates | `GPT-6.3 Astra (xhigh)` | `Gemini Neon (XHigh)` |
| :---: | :---: | :---: | :--- | :--- |
| `N01` | `die_a` | `3` | **FAIL** (`2/3` TP, `0` FP, `1` FN — missed `N01#2` `(970.2, 763.0)` inside dense parallel bus; matched errs `2.28, 6.13 px`) | **FAIL** (`0/3` TP, `0` FP, `3` FN — mistook net for negative control) |
| `N02` | `die_a` | `0` (neg) | PASS (`0/0`) | **FAIL** (`0/0` TP, `1` FP — lane-jumped onto foreign gate) |
| `N03` | `die_a` | `5` | **FAIL** (`4/5` TP, `1` FP, `1` FN — missed `800 px` western branch `N03#1` `(287.2, 664.1)` AND jumped onto adjacent net `nid=782` gate `t3171` at `(1001.0, 1029.0)`, `2.0 px` from GT `t3171`) | **FAIL** (`0/5` TP, `2` FP, `5` FN — lane-jumped onto adjacent branch) |
| `N04` | `die_a` | `3` | PASS (`3/3`, errs `0.51, 1.87, 4.14 px`) | **FAIL** (`0/3` TP, `3` FP, `3` FN) |
| `N05` | `die_b` | `1` | PASS (`1/1`, err `1.98 px`) | **FAIL** (`0/1` TP, `5` FP, `1` FN) |
| `N06` | `die_b` | `3` | PASS (`3/3`, errs `0.92, 4.97, 2.13 px`) | **FAIL** (`2/3` TP, `0` FP, `1` FN — errs `0.82, 1.94 px`) |
| `N07` | `die_b` | `0` (neg) | PASS (`0/0`) | **FAIL** (`0/0` TP, `2` FP) |
| `N08` | `die_b` | `3` | **FAIL** (`2/3` TP, `0` FP, `1` FN — missed southwestern branch `N08#1` `(717.5, 1253.8)`; matched errs `2.62, 1.84 px`) | **FAIL** (`2/3` TP, `0` FP, `1` FN — errs `9.87, 1.26 px`) |

## Key Diagnostic Conclusions

1. **Zero Local Optical Ambiguity**: In the blinded 4-choice local control, strictly airgapped `GPT-6.3 Astra (xhigh)` achieved **`18 / 18 (100.0%)`** distinguishing every single ground-truth enhancement-mode transistor gate (including all three gates `N01#2`, `N03#1`, `N08#1` missed during full-die tracing) from same-die depletion-mode pull-up loads, buried contacts, and M1-to-poly vias. Moreover, on the 15 gates Astra located during full-die tracing, localization error was `0.51–6.36 px` (well inside the `18.0 px` tolerance).
2. **True Hyper-Capacity Multi-Layer Tracing Bottleneck**: Neither frontier model failed on coordinate precision or physical gate recognition. Both failed due to long-range cross-layer branch exhaustion and lane-jumping across dense `8–12 px`-pitch parallel polysilicon/M1 buses (e.g., Astra's sole FP on `N03` was verified against the Visual6502 netlist to be `2.0 px` from foreign net `nid=782` transistor `t3171`, while dropping `N03`'s distant `800 px` western branch `t1255`).
3. **Zero Network / Leakage**: Both Codex CLI runs executed with OS-enforced `-c sandbox_workspace_write.network_access=false --web-search disabled`; log audits confirmed `0` network calls (`curl`/`wget`/`http://`/`https://`).
