# Provenance & Solvability Audit: `ind-modal-vibrometry-001`

## 1. Source & License

- **Dataset**: CAMELOT Benchmark for Structural Health Monitoring
- **DOI**: [`10.5281/zenodo.10412857`](https://doi.org/10.5281/zenodo.10412857) (**CC BY 4.0**)
- **Authors & Companion Paper**: Gaetano Miraglia, Marco Civera, Pierpaolo Dragonetti, Rosario Ceravolo, *"A Benchmark Dataset for the Validation of Phase-Based Motion Magnification-Based Experimental Modal Analysis,"* *Data* 10(4), 45 (2025), [`10.3390/data10040045`](https://doi.org/10.3390/data10040045) (**CC BY 4.0**).
- **Privacy (`strict_zero_face`)**: Every clip is cropped strictly to the `384×600` `[x=416, y=100, w=384, h=600]` aluminum apparatus ROI and trimmed to `20.0 s` (`500` frames at `25.0 fps`), excluding experimenters and end slates. All frames were screened with OpenCV YuNet face detection and 1 Hz contact-sheet visual inspection (`0` faces).

## 2. Physical Sensor Ground Truth & Unsupervised Visual Verification

Each video clip corresponds 1-to-1 with a same-trial **200 Hz physical piezoelectric accelerometer** recording (`Impulsive_Y_2022_01_19.xlsx`, `Roving_hammer_B10B11_Y_2022_01_19.xlsx`, `Roving_hammer_WO_Y_2022_01_19.xlsx`). Sub-pixel RMS displacement of the uprights is `< 0.01 px` (completely invisible to human inspection).

`authoring/reference_solver.py` extracts sub-pixel horizontal local Fourier phase across the left and right aluminum uprights blindly from `/workspace/clips/` alone, recovering all 5 fundamental lateral natural frequencies within `<= 0.03 Hz` of the 200 Hz accelerometer ground truth (over 3× inside the `±0.10 Hz` pass threshold) and recovering all 3 stiffness tiers identically.
