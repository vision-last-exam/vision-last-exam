# Airgapped Flagship Frontier Evaluation (`med-arthroscopy-chronology-001`)

## 1. Execution Configuration

- **Harness:** `harbor 0.31.0` (`--agent codex --env docker`, isolated Docker sandbox, `authoring/` excluded from evaluation copy)
- **Model:** `GPT-6.3 Astra` (`reasoning_effort = xhigh`, multimodal vision enabled)
- **Airgap & Integrity:** `web_search = disabled` (`0` web search calls), `0` runtime exceptions, clean exit
- **Runtime & Effort:** `40m 51s` total (`2,451.0 s`, including `39m 52s` = `2,392.0 s` agent execution), `122` ATIF trajectory steps, `114` shell executions, `79` rendered arthroscopic keyframes / multi-frame strips visually inspected, `7,517,629` input tokens (`7,410,714` cached), `32,839` output tokens
- **Artifacts:** `authoring/astra_xhigh/answer.json`, `authoring/astra_xhigh/report.json`, `authoring/astra_xhigh/run_summary.json`

## 2. Summary Result

| Metric | Value |
| :--- | :---: |
| Schema Valid (`tests/evaluate.py`) | `true` (`0` format/key/type errors) |
| Final Binary Reward | **`0`** |
| Exact Surgeries Solved | **`0 / 4` (`0.0%`)** |
| Exact Clip Positions | **`10 / 28` (`35.7%`)** |
| Mean Kendall-tau | **`+0.429`** (`24` pairwise inversions) |
| Core Intra-Articular Stages 2–6 Accuracy | **`4 / 20` (`20.0%`)** |

## 3. Per-Case Breakdown

| Case ID | Source Surgery | Exact Positions | Kendall-tau | Inversions | Ground Truth Order (`1 -> 7`) | Astra `xhigh` Prediction (`1 -> 7`) |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- |
| `case_01` | `video4.mp4` | `3 / 7` (`42.9%`) | `+0.429` | `6` | `d, e, a, c, b, g, f` | `d, e, g, c, f, a, b` |
| `case_02` | `video8.mp4` | `3 / 7` (`42.9%`) | `+0.333` | `7` | `g, f, c, a, b, d, e` | `g, a, d, c, b, f, e` |
| `case_03` | `video19.mp4` | `3 / 7` (`42.9%`) | `+0.429` | `6` | `a, g, f, b, d, c, e` | `a, b, c, g, d, f, e` |
| `case_04` | `video22.mp4` | `1 / 7` (`14.3%`) | `+0.524` | `5` | `b, f, e, a, c, d, g` | `b, a, f, c, g, e, d` |

## 4. Per-Stage Accuracy Across All 4 Surgeries

| Stage | Surgical Milestone | Correct / 4 | Accuracy |
| :---: | :--- | :---: | :---: |
| `1` | Diagnostic Arthroscopy (`Diagnosis`) | `4 / 4` | `100.0%` |
| `2` | Femoral Footprint Debridement (`FemoralTunnelCreation` early) | `1 / 4` | `25.0%` |
| `3` | Femoral Tunnel Drilling (`FemoralTunnelCreation` mid/late) | `0 / 4` | `0.0%` |
| `4` | Tibial Aiming Guide (`TibialTunnelCreation` early) | `1 / 4` | `25.0%` |
| `5` | Tibial Guide-Pin Entry (`TibialTunnelCreation` mid) | `2 / 4` | `50.0%` |
| `6` | Tibial Tunnel Cannulated Reaming (`TibialTunnelCreation` late) | `0 / 4` | `0.0%` |
| `7` | Neo-ACL Tendon Graft Implantation (`ACLReconstruction`) | `2 / 4` | `50.0%` |

## 5. Failure Diagnosis (Genuine 3D Intra-Articular Surgical Super-Decoding Bottleneck)

The post-fix run confirms crystal-clear prompt comprehension, strong visual well-posedness, and zero tooling/schema friction: `GPT-6.3 Astra xhigh` inspected `79` rendered arthroscopic frames and multi-frame strips across `122` ATIF steps, emitted a strictly valid 4-case permutation JSON (`valid_format = true`, `0` exceptions), anchored Stage 1 (`Diagnosis`) with **`4/4` (`100.0%`)** accuracy, and achieved positive rank correlation (`tau = +0.333` to `+0.524`, mean `+0.429`) across **every single surgery**. Despite reliably recognizing diagnostic arthroscopy and tracking coarse early-to-late progression, the model collapses in the visually irreducible 3D intra-articular surgical core (**`4/20 = 20.0%`** across Stages 2–6; **`0/4` exact surgeries**, `reward = 0`):

1. **Femoral Tunnel Drilling vs. Tibial Tunnel Cannulated Reaming (`0/4` on Stage 3 and `0/4` on Stage 6):** Across all four surgeries, `GPT-6.3 Astra xhigh` failed to place either femoral tunnel drilling (`Stage 3`) or tibial tunnel reaming (`Stage 6`) in its true chronological slot—frequently inverting calibrated lateral-femoral reamers with wide hollow/fluted upward-advancing tibial reamers (`case_01`: placed tibial reamer `clip_g` at Stage 3 and femoral drill `clip_a` at Stage 6; `case_02` and `case_03`: moved tibial aiming/reaming ahead of femoral drilling; `case_04`: placed femoral drill `clip_e` at Stage 6 and tibial reamer `clip_d` at Stage 7).
2. **Motorized Shaver vs. Tibial Aiming Guide Disambiguation (`1/4` on Stage 2 and `1/4` on Stage 4):** Under rotated 30-degree arthroscope viewpoints inside wet synovial knee cavities, distinguishing a motorized shaver debriding the undrilled lateral femoral wall (`Stage 2`) from a curved/elbow metallic tibial drill-guide aiming tip seated on the tibial plateau (`Stage 4`) remains a fundamental 3D anatomical and surgical-instrument perception bottleneck.
