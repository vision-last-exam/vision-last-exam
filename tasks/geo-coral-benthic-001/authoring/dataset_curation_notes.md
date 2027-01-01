# Dataset Curation Notes (`geo-coral-benthic-001`)

## Source & Processing
- **Source:** NOAA National Coral Reef Monitoring Program (NCRMP), Pacific Islands Fisheries Science Center (Ecosystem Sciences Division), 2025 Guam / Mariana Archipelago survey (`GUA-2814`, `GUA-2816`, `GUA-2953`, archived at NOAA NCEI), accessed via `Emulated-Inc/sci-coral-reef-benthic-cover-new-island`. License: `CC0-1.0` (U.S. public domain).
- **Filtering & scaling:** Every reference probe (`60` across `ref_01..ref_06`) and blind probe (`20` across `Q01..Q14`) uses strictly `annotator == human` NOAA Tier-1 labels (`CCA`, `CORAL`, `MA`, `TURF`; CoralNet `robot` labels excluded). Original `2189x1459` frames are resized to `1600x1066` EXIF-stripped JPEGs (`sx = 1600/2189`, `sy = 1066/1459`, max rounding error `0.633 px`, 0-indexed coordinates). Total asset size: `13.97 MiB` across 20 images (`strict_zero_face` checked).
- **Exact-match design:** Each blind probe was checked at 1:1 crop to lie inside a focused, well-lit substrate interior away from boundaries (`5` per class, shuffled `seed=20261248`, 1–2 probes per quadrat, zero same-class pairs within any quadrat). Grading requires exact `20/20` match (`reward = 1`).
- **Baselines & Daytona runs:** Random pass chance `(1/4)^20 = 9.09e-13`; majority class `5/20`; coordinate-only RF (`n=300`) `4/20`; 63-feature multi-scale patch RF `6/20` (all `reward = 0`). Daytona Harbor (`oracle = 1.0`, `nop = 0.0`): `GPT-6.3 Astra xhigh` scored `0` twice (`10/20`, `macro_f1 = 0.50`, `TURF F1 = 0.20`; note Codex's built-in search ran 4–6 external NOAA queries in both trajectories despite `--ak disable_web_search=true`, yet both runs still failed).

## Blind Evaluation Probes (20 Balanced Probes Across 14 Quadrats)
| Probe ID | Source NOAA Image | Site | Date | Zone / Depth | Orig `(x, y)` | Scaled `(x, y)` | Tier-1 | Tier-2 | SHA-256 (16-hex) |
|---|---|---|---|---|---|---|---|---|---|
| `Q01_p01` | `GUA-2816_2025_A_14.jpg` | `GUA-2816` | 2025-04-24 | Forereef / Shallow | `1579,547` | `1154,400` | `CCA` | `CCAH` | `d7be0c421b9a7a1e` |
| `Q02_p01` | `GUA-2816_2025_A_03.jpg` | `GUA-2816` | 2025-04-24 | Forereef / Shallow | `745,781` | `545,571` | `MA` | `UPMA` | `2f2cb85cca650374` |
| `Q03_p01` | `GUA-2814_2025_A_03.jpg` | `GUA-2814` | 2025-04-23 | Forereef / Shallow | `459,249` | `335,182` | `CORAL` | `NS` | `7e366fb035bd3bc2` |
| `Q04_p01` | `GUA-2953_2025_A_15.jpg` | `GUA-2953` | 2025-06-17 | Forereef / Shallow | `1588,200` | `1161,146` | `CORAL` | `ENC` | `dd0bb7e46eb3b204` |
| `Q04_p02` | `GUA-2953_2025_A_15.jpg` | `GUA-2953` | 2025-06-17 | Forereef / Shallow | `688,412` | `503,301` | `MA` | `UPMA` | `dd0bb7e46eb3b204` |
| `Q05_p01` | `GUA-2953_2025_A_03.jpg` | `GUA-2953` | 2025-06-17 | Forereef / Shallow | `622,202` | `455,148` | `TURF` | `TURFH` | `eb6b93a7410ad6da` |
| `Q06_p01` | `GUA-2953_2025_A_06.jpg` | `GUA-2953` | 2025-06-17 | Forereef / Shallow | `1469,584` | `1074,427` | `MA` | `UPMA` | `291541dcc20f6648` |
| `Q07_p01` | `GUA-2953_2025_A_02.jpg` | `GUA-2953` | 2025-06-17 | Forereef / Shallow | `602,340` | `440,248` | `MA` | `UPMA` | `84782b55fd9ed39c` |
| `Q07_p02` | `GUA-2953_2025_A_02.jpg` | `GUA-2953` | 2025-06-17 | Forereef / Shallow | `1051,1083` | `768,791` | `CCA` | `CCAH` | `84782b55fd9ed39c` |
| `Q08_p01` | `GUA-2816_2025_A_10.jpg` | `GUA-2816` | 2025-04-24 | Forereef / Shallow | `852,516` | `623,377` | `CCA` | `CCAH` | `857f6a36a09da997` |
| `Q08_p02` | `GUA-2816_2025_A_10.jpg` | `GUA-2816` | 2025-04-24 | Forereef / Shallow | `1674,544` | `1224,397` | `MA` | `UPMA` | `857f6a36a09da997` |
| `Q09_p01` | `GUA-2816_2025_A_12.jpg` | `GUA-2816` | 2025-04-24 | Forereef / Shallow | `377,1113` | `276,813` | `CORAL` | `BR` | `389094b5f7885467` |
| `Q10_p01` | `GUA-2814_2025_A_02.jpg` | `GUA-2814` | 2025-04-23 | Forereef / Shallow | `1634,150` | `1194,110` | `TURF` | `TURFH` | `e03e50aa3e5a1b0b` |
| `Q11_p01` | `GUA-2814_2025_A_08.jpg` | `GUA-2814` | 2025-04-23 | Forereef / Shallow | `172,513` | `126,375` | `CORAL` | `ENC` | `8a5df2005a63f9b8` |
| `Q11_p02` | `GUA-2814_2025_A_08.jpg` | `GUA-2814` | 2025-04-23 | Forereef / Shallow | `1734,1029` | `1267,752` | `CCA` | `CCAH` | `8a5df2005a63f9b8` |
| `Q12_p01` | `GUA-2953_2025_A_19.jpg` | `GUA-2953` | 2025-06-17 | Forereef / Shallow | `1153,539` | `843,394` | `CORAL` | `ENC` | `352c0b84f2fd3cfc` |
| `Q12_p02` | `GUA-2953_2025_A_19.jpg` | `GUA-2953` | 2025-06-17 | Forereef / Shallow | `648,1125` | `474,822` | `TURF` | `TURFH` | `352c0b84f2fd3cfc` |
| `Q13_p01` | `GUA-2814_2025_A_17.jpg` | `GUA-2814` | 2025-04-23 | Forereef / Shallow | `1122,243` | `820,178` | `TURF` | `TURFH` | `b09871dc4d12809b` |
| `Q14_p01` | `GUA-2816_2025_A_07.jpg` | `GUA-2816` | 2025-04-24 | Forereef / Shallow | `1583,335` | `1157,245` | `CCA` | `CCAH` | `44993dc096620e46` |
| `Q14_p02` | `GUA-2816_2025_A_07.jpg` | `GUA-2816` | 2025-04-24 | Forereef / Shallow | `1087,1254` | `795,916` | `TURF` | `TURFH` | `44993dc096620e46` |
