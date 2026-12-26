# Provenance & Solvability Audit: `forensics-enf-splice-001`

## 1. Source & License

- **Dataset**: ENF Moving Video Database
- **DOI**: [`10.5281/zenodo.3549379`](https://doi.org/10.5281/zenodo.3549379) (**CC BY 4.0**)
- **Authors & Companion Paper**: Samuel Fernández-Menduiña and Fernando Pérez-González, *"Temporal Localization of Non-Static Digital Videos Using the Electrical Network Frequency,"* *IEEE Signal Processing Letters*, 2020 (`10.1109/LSP.2020.2988145`).
- **Privacy (`strict_zero_face`)**: All 8 stationary indoor clips (`512×720`, `30.0 fps`, `240` frames = `8.0 s` each, `0` audio streams) are drawn from verified zero-face room/stairwell/ceiling recordings (`MOV1_20190505_100348A`, `MOV1_20190505_110016A`, `MOV2_20190507_233129A`), screened frame-by-frame via YuNet and 1 Hz contact-sheet inspection (`0` human faces).

## 2. Physics & Anti-Shortcut Design (`3m + 1` Frame Excision)

Under ~50 Hz AC mains lighting, lamp intensity oscillates at $2 f_{\text{ENF}} \approx 100\text{ Hz}$, creating a sequential CMOS rolling-shutter vertical band signal that aliases at $f_s = 30\text{ fps}$ to $f_{\text{alias}} = |2 f_{\text{ENF}} - 3 f_s| \approx 10.0\text{ Hz}$ ($+120^\circ$ phase advance per frame).

In the 4 tampered clips (`clip_01`, `clip_03`, `clip_05`, `clip_07`), $3m + 1 \in \{4, 7\}$ contiguous frames were excised from a completely motionless tripod shot. Because an uncut frame transition advances optical phase by $+120^\circ$ while a $(3m+1)$-frame excision shifts optical phase by $-120^\circ$ ($+240^\circ$), real frame-to-frame intensity differences ($|\cos(\theta - 2\pi/3) - \cos\theta|$ vs $|\cos(\theta + 2\pi/3) - \cos\theta|$) have identical expected RMS magnitude:
- **Adversarial shortcut check**: Frame-to-frame pixel MAD and MSE argmax baselines locate **0 / 4** splice frames (`reward = 0`).
- **Unsupervised optical ENF solver (`authoring/reference_solver.py`)**: Single-frame directional rolling-shutter spatial-wave complex demodulation recovers **8 / 8** classifications, **4 / 4** exact splice frames (`0`-frame error, `> 15–50σ` complex phase jump), and **8 / 8** aliased flicker frequencies within `<= 0.002 Hz` (`reward = 1`).
