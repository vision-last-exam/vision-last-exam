# Cross-Modal 3D-to-2D Projective Nuclear Medicine Inversion (`[18F]FDG-PET` MIP ↔ 4-View Torso CT)

## Workspace

In `/workspace/`, you are given paired clinical hybrid nuclear-medicine and anatomical torso scans from **16 distinct adult lung-cancer patients** acquired on the same clinical PET/CT platform (listed in `/workspace/manifest.json`):

- `/workspace/ct/ct_01.png` through `ct_16.png`: **16 shuffled** `504 × 732` 4-panel orthogonal anatomical CT reference sheets (soft-tissue window `WL = 45 HU`, `WW = 420 HU`), each displaying four `240 × 332` fixed-plane `20 mm` slab-averaged orthogonal views of one patient's torso (strictly cropped from below the pulmonary apices through the pelvic urinary bladder, nominal scale `1.75 mm/px` with independent unscored per-sheet framing scale jitter `s_ct` in `[0.92, 1.08]` and vertical framing offset `dz_ct` in `[-20, +20] mm`):
  - **Top-Left — `CORONAL ANT (R ← → L)`:** Anterior coronal slab centered near the anterior cardiac/hepatic plane, displayed in standard radiological coronal orientation (patient's **Right `+X`** on image left, patient's **Left `-X`** on image right).
  - **Top-Right — `CORONAL MID (R ← → L)`:** Mid-coronal slab centered midway between the cardiac and renal coronal planes (`~30–40 mm` posterior to `CORONAL ANT`), capturing the trachea, bilateral pulmonary hila, mid-lung fields, liver dome, and central thoracic masses.
  - **Bottom-Left — `CORONAL POST (R ← → L)`:** Posterior coronal slab centered near the bilateral renal/splenic plane (`~30–40 mm` posterior to `CORONAL MID`), capturing both kidneys, spleen, posterior lung fields, and thoracic/lumbar spine.
  - **Bottom-Right — `MID-SAGITTAL (A ← → P)`:** Midline sagittal slab through the torso center `x0`, displayed in standard radiological sagittal orientation (patient's **Anterior `+Y`** on image left, patient's **Posterior `-Y`** on image right), encoding exact anteroposterior depths of the heart, sternum, anterior/posterior thoracic masses, spine, and urinary bladder.
  - All four panels of a given CT sheet share that sheet's **exact same** vertical craniocaudal (`Z`) alignment and physical pixel scale (`1.75 / s_ct mm/px`).

- `/workspace/pet/pet_01.png` through `pet_16.png`: **16 independently shuffled** `240 × 332` clinical inverse-grayscale `[18F]FDG-PET` Maximum Intensity Projections (**MIPs**), where dark/black intensity denotes high metabolic fluorodeoxyglucose (`[18F]FDG`) uptake and pure white (`255`) denotes suppressed sub-hepatic background (`<= 0.80 ×` liver median SUV, suppressing outer body/skin silhouette) with a smooth fixed-canvas fade along the top and bottom borders.
  - Each `pet_i` is an orthographic 3D Maximum Intensity Projection of **exactly one** patient's co-registered 3D PET torso volume (`ct_01`..`ct_16`, exact 1-to-1 bijection) rendered from an **unknown continuous 3D camera orbit azimuth** `azimuth_deg` in `[0, 360)` degrees and an **unknown unscored 3D camera orbit elevation tilt** `φ` in `[-22°, +22°]` (`|φ| >= 6°`), with independent unscored nuisance isotropic scale jitter (`s` in `[0.85, 1.15]`), horizontal shift (`du` in `[-26, +26] mm`), and vertical shift (`dz` in `[-26, +26] mm`).

### Modality Semantics

- **Anatomical X-Ray CT (`ct_01`..`ct_16`):** Displays tissue radiodensity in Hounsfield Units (`WL = 45, WW = 420`). Air-filled lungs and bowel gas appear pitch black, solid parenchymal organs (heart, liver, spleen, kidneys, urinary bladder) and solid pulmonary/mediastinal tumor masses appear medium gray, and cortical bone (spine, ribs, pelvis) appears bright white.
- **Metabolic `[18F]FDG-PET` MIP (`pet_01`..`pet_16`):** Displays the maximum metabolic glucose-analog avidity along every parallel viewing ray through the 3D torso. Characteristic physiological and pathological landmarks visible in inverse grayscale (darker = higher SUV) include:
  - **Hypermetabolic thoracic/pulmonary tumor masses:** Often intensely dark focal lesions at patient-specific 3D `(X, Y, Z)` positions visible as solid soft-tissue masses inside the dark lung fields on the corresponding coronal/sagittal CT panels.
  - **Myocardium (heart):** Anterior-left superior (`-X, +Y, +Z`), ranging from intense oval/horseshoe/ring uptake to mild physiological uptake depending on patient fasting state.
  - **Liver:** Anterior-right mid-torso (`+X, +Y, mid-Z`), broad homogeneous moderate gray dome.
  - **Left & Right Kidneys / Renal Pelves:** Posterior bilateral (`±X, -Y, mid-inferior Z`), frequently showing intense dark focal collecting-system/calyceal excretion.
  - **Urinary Bladder:** Anterior-inferior midline (`X ≈ 0, +Y, inferior Z`), typically intensely black with patient-specific fill volume and shape.

