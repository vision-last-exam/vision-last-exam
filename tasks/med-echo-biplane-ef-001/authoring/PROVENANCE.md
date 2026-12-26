# Provenance & Anti-Shortcut Audit — `med-echo-biplane-ef-001`

## 1. Matrix Coverage
- **Domain:** `D02 Clinical Medicine`
- **Capability:** `III. Super-Decoding` (`0` tasks in `D02 × III. Super-Decoding` in `v0.1`)
- **Modality:** `silent_video` (`12` silent B-mode echocardiography cine loops across `6` cases, `0` audio streams, `strict_zero_face`)

## 2. Upstream Dataset & License
- **Source:** CAMUS (*Cardiac Acquisitions for Multi-structure Ultrasound Segmentation*, Leclerc et al., *IEEE Trans. Med. Imaging*, 2019, DOI: `10.1109/TMI.2019.2900516`), retrieved from `huggingface.co/datasets/miyuki17/CAMUS_public`.
- **License:** `CC-BY-NC-SA-4.0` (attributed in `NOTICE`).
- **Selection Criteria:** Six `ImageQuality: Good` clinical examinations spanning severe HFrEF (`27.94%`), moderate HFrEF (`36.88%`), HFmrEF (`49.26%`), and normal-to-hyperdynamic HFpEF (`56.70%`, `67.79%`, `74.02%`) with `>= 6.2` percentage-point minimum separation between every adjacent pair in the ascending LVEF ranking.

## 3. Anti-Leakage & Anti-Shortcut Design
- **Case IDs randomized:** `case_01`..`case_06` are assigned in non-monotonic LVEF order (`['case_05', 'case_03', 'case_06', 'case_01', 'case_04', 'case_02']`).
- **Independent mixed sweep directions (`7` diastolic, `5` systolic across the `12` clips):** Frame `0` (`frame0_landmarks.json`) represents End-Diastole in some views and End-Systole in others. A frame-0-only heuristic cannot determine whether the cavity expands or contracts (`2^12 = 4096` phase states) nor estimate the opposite cardiac endpoint volume (`reward = 0`, verified in `ablation_baselines.py`).
- **Metadata stripped:** All 12 MP4 clips are encoded with `-an -map_metadata -1 -fflags +bitexact` and verified via `scripts/validate_tasks.py`.
