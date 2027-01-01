# Provenance & Build Specification (`phys-solar-cme-eruption-001`)

## Core Summary Table
| Property | Specification |
|---|---|
| **Task ID / Domain / Capability** | `phys-solar-cme-eruption-001` · `D01 Physical Sciences` · `III. Super-Decoding` |
| **Modality / Media** | `multi_image` · 15 cases × 6 frames = 90 native `512×512` 8-bit grayscale PNGs (`11.64 MiB`) |
| **Input Spacecraft & Instrument** | NASA SDO/AIA `193 Å` EUV (via Helioviewer API `sourceId=11`, `1.2 arcsec/px`) |
| **Ground-Truth Spacecraft & Catalog** | Independent L1 SOHO/LASCO white-light coronagraph (NASA GSFC CDAW CME Catalog `univ_all.txt`) + NASA HEK |
| **License & Privacy** | `Public-Domain-US-Government`, `strict_zero_face`, `audio_removed = true`, 0 PNG metadata chunks |
| **Class Distribution (Non-Uniform)** | `confined=4`, `eruptive_NE=2`, `eruptive_NW=3`, `eruptive_SE=3`, `eruptive_SW=3` (15 distinct NOAA ARs, 2011–2024) |
| **Temporal & Spatial Hygiene** | True AIA `193 Å` lightcurve auto-peak alignment; fixed `3.0 min` cadence (`15.0 min` total, `[-9, -6, -3, 0, +3, +6]` min); `r < 612"` strictly on-disk (all 4 corners on-disk, mean `> 25/255`) |
| **Quadrant Margin & Safety Buffer** | `±10°` buffer around all 4 axes: NE `10°–80°`, SE `100°–170°`, SW `190°–260°`, NW `280°–350°` |

## 15-Case Ground-Truth & Provenance Table
| Case | Label | GOES | NOAA AR | AIA `193 Å` Peak (UTC) | `r_sun` | Independent SOHO/LASCO CDAW Outcome |
|---|---|---|---|---|---:|---|
| `case_01` | `eruptive_NE` | M9.6 | 12993 | `2022-04-21T02:02Z` | 555.9" | PA=49°, width=90°, speed=357 km/s |
| `case_02` | `eruptive_NE` | X1.6 | 12205 | `2014-11-07T17:25Z` | 583.9" | PA=79°, width=87°, speed=469 km/s |
| `case_03` | `eruptive_NW` | M6.5 | 13296 | `2023-05-09T03:54Z` | 513.4" | PA=300°, width=76°, speed=416 km/s |
| `case_04` | `eruptive_SW` | M3.4 | 13636 | `2024-04-21T21:55Z` | 611.4" | PA=207°, width=156°, speed=708 km/s |
| `case_05` | `eruptive_NW` | M2.6 | 12017 | `2014-03-28T23:51Z` | 496.9" | PA=325°, width=138°, speed=514 km/s |
| `case_06` | `confined` | M6.9 | 12241 | `2014-12-18T21:57Z` | 256.0" | ZERO CME (failed eruption dome arrested under strapping loops) |
| `case_07` | `eruptive_SE` | X1.1 | 11890 | `2013-11-08T04:29Z` | 385.0" | PA=141°, width=105°, speed=409 km/s |
| `case_08` | `confined` | M7.2 | 13664 | `2024-05-08T06:53Z` | 434.8" | ZERO CME in hemisphere `[-30m, +180m]` |
| `case_09` | `eruptive_SE` | M2.5 | 13336 | `2023-06-18T14:08Z` | 538.7" | PA=147°, width=84°, speed=832 km/s |
| `case_10` | `eruptive_SW` | M4.0 | 13842 | `2024-10-04T04:49Z` | 461.3" | PA=227°, width=144°, speed=497 km/s |
| `case_11` | `confined` | M8.7 | 12192 | `2014-10-22T02:08Z` | 502.9" | ZERO CME (overlying closed magnetic arcade) |
| `case_12` | `confined` | M5.2 | 11967 | `2014-02-04T04:00Z` | 208.0" | ZERO CME in hemisphere `[-30m, +180m]` |
| `case_13` | `eruptive_SW` | X1.8 | 12242 | `2014-12-20T00:30Z` | 555.9" | PA=216°, width=257°, speed=830 km/s |
| `case_14` | `eruptive_NW` | X1.8 | 11283 | `2011-09-07T22:41Z` | 547.3" | PA=290°, width=167°, speed=792 km/s |
| `case_15` | `eruptive_SE` | M7.2 | 11944 | `2014-01-07T10:19Z` | 238.2" | PA=147°, width=71°, speed=451 km/s |

## Reproducible Audit
Run `python3 authoring/build_and_audit.py` from `tasks/phys-solar-cme-eruption-001/` to re-verify all 90 PNGs (dimensions, zero metadata chunks, zero off-limb dark corner pixels, SHA-256 checksums) and reproduce all 17 classical/directional/ML baselines in `authoring/baselines_report.json`.
