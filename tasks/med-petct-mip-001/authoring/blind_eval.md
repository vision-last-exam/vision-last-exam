# Blind Evaluation Summary (`med-petct-mip-001`)

All frontier multimodal models were evaluated blind in airgapped Docker containers (`--network=none`, `--max-turns 24`, `--max-wall 1200`) with full read-only access to `/workspace/` (`ct/ct_01.png`..`ct_16.png`, `pet/pet_01.png`..`pet_16.png`, `manifest.json`) and Python (`numpy`, `scipy`, `opencv-python-headless`, `pillow`), with zero access to `tests/`, `solution/`, `authoring/`, or external networks.

## Tri-Flagship Airgapped Docker Results (`0/3 Pass`)

| Model | Reasoning Effort | Protocol | Turns | Wall Time | Valid Submission | Exact ID Match | Azimuth Only (`<= 16.0°`) | Joint Pass (`ID + Az`) | Mean Ang. Err | Binary Reward |
|---|---:|---|---:|---:|:---:|---:|---:|---:|---:|---:|
| `gpt-6.3-astra` | `xhigh` | Airgapped Docker (`--network=none`) | 21 | 542.4s | Yes | 6 / 16 (37.5%) | 10 / 16 (62.5%) | **4 / 16 (25.0%)** | 14.89° | **0** |
| `claude-opus-5-5` | `xhigh` | Airgapped Docker (`--network=none`) | 21 | 383.3s | Yes | 1 / 16 (6.25%) | 5 / 16 (31.25%) | **0 / 16 (0.0%)** | 48.50° | **0** |
| `gemini-4-neon` | `high` | Airgapped Docker (`--network=none`) | 15 (`length`) | 552.0s | No (`answer.json` not written) | 0 / 16 (0.0%) | 0 / 16 (0.0%) | **0 / 16 (0.0%)** | — | **0** |

## Failure Mode Diagnosis

- **`gpt-6.3-astra (xhigh)` (`4/16` joint, `6/16` ID):** Explicitly probed both spatial-frequency (`FFT` / second-derivative slice-spacing) and border-clip heuristics across turns 13–16, confirming zero exploitable spectral or framing side-channels (`PET 4 mm FFT max SNR = 3.34x`, `CT 5 mm FFT max SNR = 2.39x`, fixed-canvas top/bottom fade). Forced back onto pure 3D anatomical reasoning across the coupled `(azimuth, elevation, scale, shift)` ambiguity, it only resolved `6/16` patient IDs and `4/16` joint `(ID + azimuth)` targets (`25.0%` per-item accuracy).
- **`claude-opus-5-5 (xhigh)` (`0/16` joint, `1/16` ID):** Built systematic multi-panel inspection grids and attempted organ-constellation matching, but failed to jointly invert the 3D oblique azimuth/elevation projection and separate left-right chirality under unknown viewing angles (`mean_ang_err = 48.50°`).
- **`gemini-4-neon (high)` (`0/16`, `length` limit at turn 15):** Attempted to extract 3D organ landmarks (liver dome, heart, kidneys, urinary bladder, pulmonary lesions) from the 4-view CT panels for Hungarian matching, but exhausted its reasoning budget trying to disambiguate the 16×16 cross-modal 3D correspondence under per-CT framing variation and 3D PET elevation tilt.

## Classical CV Red-Team Baselines (`authoring/check.py`)

All five automated classical computer-vision baselines fail near chance (`0/16`–`4/16` Hungarian, `0/16`–`2/16` top-1):
- 2D ZNCC (`max |corr|` over all 4 CT panels): `hung = 3/16`, `top1 = 1/16`
- 1D craniocaudal Z-profile (scale + shift sweep): `hung = 0/16`, `top1 = 1/16`
- 2D Sobel gradient `TM_CCOEFF_NORMED`: `hung = 3/16`, `top1 = 2/16`
- SIFT keypoint matching: `hung = 1/16`, `top1 = 2/16`
- Soft-tissue CT template + horizontal mirror matching: `hung = 4/16`, `top1 = 0/16`
