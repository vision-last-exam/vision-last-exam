# Ground-Truth Volumetric Evidence & Solvability Audit — `med-abdominal-volratio-001`

## 1. Mathematical Well-Posedness (Cavalieri Integration vs Full 3D Radiologist GT)

All 16 cases are drawn from the official validation split of **AMOS22** (`CC-BY-4.0`, Ji et al., NeurIPS 2022) under objective anatomical completeness and image quality criteria (`512×512` clinical abdominal CT spanning the natural clinical mix of **9 non-contrast** and **7 contrast-enhanced** scans, zero organ truncation, zero gross renal cysts or splenic infarcts, empty first/last boundary slices `slice_01` and `slice_16` on a constant-stride 16-slice axial stack, and Cavalieri discretization error `<= 0.96%`):

- **Exact rank equivalence**: The full-resolution 3D radiologist ground-truth ranking (`ratio_3d`) and the 16-slice Cavalieri stack ranking (`ratio_16slice_cavalieri`) are **100% identical** (`16/16`).
- **Signal-to-discretization margin**: Every consecutive pair in the true ranking is separated by **`+9.3%` to `+30.7%`** (`> 8×` larger than the worst-case Cavalieri discretization error of **`0.96%`** and well above clinical radiologist inter-observer volume variance of `~2–4%`).
- **Scale & metadata invariance**: Because $R = V_{\text{spleen}} / (V_{\text{LK}} + V_{\text{RK}})$ is a dimensionless intra-scan volume ratio, in-plane pixel spacing $(\Delta x, \Delta y)$ and constant inter-slice stride $(k \cdot \Delta z)$ cancel out identically — zero sidecar metadata is required or provided.
- **Anti-2D-surrogate proof**: Even an **oracle** given the exact radiologist GT mask on each patient's peak single slice (`R_peak`) suffers multiple strict rank inversions across the 16 patients, and active-slice-count ratios (`active_sp / active_kd`) are non-monotonic — proving genuine multi-slice 3D integration is strictly necessary.

Annotated GT segmentation overlays (green = spleen, cyan = right kidney, yellow = left kidney) for every slice of all 16 cases are committed in `authoring/annotated_gt_overlays/`.

| Rank | Case ID | AMOS22 ID | Phase | Spleen (mL) | RK + LK (mL) | True 3D Ratio $R_{\text{3D}}$ | 16-Slice Ratio $R_{16}$ (Err) | Gap vs Prev (3D / 16-sl) | Peak-Slice Oracle $R_{\text{peak}}$ | Active Slices (Sp/Kd) | Median HU (Sp/Kd/Ao) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | `case_12` | `amos_0284` | non-contrast | `91.0` | `141.5 + 153.3` | **`0.3087`** | `0.3090` (`0.10%`) | `—` | `0.433` | `8/11` | `44/32/40` |
| 2 | `case_03` | `amos_0250` | contrast-enhanced | `98.5` | `125.9 + 135.6` | **`0.3768`** | `0.3777` (`0.25%`) | `+22.0% / +22.2%` | `0.714` | `6/11` | `135/136/193` |
| 3 | `case_07` | `amos_0280` | non-contrast | `136.8` | `133.4 + 155.8` | **`0.4729`** | `0.4746` (`0.36%`) | `+25.5% / +25.7%` | `0.665` | `8/11` | `55/40/41` |
| 4 | `case_13` | `amos_0334` | contrast-enhanced | `137.5` | `125.4 + 131.6` | **`0.5347`** | `0.5318` (`0.55%`) | `+13.1% / +12.0%` | `0.678` | `10/11` | `98/116/444` |
| 5 | `case_16` | `amos_0063` | contrast-enhanced | `160.1` | `133.6 + 135.9` | **`0.5940`** | `0.5905` (`0.58%`) | `+11.1% / +11.0%` | `0.845` | `5/8` | `77/154/95` |
| 6 | `case_09` | `amos_0286` | non-contrast | `158.3` | `122.7 + 121.2` | **`0.6491`** | `0.6468` (`0.35%`) | `+9.3% / +9.5%` | `0.935` | `7/9` | `50/33/44` |
| 7 | `case_05` | `amos_0339` | non-contrast | `218.1` | `133.1 + 170.3` | **`0.7188`** | `0.7228` (`0.55%`) | `+10.7% / +11.7%` | `1.002` | `8/10` | `50/32/40` |
| 8 | `case_10` | `amos_0018` | contrast-enhanced | `244.9` | `149.5 + 146.4` | **`0.8277`** | `0.8207` (`0.84%`) | `+15.1% / +13.6%` | `0.913` | `6/7` | `85/164/103` |
| 9 | `case_01` | `amos_0090` | contrast-enhanced | `323.5` | `167.9 + 185.1` | **`0.9165`** | `0.9253` (`0.96%`) | `+10.7% / +12.7%` | `0.973` | `8/8` | `82/115/104` |
| 10 | `case_02` | `amos_0309` | contrast-enhanced | `280.6` | `121.8 + 149.8` | **`1.0332`** | `1.0341` (`0.09%`) | `+12.7% / +11.8%` | `1.344` | `7/10` | `90/122/459` |
| 11 | `case_04` | `amos_0238` | non-contrast | `497.4` | `207.1 + 209.7` | **`1.1936`** | `1.1950` (`0.12%`) | `+15.5% / +15.6%` | `1.072` | `12/9` | `45/29/41` |
| 12 | `case_08` | `amos_0013` | contrast-enhanced | `288.4` | `93.2 + 122.9` | **`1.3346`** | `1.3387` (`0.30%`) | `+11.8% / +12.0%` | `1.260` | `6/5` | `107/178/367` |
| 13 | `case_06` | `amos_0051` | non-contrast | `406.9` | `119.9 + 147.8` | **`1.5200`** | `1.5229` (`0.19%`) | `+13.9% / +13.8%` | `1.467` | `9/7` | `60/41/52` |
| 14 | `case_14` | `amos_0040` | non-contrast | `434.2` | `116.6 + 121.1` | **`1.8268`** | `1.8224` (`0.24%`) | `+20.2% / +19.7%` | `1.654` | `9/6` | `53/36/42` |
| 15 | `case_11` | `amos_0257` | non-contrast | `953.5` | `206.4 + 230.3` | **`2.1836`** | `2.1819` (`0.08%`) | `+19.5% / +19.7%` | `1.475` | `13/9` | `47/30/41` |
| 16 | `case_15` | `amos_0208` | non-contrast | `666.6` | `109.1 + 124.4` | **`2.8547`** | `2.8596` (`0.17%`) | `+30.7% / +31.1%` | `1.534` | `14/8` | `45/34/38` |