## 3D Camera Orbit & Azimuth Convention

Let `(X, Y, Z)` denote patient torso coordinates in right-handed **RAS** convention relative to torso center:
- `+X` = Patient **Right**, `-X` = Patient **Left**
- `+Y` = Patient **Anterior**, `-Y` = Patient **Posterior**
- `+Z` = Patient **Superior** (upward in the image), `-Z` = Patient **Inferior** (downward)

Under orthographic projection from 3D camera orbit azimuth `θ = radians(azimuth_deg)` (`azimuth_deg` in `[0, 360)`) and unscored camera elevation tilt `φ` in `[-22°, +22°]` (with unscored scale `s` and translations `du, dz`), a 3D point `(X, Y, Z)` projects onto the PET MIP horizontal coordinate `u_img` (increasing rightward) and vertical coordinate `v_img` (increasing upward) as:
- `u_img = s * (-X * cos(θ) + Y * sin(θ)) + du`
- `v_img = s * (-(X * sin(θ) + Y * cos(θ)) * sin(φ) + Z * cos(φ)) + dz`

Notice that the horizontal coordinate `u_img` depends **only** on `(X, Y)` and azimuth `θ` (completely invariant to elevation `φ`), while the vertical coordinate `v_img` couples 3D axial height `Z` with line-of-sight anteroposterior/mediolateral depth via `φ`.

Canonical cardinal azimuth views implied by this formula:
- **`azimuth_deg = 0°` (Anterior / AP view):** Looking from the patient's front. Patient's **Right (`+X`, Liver)** lies on **image LEFT** (`u < 0`); patient's **Left (`-X`, Heart apex)** lies on **image RIGHT** (`u > 0`).
- **`azimuth_deg = 90°` (Right-Lateral view):** Looking from the patient's right side. Patient's **Posterior (`-Y`, Spine/Kidneys)** lies on **image LEFT** (`u < 0`); patient's **Anterior (`+Y`, Heart/Bladder)** lies on **image RIGHT** (`u > 0`).
- **`azimuth_deg = 180°` (Posterior / PA view):** Looking from the patient's back. Patient's **Left (`-X`, Heart apex)** lies on **image LEFT** (`u < 0`); patient's **Right (`+X`, Liver)** lies on **image RIGHT** (`u > 0`).
- **`azimuth_deg = 270°` (Left-Lateral view):** Looking from the patient's left side. Patient's **Anterior (`+Y`, Heart/Bladder)** lies on **image LEFT** (`u < 0`); patient's **Posterior (`-Y`, Spine/Kidneys)** lies on **image RIGHT** (`u > 0`).

Because the 3D human torso is strictly chiral (Liver right-anterior, Heart left-anterior, Kidneys bilateral-posterior, Bladder anterior-inferior, plus patient-specific 3D lung-mass location), `azimuth_deg` is uniquely defined over the full `[0, 360)` circle with zero `180°` ambiguity, and under unknown `θ`, lateral tumor left-right identity in 2D image space is coupled with the 3D viewing azimuth.

## Task

For every `[18F]FDG-PET` MIP `pet_01` through `pet_16`, determine:
1. `ct_id`: the exact matching 4-view CT reference sheet ID (`"ct_01"` through `"ct_16"`, exact 1-to-1 bijection — each CT ID must appear exactly once), and
2. `azimuth_deg`: the continuous 3D camera orbit azimuth in `[0, 360)` degrees.

## Output Format

Write `/workspace/answer.json` as a regular UTF-8 JSON file of at most 1 MiB. Its sole top-level key `"predictions"` must map exact keys `"pet_01"` through `"pet_16"` to objects with exact keys `"ct_id"` and `"azimuth_deg"`:

```json
{
  "predictions": {
    "pet_01": {"ct_id": "ct_01", "azimuth_deg": 45.0}
  }
}
```

Rules:
- `"ct_id"` must be one of `"ct_01"`..`"ct_16"`, and the 16 assignments must form a valid 1-to-1 bijection (no duplicate or missing CT IDs).
- `"azimuth_deg"` must be a finite JSON number with `0 <= azimuth_deg < 360`.
- Standard JSON only: no booleans as numbers, no `NaN`/`Infinity`, no duplicate or whitespace-colliding keys.

## Scoring

- Binary reward (`1` or `0`).
- Reward is `1` if and only if **all 16** PET MIPs pass simultaneously:
  1. `"ct_id"` matches the ground-truth CT reference sheet (exact 16-of-16 bijection), and
  2. Circular angular difference `min(|azimuth_pred - azimuth_gt| % 360, 360 - (|azimuth_pred - azimuth_gt| % 360)) <= 16.0` degrees (inclusive, exact comparison before rounding).
- Otherwise reward is `0`.
