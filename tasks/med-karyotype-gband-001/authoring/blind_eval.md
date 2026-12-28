# Airgapped Frontier Self-Evaluation — `med-karyotype-gband-001`

## 1. Execution Configuration

- **Model:** `GPT-6.3 Astra` (`reasoning_effort = xhigh`)
- **Harness:** `harbor==0.31.0` (`--agent codex --env docker`)
- **Airgapped Status:** Strictly airgapped (`web_search = disabled`, `web_search_calls = 0`, zero external internet access)
- **Runtime & Activity:** `50m 45s` (`3045.8 s`), `0` exceptions, `133` `exec` shell/Python calls, `64` `view_image` multimodal inspections of full spreads and rendered karyogram sheets, `96,116` output tokens (`75,662` reasoning tokens)
- **Schema Compliance:** `valid = true` (all 10 spreads and all 60 probes formatted cleanly under strict JSON checks)

## 2. Quantitative Results

| Metric | Score |
| :--- | :--- |
| **Binary Reward (`reward.txt`)** | **`0`** |
| **Exact 24-Class Accuracy** | **`10 / 60` (`16.7%`)** |
| **Denver-Group Accuracy (`A`–`G`, `Sex`)** | **`26 / 60` (`43.3%`)** |
| **Perfect Spreads (`6 / 6` exact)** | **`0 / 10`** |

### Breakdown by Denver Chromosome Group

| Group | Classes | Exact 24-Class | Denver-Group Match |
| :--- | :--- | :---: | :---: |
| **Group A** | `1, 2, 3` | **`3 / 3` (`100.0%`)** | `3 / 3` (`100.0%`) |
| **Group B** | `4, 5` | `1 / 6` (`16.7%`) | `3 / 6` (`50.0%`) |
| **Group C** | `6`–`12` | `4 / 18` (`22.2%`) | `12 / 18` (`66.7%`) |
| **Group D** | `13, 14, 15` | `1 / 9` (`11.1%`) | `4 / 9` (`44.4%`) |
| **Group E** | `16, 17, 18` | `1 / 12` (`8.3%`) | `3 / 12` (`25.0%`) |
| **Group F** | `19, 20` | `0 / 4` (`0.0%`) | `0 / 4` (`0.0%`) |
| **Group G** | `21, 22` | `0 / 3` (`0.0%`) | `1 / 3` (`33.3%`) |
| **Sex** | `X, Y` | `0 / 5` (`0.0%`) | `0 / 5` (`0.0%`) |

### Breakdown by Spread

| Spread | True Karyotype | Exact Probes | Denver Group | Exact Spread |
| :--- | :---: | :---: | :---: | :---: |
| `spread_01` | `46,XX` | `2 / 6` | `3 / 6` | No |
| `spread_02` | `46,XY` | `0 / 6` | `2 / 6` | No |
| `spread_03` | `46,XY` | `2 / 6` | `3 / 6` | No |
| `spread_04` | `46,XY` | `1 / 6` | `3 / 6` | No |
| `spread_05` | `46,XY` | `1 / 6` | `2 / 6` | No |
| `spread_06` | `46,XX` | `3 / 6` | `5 / 6` | No |
| `spread_07` | `46,XX` | `0 / 6` | `0 / 6` | No |
| `spread_08` | `46,XX` | `1 / 6` | `2 / 6` | No |
| `spread_09` | `46,XY` | `0 / 6` | `4 / 6` | No |
| `spread_10` | `46,XX` | `0 / 6` | `2 / 6` | No |

## 3. Failure Analysis

The model wrote custom OpenCV scripts to segment chromosomes, sort all components per spread by length/area, render multi-chromosome karyogram sheets, and inspect `64` visual crops via `view_image`. Achieving **`3 / 3` (`100%`)** on Group A (`1`, `2`, `3`) confirms full comprehension of the coordinate system, prompt, and 24-class schema without tooling or formatting failure.

Its failure stems directly from the core **Hyper-Capacity** visual bottleneck of clinical metaphase karyotyping:
1. **Intra-group Giemsa banding & homologous pairing collapse:** Within Denver Group C (`6`–`12`), the model recognized the broad size group (`12 / 18 = 66.7%` group-level) but failed to distinguish individual G-band landmarks (`6` vs `7` vs `8` vs `10` vs `11` vs `12`), dropping to `4 / 18` (`22.2%`) exact. Similar collapses occurred in Group B (`1 / 6`), Group D (`1 / 9`), and Group E (`1 / 12`).
2. **Global 46-chromosome size-rank drift:** Because overlapping and curved chromosomes distort naive connected-component sorting, small-to-medium chromosomes systematically drifted down one Denver group (`F -> G` on all `4 / 4` Group F probes; `E -> F` on `5 / 12` Group E probes [`spread_05/P02`, `spread_05/P06`, `spread_06/P05`, `spread_07/P03`, `spread_10/P03`]; `spread_07` suffered a spread-wide rank shift scoring `0 / 6` even at Denver-group level).
3. **Sex-chromosome & diploid parity failure (`0 / 5`):** The model missed all `3` queried `X` chromosomes (misassigned to Group C `11`/`12`) and both queried `Y` chromosomes (misassigned to `20`/`21`: `spread_05/P05` `Y -> 21` and `spread_09/P01` `Y -> 20`), and hallucinated `"Y"` in `spread_07` (`46,XX` female).

## 4. Comparison Against Classical CV & LOPO ML Baselines

Archived in `authoring/anti_cv_results.json` (reproducible via `authoring/anti_cv_benchmark.py` across 66 geometric, Hu-moment, geodesic medial-axis banding, and spectral features):

| Baseline | Exact Probes | Accuracy | Perfect Spreads | Reward |
| :--- | :---: | :---: | :---: | :---: |
| Blind text-only mode prior | `5 / 60` | `8.3%` | `0 / 10` | `0` |
| Airgapped zero-shot ISCN morphometry | `10 / 60` | `16.7%` | `0 / 10` | `0` |
| Airgapped zero-shot ISCN 400-band ideogram 1D banding | `12 / 60` | `20.0%` | `0 / 10` | `0` |
| LOPO Logistic Regression (66D) | `20 / 60` | `33.3%` | `0 / 10` | `0` |
| LOPO RBF-SVM (66D) | `17 / 60` | `28.3%` | `0 / 10` | `0` |
| LOPO k-NN (`k = 3`, 66D) | `16 / 60` | `26.7%` | `0 / 10` | `0` |
| LOPO Random Forest (400 trees, 66D) | `18 / 60` | `30.0%` | `0 / 10` | `0` |
| LOPO ExtraTrees (400 trees, 66D) | `23 / 60` | `38.3%` | `0 / 10` | `0` |
| LOPO MLP (`128-64`, 66D) | `14 / 60` | `23.3%` | `0 / 10` | `0` |
| LOPO Flip-Invariant 1D Geodesic Banding 1-NN | `22 / 60` | `36.7%` | `0 / 10` | `0` |
| **`GPT-6.3 Astra (xhigh, airgapped)`** | **`10 / 60`** | **`16.7%`** | **`0 / 10`** | **`0`** |

Archived sanitized logs: `authoring/astra_xhigh/answer.json`, `authoring/astra_xhigh/report.json`, and `authoring/astra_xhigh/run_summary.json`.
