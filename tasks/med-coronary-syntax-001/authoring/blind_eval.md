# Airgapped Flagship Frontier Evaluation (`med-coronary-syntax-001`)

## 1. Execution Configuration

- **Harness:** `harbor 0.31.0` (`--agent codex --env docker`, isolated container sandbox)
- **Model:** `GPT-6.3 Astra` (`reasoning_effort = xhigh`, multimodal vision enabled)
- **Airgap & Integrity:** `web_search = disabled` (`0` web search calls), `0` runtime exceptions, clean exit
- **Runtime & Effort:** `1h 15m 26s` (`4,526 s`), `159` trajectory steps, `113` rendered fluoroscopy / blackhat / Frangi / DSA / wash-in / zoom PNGs inspected via `view_image`, `12,780,282` input tokens (`12,621,859` cached), `54,542` output tokens
- **Artifacts:** `authoring/astra_xhigh/answer.json`, `authoring/astra_xhigh/report.json`, `authoring/astra_xhigh/run_summary.json`

## 2. Summary Result

| Metric | Value |
| :--- | :---: |
| Schema Valid (`tests/evaluate.py`) | `true` (`0` format/key/type errors) |
| Final Binary Reward | **`0`** |
| Correct Probes | **`24 / 50` (`48.0%`)** |
| Perfect Clips (`5/5`) | **`2 / 10`** (`clip_01`, `clip_05`) |
| LCA vs. RCA Side Errors | `0 / 50` (`100%` arterial-tree side accuracy) |

## 3. Per-Clip & Per-Class Breakdown

| Clip | Tree | C-Arm `(Primary, Secondary)` | Correct | Mismatches (`Probe: GT -> Pred`) |
| :--- | :---: | :---: | :---: | :--- |
| `clip_01` | RCA | `(+8.0°, +25.6°)` LAO Cranial | `5 / 5` | None |
| `clip_02` | LCA | `(-2.8°, +23.4°)` AP Cranial | `3 / 5` | `P03: DIAG -> LAD`, `P05: OM -> LCX` |
| `clip_03` | RCA | `(+26.9°, +6.4°)` LAO Cranial | `4 / 5` | `P03: PLB -> RCA_main` |
| `clip_04` | LCA | `(-1.4°, -39.8°)` AP Caudal | `0 / 5` | `P01: LCX -> LAD`, `P02: LAD -> LCX`, `P03: LAD -> LCX`, `P04: LAD -> LCX`, `P05: OM -> DIAG` |
| `clip_05` | RCA | `(+31.8°, -6.5°)` LAO Caudal | `5 / 5` | None |
| `clip_06` | LCA | `(-38.7°, -16.5°)` RAO Caudal | `3 / 5` | `P02: DIAG -> LAD`, `P05: OM -> DIAG` |
| `clip_07` | LCA | `(+4.9°, -36.8°)` AP Caudal | `0 / 5` | `P01: LAD -> LCX`, `P02: DIAG -> OM`, `P03: OM -> DIAG`, `P04: LCX -> LAD`, `P05: LCX -> LAD` |
| `clip_08` | LCA | `(-33.9°, -22.4°)` RAO Caudal | `0 / 5` | `P01: LCX -> LAD`, `P02: OM -> DIAG`, `P03: LAD -> LCX`, `P04: OM -> DIAG`, `P05: DIAG -> LCX` |
| `clip_09` | RCA | `(+30.8°, +0.4°)` LAO | `3 / 5` | `P03: PDA -> RCA_main`, `P04: PLB -> PDA` |
| `clip_10` | LCA | `(+2.7°, -42.8°)` AP Caudal | `1 / 5` | `P01: LAD -> LCX`, `P02: LAD -> LCX`, `P03: DIAG -> LCX`, `P05: LCX -> LAD` |

Per-class accuracy: `RCA_main 9/9 (100.0%)`, `PDA 3/4 (75.0%)`, `PLB 5/7 (71.4%)`, `LAD 5/12 (41.7%)`, `LCX 1/6 (16.7%)`, `OM 1/7 (14.3%)`, `DIAG 0/5 (0.0%)`.

## 4. Failure Diagnosis (Genuine Clinical Super-Decoding Bottleneck)

The run confirms zero prompt, schema, or tooling ambiguity: `GPT-6.3 Astra xhigh` wrote custom Python pipelines to render high-resolution query overlays, morphological blackhat maps, Frangi vesselness maps, DSA subtraction images, zoom crops, and contrast-bolus cine strips, visually inspected `113` PNGs, made `0 / 50` LCA/RCA side mistakes, achieved `9 / 9 (100%)` on `RCA_main`, and solved `clip_01` and `clip_05` perfectly (`5/5`). All `26` errors arise directly from two core 3D-to-2D angiographic Super-Decoding bottlenecks:

1. **Caudal C-Arm 3D-to-2D Projection Inversion (`clip_04`: `0/5`, `clip_07`: `0/5`, `clip_08`: `0/5`, `clip_10`: `1/5`):** Across all four steep caudal LCA views (`-22.4°` to `-42.8°`), the model inverted the projected LAD+DIAG and LCX+OM arterial trees (`19 / 20` probes wrong), mapping superiorly projected LAD trunks to `LCX` and inferiorly descending LCx trunks to `LAD`.
2. **Bifurcation Hierarchy & Distal Crux Attribution (`clip_02`: `3/5`, `clip_03`: `4/5`, `clip_06`: `3/5`, `clip_09`: `3/5`):** Even when correctly orienting the primary arterial tree, the model confused side branches with main trunks (`clip_02.P03` and `clip_06.P02` `DIAG -> LAD`; `clip_02.P05` `OM -> LCX`; `clip_06.P05` `OM -> DIAG`) and mislocalized distal RCA crux boundaries between `RCA_main`, `PDA`, and `PLB` (`clip_03.P03`, `clip_09.P03`, `clip_09.P04`).
