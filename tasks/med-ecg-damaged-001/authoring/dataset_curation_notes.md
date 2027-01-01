# Dataset Curation Notes (`med-ecg-damaged-001`)

## Source & Processing
- **Source:** [Emulated-Inc/ecgdig](https://huggingface.co/datasets/Emulated-Inc/ecgdig), derived from the [PhysioNet Digitization of ECG Images Kaggle competition](https://www.kaggle.com/competitions/physionet-ecg-image-digitization). License: `CC-BY-4.0`.
- **Images:** 12 uncropped 12-lead ECG pages resized to 1600 px on the longest edge (`7.333 MiB` total, EXIF stripped, `strict_zero_face` checked). Top-margin record IDs, demographic headers, and QR codes are masked above the millimeter grid.
- **Ground truth:** Paired digital waveforms sampled at exact `50 Hz` (`20 ms` intervals, `t_k = k * 0.02 s`): stride-10 decimation on the 11 `500 Hz` records and linear interpolation on record `1002` (`ecg_04`, native `256 Hz`) (`I/V1/V5`: 125 samples; `II`: 500 samples).
- **Error budget:** Pooled GT RMS spans `0.1042–0.3055 mV` (smallest lead `ecg_02.I = 0.0589 mV`). At `0.02–0.025 mV` RMS error (`~1.0–1.25 px`), zero-lag SNR is `16.90–18.84 dB` mean, `12.40–14.34 dB` min record, and `7.45–9.39 dB` min lead. A `0.5`-sample sinc-shifted GT with `0`, `+1.0`, or `-2.5 mV` DC offset scores `31.960 dB` mean, `27.454 dB` min record, and `22.681 dB` min lead (`12/12`, `reward = 1`).
- **Evaluation runs:** Baselines fail (`reward = 0`): all-zero `0.000 dB`, Gaussian (`0.15 mV`) `-2.161 dB`, naive red-channel `< -10 dB`. Daytona Harbor (`oracle = 1.0`, `nop = 0.0`): both saved `GPT-6.3 Astra xhigh` runs (zero external calls) still passed `11/12` after rescoring with mean-centering (`reward = 0`). Both met the mean threshold but failed only `ecg_12` on pooled SNR and lead I. All SNRs below are in dB.

| Run | Mean | Min record (`ecg_12`) | Min lead | `ecg_12` I | II | V1 | V5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 16.633 | 10.001 | 6.346 | 6.35 | 9.85 | 14.45 | 10.38 |
| 2 | 17.363 | 11.357 | 5.456 | 5.46 | 11.24 | 15.56 | 12.18 |

## Per-Record Provenance & Signal RMS
| Task ID | `ecgdig` ID | Condition | Resolution | Bytes | Pooled RMS (mV) | Min Lead RMS (mV) | SHA-256 (16-hex) |
|---|---|---|---|---:|---:|---:|---|
| `ecg_01.jpg` | `1075` | `v5` (color photo / monitor moire) | `1600x1200` | 537019 | 0.3027 | 0.1996 | `907508288a7f8ebf` |
| `ecg_02.jpg` | `1009` | `v6` (soaked / wrinkled scan) | `1600x1200` | 534633 | 0.1042 | 0.0589 | `5e80afd233790a31` |
| `ecg_03.jpg` | `1003` | `v7` (mold / creased scan) | `1600x1200` | 607289 | 0.1147 | 0.1042 | `661b44c667a1fbab` |
| `ecg_04.jpg` | `1002` | `v9` (monochrome black-on-black scan) | `1600x1240` | 1073846 | 0.1954 | 0.1667 | `e9c0c2a89f115042` |
| `ecg_05.jpg` | `1049` | `v9` (monochrome black-on-black scan) | `1600x1235` | 1033511 | 0.2272 | 0.1053 | `d32d842ee4827636` |
| `ecg_06.jpg` | `1036` | `v7` (mold / creased scan) | `1600x1200` | 628487 | 0.3055 | 0.1323 | `5bbcd57377a7cc7e` |
| `ecg_07.jpg` | `1040` | `v8` (liquid-stained scan) | `1600x1236` | 596908 | 0.1256 | 0.0664 | `ae36dc4eb304ce26` |
| `ecg_08.jpg` | `1057` | `v7` (mold / creased scan) | `1600x1200` | 482600 | 0.1715 | 0.1066 | `b1a109e33d637f75` |
| `ecg_09.jpg` | `1005` | `v5` (color photo / monitor moire) | `1200x1600` | 474584 | 0.1940 | 0.1265 | `4ef491d95a33566a` |
| `ecg_10.jpg` | `1063` | `v8` (liquid-stained scan) | `1600x1232` | 631030 | 0.1579 | 0.1390 | `1ff4d2a9022f5602` |
| `ecg_11.jpg` | `1080` | `v6` (soaked / wrinkled scan) | `1600x1200` | 523677 | 0.1532 | 0.1267 | `e3d26d8debfc7a08` |
| `ecg_12.jpg` | `1054` | `v6` (soaked / wrinkled scan) | `1600x1200` | 565350 | 0.1674 | 0.0676 | `f4c5ebfd055f175e` |
