# Clinical Brightfield Microscopy Spermatozoon Motility & Immotile-Burden Inversion

You are given a silent clinical brightfield optical microscopy video sequence acquired with a **Swift M10DB-MP microscope + Fujifilm X-T10 camera** at **200× magnification** (`DFL-KamLab/HSMV_A-Dataset-of-Human-Sperm-Microscopy-Videos`, `sys-opt` modality, *Nature Scientific Data*, 2026), together with a clip manifest in `/workspace/`:

- `/workspace/brightfield_motility.mp4` (`1320 × 1112`, 29.97 fps, 9 clips × 120 frames = 1,080 frames, 36.0 s total, silent H.264 grayscale).
- `/workspace/clip_manifest.csv`: exact frame ranges (`start_frame`, `end_frame`, 0-indexed inclusive), clip roles (`calibration` vs `test`), microscopy field-of-view dimensions (`1320 × 1080`), and reference ground-truth counts and motility percentages for the two calibration clips only.

Every clip consists of **120 uniformly strided frames (`4.0 s` at `29.97 fps`, 2× stride of native `59.94 fps` brightfield capture)** from distinct unwashed clinical donor semen specimens. The bottom `32 px` of each frame (rows `1080..1111`) is a dark status strip displaying only the clip ID, role, calibration summary (for calibration clips), and clip-local frame index; all microscopy pixels lie strictly in rows `0..1079`, columns `0..1319`.

## Clinical & Optical Challenge

The sequence contains **2 labeled calibration clips** (`CAL_01`, `CAL_02`), followed by **7 shuffled unseen test clips** (`TEST_01` .. `TEST_07`) spanning total asthenozoospermia (`0%` motility) through normozoospermic high motility (`>80%`), with strongly decoupled sperm concentrations (`~28` to `~146` spermatozoa per frame) and immotile burdens (`~18` to `~94` immotile spermatozoa per frame).

Unlike negative phase-contrast CASA systems (bright white dots on black background), transmitted brightfield microscopy poses two coupled perception challenges:

1. **Temporal background subtraction erases immotile spermatozoa**: subtracting the temporal median isolates moving sperm heads (`N_motile`) but completely removes stationary immotile spermatozoa (`N_immotile`), which are essential for both the denominator of clinical **Motility %** (`100 × N_motile / (N_motile + N_immotile)`) and **Total Sperm Count** (`N_motile + N_immotile`).
2. **Static brightfield debris vs. immotile spermatozoa**: unwashed brightfield slides contain dozens of static dark dust specks, out-of-focus shadows, round epithelial/leukocyte cells, and mucus clumps with similar gray-level dips to dark sperm heads, alongside moderate condenser-lamp brightness variation across specimens. Accurate estimation requires distinguishing true brightfield sperm-head morphology (relative optical absorbance, head size/gyration radius, elongation, and attached flagellum/tail asymmetry) from static non-sperm debris.

### Ground-Truth Metric Definitions

Within each 120-frame clip (`1320 × 1080` microscopy ROI, `fps = 29.97003`), curated per-frame manual sperm-head bounding-box trajectories `{(t_k, x_k, y_k)}` (strictly excluding non-sperm debris and round cells) are classified over tracks spanning at least **`15` frames (`≥ 0.5 s`)**:

- **Motile spermatozoon track**: curvilinear velocity **`VCL ≥ 25.0 px/s`** AND net start-to-end displacement **`‖p_end − p_start‖₂ ≥ 15.0 px`**.
- **Immotile spermatozoon track**: valid tracked spermatozoon (`≥ 15` frames) not meeting the motile criteria.
- For each frame `t ∈ {0..119}`, let `N_mot(t)` and `N_imm(t)` be the counts of motile and immotile tracked spermatozoa present in frame `t`, and let `N̄_mot`, `N̄_imm` be their 120-frame averages:
  - **`mean_total_sperm_count`**: `N̄_tot = N̄_mot + N̄_imm` (mean valid spermatozoa per frame).
  - **`motility_pct`**: `100.0 × N̄_mot / (N̄_mot + N̄_imm)` (in `[0.0, 100.0]`).

Use `CAL_01` and `CAL_02` (exact `motility_pct`, `mean_total_sperm_count`, `mean_motile_per_frame`, and `mean_immotile_per_frame` in `/workspace/clip_manifest.csv`) to calibrate and verify your brightfield detection, debris rejection, and tracking pipeline before evaluating `TEST_01` .. `TEST_07`.

## Required Output

Write your final answer as valid JSON to `/workspace/answer.json` with the exact schema:

- `motility_ascending_order`: list of all 7 `TEST_01` .. `TEST_07` clip IDs sorted from **lowest to highest** `motility_pct`.
- `highest_immotile_clip`: string naming the single unseen test clip ID (`TEST_01` .. `TEST_07`) with the **highest** mean immotile sperm count per frame (`N̄_imm`).
- `motility_pct`: JSON object mapping each of the 7 unseen test clip IDs (`TEST_01` .. `TEST_07`) to its estimated motility percentage in `[0.0, 100.0]` (finite float).
- `mean_total_sperm_count`: JSON object mapping each of the 7 unseen test clip IDs (`TEST_01` .. `TEST_07`) to its estimated mean total valid spermatozoa per frame (`N̄_mot + N̄_imm`, positive finite float).

### Format Example (synthetic placeholder values only)

```json
{
  "motility_ascending_order": ["TEST_01", "TEST_02", "TEST_03", "TEST_04", "TEST_05", "TEST_06", "TEST_07"],
  "highest_immotile_clip": "TEST_01",
  "motility_pct": {
    "TEST_01": 8.5,
    "TEST_02": 18.5,
    "TEST_03": 29.5,
    "TEST_04": 42.5,
    "TEST_05": 58.5,
    "TEST_06": 72.5,
    "TEST_07": 88.5
  },
  "mean_total_sperm_count": {
    "TEST_01": 35.0,
    "TEST_02": 48.0,
    "TEST_03": 62.0,
    "TEST_04": 77.0,
    "TEST_05": 95.0,
    "TEST_06": 112.0,
    "TEST_07": 135.0
  }
}
```

## Evaluation Criteria

Your submission earns reward `1` if and only if **all** of the following hold simultaneously:

1. `motility_ascending_order` matches the exact ascending `motility_pct` ranking of all 7 unseen test clips.
2. `highest_immotile_clip` exactly identifies the single unseen test clip with the highest mean immotile sperm count per frame.
3. Across all 7 unseen test clips in `motility_pct`, the Mean Absolute Error satisfies `MAE <= 6.5` percentage points **and** every individual clip satisfies `abs_error <= 11.0` percentage points.
4. Across all 7 unseen test clips in `mean_total_sperm_count`, the Mean Relative Error satisfies `MRE <= 24.0%` **and** every individual clip satisfies `relative_error <= 40.0%`.
