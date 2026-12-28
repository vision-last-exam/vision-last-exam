# Provenance, Solvability Reason, Selection Audit & Anti-Shortcut Evidence (`med-gastric-pocus-001`)

## 1. Solvability Reason (`TASK_DESIGN.md §3.2`)

1. **Information source:** Every case pairs two synchronized 5.0-second (`60`-frame, `12.0 fps`) curvilinear abdominal B-mode cine loops (`896x368`, `166 mm` imaging depth, `448x368` Left = Supine, `448x368` Right = Right Lateral Decubitus) targeting the epigastric sagittal **gastric antrum** immediately inferior to the left hepatic lobe and anterior to the pancreas and abdominal aorta.
2. **Extraction & derivation:** Applying standard clinical Perlas perioperative gastric POCUS criteria, an ideal observer first localizes the gastric antrum relative to the left hepatic lobe and retroperitoneal vascular landmarks (excluding mimics such as the gallbladder, aorta, IVC, and adjacent bowel gas), then decodes intraluminal wave-propagation physics across both scanning positions: `fasted` presents a collapsed flat or small bull's-eye antrum with an unobstructed longitudinal aorta in both views; `clear_fluid` presents a gravitationally distended anechoic fluid lumen in RLD with swirling microbubbles ("starry-night" peristalsis), an intact posterior wall, and frequent posterior acoustic enhancement; `solid_meal` presents a distended convex anterior frosted-glass air-food arc with broad posterior acoustic shadowing obliterating the posterior wall and retroperitoneum.
3. **Uniqueness & objectivity:** Each physiological state is mutually exclusive under the investigator-controlled clinical protocol (`>= 8 h` fast vs. `250 mL` water at `10–17 min` vs. standardized solid meal at `8–20 min`), yielding a unique deterministic discrete label (`fasted`, `clear_fluid`, or `solid_meal`) with zero subjective threshold ambiguity across all 15 independent volunteers.

## 2. Source Dataset & License Verification

- **Title:** Point-of-Care Gastric Ultrasound in Healthy Volunteers: Cine Loops and Still Images Across Four Controlled Gastric Content States (v1.0.0)
- **Authors & Year:** Barry Singleton and Tom Wall (2026) — released in 2026 (zero pretraining contamination risk)
- **Host & Persistent Identifier:** PhysioNet (`RRID:SCR_007345`), DOI `10.13026/xpj0-mv11`, URL `https://physionet.org/content/gastric-ultrasound/1.0.0/`
- **License:** **Creative Commons Attribution 4.0 International (`CC-BY-4.0`)**, verified directly from `LICENSE.txt` on PhysioNet
- **Objective Physical Ground Truth:** Investigator-controlled physiological protocol (`S1` fasted `>= 8 h`, `S2` `250 mL` clear water at `10–17 min`, `S3` standardized solid meal at `8–20 min`). `S4` (late solid meal at `60–120 min`) was excluded *a priori* because the PhysioNet README explicitly notes variable physiological emptying by 70–90 minutes in healthy young adults.

## 3. Model-Blind Selection Protocol (`authoring/selection_manifest.json`)

Selection was strictly model-blind (completed prior to any frontier model run) and logged across all 30 volunteers in `authoring/selection_manifest.json`:

1. **Stage 1 — Volunteer-Level Diagnostic Acoustic-Window Audit (All 30 Volunteers):** Every volunteer was visually audited across all three canonical ASA/Perlas states (`S1`, `S2`, `S3`, acquisition `I2`, both Supine and Right Lateral Decubitus) **before** assigning any single case state, guaranteeing zero volunteer-to-class selection confounder (`gain_mode chi2 p = 0.1743`, `Supine MI KW p = 0.9104`, `RLD MI KW p = 0.9286`). Fifteen volunteers passed strict standalone 3-state Perlas diagnostic criteria; 15 were excluded for pervasive fasting anterior gas shadowing, high-BMI deep attenuation, adjacent gallbladder confounding, or physiologically emptied clear fluid.
2. **Stage 2 — Deterministic Seeded 1-Exam-Per-Volunteer Assignment (`seed = 20260501`):** Exactly **1 exam per distinct volunteer** (`0` repeated volunteers across all 15 cases -> zero repeated-subject leakage and mathematically impossible to perform within-subject z-normalization, patient Re-ID clustering, or 1-to-1 permutation matching) was drawn from a **non-uniform class pool** (`5 fasted`, `6 clear_fluid`, `4 solid_meal`; random-guess probability `(1/3)^15 = 6.97e-8`, exact-count permutation probability `1.59e-6`) and independently shuffled into `case_01 .. case_15`.

## 4. Media Sanitization & Zero-Leakage Bitstream Encoding

- Original PhysioNet videos are sector-cropped to remove all vendor logos, timestamps, depth text, and operator state annotations (`strict_zero_face`).
- Every case pairs the volunteer's **Supine** (`P1_I2`, left `448x368`) and **Right Lateral Decubitus** (`P2_I2`, right `448x368`) acquisitions into a synchronized `896x368` exact grayscale (`max_rgb_diff = 0`, `SAR = 1:1`) H.264 MP4 (`12.0 fps`, `60` frames, `5.00 s`).
- All 15 MP4s are encoded with **all-intra 1-frame-VBV strict constant bitrate** (`-g 1 -keyint_min 1 -bf 0 -b:v 2200k -minrate 2200k -maxrate 2200k -bufsize 184k -x264-params "nal-hrd=cbr:force-cfr=1:vbv-maxrate=2200:vbv-bufsize=184:scenecut=0"`), `-an`, and `-map_metadata -1`, producing **15 byte-identical files (`1,376,856` bytes each; `19.70 MiB` total `<= 30 MiB` budget) with identical per-frame packet-size distributions (`f0 = 23,532`, `min = 22,919`, `max = 23,532`, `std = 78.39`)**, guaranteeing `0.000` bits of file-size, bitrate, or H.264 packet-size bitstream leakage.

## 5. Classical CV, Bitstream Forensics & LOO ML Audit (`authoring/classical_baselines.json`)

Thirty-two adversarial baselines spanning blind priors, file-size and `ffprobe` packet-size bitstream forensics, polar-coordinate curvilinear acoustic-shadow + posterior-acoustic-enhancement physics heuristics, unsupervised clustering (even with an oracle `3!` permutation upper bound), two-stage bitstream/pixel + RLD anterior temporal-std pipelines, and supervised leave-one-out ML across polar physics, GLCM/LBP/FFT speckle texture, Farneback optical flow, and HOG features were evaluated directly on the shipped MP4s via `authoring/run_classical_baselines.py`. All 32 baselines score `reward = 0`.

## 6. Human-Eye Calibration Note

All 15 shipped MP4s were visually inspected across multiple timestamps. For maintainer visual spot-checking, `case_01` (`fasted`, lowest-SNR fasted window with `MI = 0.9` and deep right-lower RLD attenuation without a convex solid dome), `case_02` (`fasted`, tiny focal caudal air speck in RLD over an unobstructed Supine aorta), `case_04` (`fasted`, classic Supine bull's-eye antrum over intact aorta with caudal RLD bowel gas haze), and `case_10` (`clear_fluid`, closed dark fluid lumen with dramatic bright vertical posterior acoustic enhancement) represent the four primary frontier-model failure cases and are highlighted for human-eye sign-off.
