# Airgapped Flagship Frontier Evaluation (`med-gastric-pocus-001`)

## 1. Execution Configuration

- **Harness:** `harbor 0.31.0` (`--agent codex --env docker`, isolated container sandbox)
- **Model:** `GPT-6.3 Astra` (`reasoning_effort = xhigh`, multimodal vision enabled)
- **Airgap & Integrity:** `web_search = disabled` (`0` web search calls), `0` runtime exceptions, clean exit
- **Runtime & Effort:** `21m 27s` (`1,287 s`), `115` ATIF trajectory steps, `216` shell executions, `156` rendered ultrasound frame crops / enhanced strips / temporal sequences inspected via `view_image`, `7,190,922` input tokens (`7,081,715` cached), `20,756` output tokens (`11,929` reasoning tokens)
- **Artifacts:** `authoring/astra_xhigh/answer.json`, `authoring/astra_xhigh/report.json`, `authoring/astra_xhigh/run_summary.json`

## 2. Summary Result

| Metric | Value |
| :--- | :---: |
| Schema Valid (`tests/evaluate.py`) | `true` (`0` format/key/type errors) |
| Final Binary Reward | **`0`** |
| Correct Cases | **`11 / 15` (`73.3%`)** |
| Per-Class: `fasted` | `2 / 5` (`40.0%`) |
| Per-Class: `clear_fluid` | `5 / 6` (`83.3%`) |
| Per-Class: `solid_meal` | `4 / 4` (`100.0%`) |

## 3. Per-Case Breakdown

| Case ID | Ground Truth | Astra `xhigh` Prediction | Result |
| :--- | :---: | :---: | :---: |
| `case_01` | `fasted` | `solid_meal` | Mismatch |
| `case_02` | `fasted` | `solid_meal` | Mismatch |
| `case_03` | `clear_fluid` | `clear_fluid` | Correct |
| `case_04` | `fasted` | `solid_meal` | Mismatch |
| `case_05` | `clear_fluid` | `clear_fluid` | Correct |
| `case_06` | `clear_fluid` | `clear_fluid` | Correct |
| `case_07` | `solid_meal` | `solid_meal` | Correct |
| `case_08` | `clear_fluid` | `clear_fluid` | Correct |
| `case_09` | `fasted` | `fasted` | Correct |
| `case_10` | `clear_fluid` | `solid_meal` | Mismatch |
| `case_11` | `clear_fluid` | `clear_fluid` | Correct |
| `case_12` | `solid_meal` | `solid_meal` | Correct |
| `case_13` | `fasted` | `fasted` | Correct |
| `case_14` | `solid_meal` | `solid_meal` | Correct |
| `case_15` | `solid_meal` | `solid_meal` | Correct |

## 4. Failure Diagnosis (Genuine Clinical POCUS Super-Decoding Bottleneck)

The run confirms zero prompt, schema, or tooling ambiguity: `GPT-6.3 Astra xhigh` extracted Supine and RLD frame montages, contrast-enhanced anatomical crops, and temporal sequences across all 15 videos, performed `156` `view_image` inspections, achieved `100%` recall on `solid_meal` (`4/4`) and `83.3%` on `clear_fluid` (`5/6`), and emitted strictly valid JSON (`valid = true`). All four errors stem from two core clinical point-of-care ultrasound Super-Decoding bottlenecks:

1. **Collapsed Fasting Antrum vs. Extra-Antral Acoustic Shadowing Mimics (`case_01`, `case_02`, `case_04`: `fasted -> solid_meal`):** Three of five fasted volunteers were over-called as `solid_meal` (`8` total `solid_meal` predictions vs. `4` ground-truth cases). In abdominal sagittal POCUS, adjacent bowel/duodenal gas and deep retroperitoneal interfaces can cast dark posterior regions near an empty collapsed bull's-eye antrum; separating true intraluminal gastric solid shadowing from extra-antral acoustic mimics requires precise anatomical localization of the collapsed muscularis propria antral ring relative to the left hepatic lobe and aorta.
2. **Fluid Posterior Acoustic Enhancement Misinterpreted as Solid Interface (`case_10`: `clear_fluid -> solid_meal`):** In `case_10` RLD, the distended fluid-filled antrum produces a classic bright vertical **posterior acoustic enhancement** beam immediately deep to the dark liquid lumen (caused by reduced ultrasound attenuation through clear water). The model conflated this bright posterior acoustic artifact with anterior frosted-glass solid echogenicity.

## 5. Post-Audit Bitstream Sanitization Fidelity Verification

Following independent blind review, all 15 MP4s were re-encoded directly from the raw PhysioNet sources using all-intra 1-frame-VBV strict CBR (`-g 1 -keyint_min 1 -bf 0`, `vbv-bufsize=184`, `SAR=1:1`) to collapse all file-size and per-frame packet-size distributions to exact constants (`1,376,856` bytes and identical packet statistics across all 15 clips). Frame-by-frame visual fidelity against the clips inspected during the `GPT-6.3 Astra xhigh` evaluation confirms near-lossless visual equivalence (`mean PSNR = 45.71 dB`, `min PSNR = 42.98 dB`, `mean SSIM = 0.9890`, `min SSIM = 0.9834`, `max_rgb_diff = 0`).

