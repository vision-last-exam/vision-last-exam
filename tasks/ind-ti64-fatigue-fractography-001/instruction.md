# LPBF Ti-6Al-4V Rotating-Bending Fatigue SEM Fractography Classification

## Task Overview
You are given secondary-electron scanning electron microscopy (SEM-SE, 30 kV) fracture surface images from **20 physically distinct** cylindrical test bars (6.35 mm gauge diameter) of laser powder bed fused (PBF-L) **Ti-6Al-4V** titanium alloy tested to failure under fully reversed rotating bending fatigue ($R = -1$, 6000 RPM).

Every specimen is provided as **two native lossless `1024 × 880` 8-bit grayscale PNG views** of its fracture surface (with only the bottom instrument data bar removed):
- `*_overview.png`: Full-bar low-magnification cross-section (~5.5–7.1 mm horizontal field width), showing the overall crack initiation site(s), Stage-II fatigue propagation zone, and final fast-fracture overload region.
- `*_zoom.png`: Higher-magnification view (~1.9–3.2 mm horizontal field width) focused on the crack initiation rim and Stage-II fatigue propagation facet morphology.

## Workspace Files
- `/workspace/references/`: **6 labeled reference specimens** (1 per class), each with `<class>_overview.png` and `<class>_zoom.png` (12 PNG files total):
  - `HT4_LCF_overview.png`, `HT4_LCF_zoom.png`
  - `HT4_HCF_overview.png`, `HT4_HCF_zoom.png`
  - `HT10_LCF_overview.png`, `HT10_LCF_zoom.png`
  - `HT10_HCF_overview.png`, `HT10_HCF_zoom.png`
  - `HT14_LCF_overview.png`, `HT14_LCF_zoom.png`
  - `HT14_HCF_overview.png`, `HT14_HCF_zoom.png`
- `/workspace/queries/`: **14 unlabeled blind test specimens** (`specimen_01` through `specimen_14`), each with `specimen_XX_overview.png` and `specimen_XX_zoom.png` (28 PNG files total).

All 20 bars are physically distinct specimens (zero specimen overlap between `/workspace/references/` and `/workspace/queries/`). **Class counts in `/workspace/queries/` are not constrained to be equal**; classify each blind specimen independently based on its visual fracture-surface morphology.

## Target Classes (6 Mutually Exclusive Physical Regimes)
Each class combines two independently measured physical factors:
1. **Post-Build Hot Isostatic Pressing (HIP) Thermal Regime** (measured by furnace thermocouples; controls underlying $\alpha+\beta$ microstructure and Stage-II fracture facet roughness):
   - `HT4`: Non-standard subtransus HIP at **800 °C** (200 MPa, 2 h, fast cool 100 °C/min) — retains fine basketweave $\alpha+\beta$ microstructure.
   - `HT10`: Conventional subtransus HIP at **920 °C** (100 MPa, 2 h, fast cool 100 °C/min) — coarsened basketweave $\alpha+\beta$ microstructure.
   - `HT14`: Supertransus HIP at **1050 °C** (100 MPa, 2 h, rapid quench 2000 °C/min) + secondary **920 °C** temper (2 h, fast cool 100 °C/min) — large equiaxed prior-$\beta$ grains and coarse lamellar $\alpha$ colony morphology.
2. **Mechanical Fatigue-Life Regime** (measured independently by the rotating-bending fatigue machine):
   - `LCF`: **Low-Cycle / High-Stress Fatigue** ($N_f < 4.5 \times 10^4$ cycles to failure).
   - `HCF`: **High-Cycle / Low-Stress Fatigue** ($N_f > 1.0 \times 10^5$ cycles to failure, up to $8.5 \times 10^6$ cycles).

The 6 exact allowed class strings are:
`HT4_LCF`, `HT4_HCF`, `HT10_LCF`, `HT10_HCF`, `HT14_LCF`, `HT14_HCF`.

## Output Requirements
Write a single standard UTF-8 JSON file (without BOM, regular file, $\le 65{,}536$ bytes, no duplicate or whitespace-colliding keys, no `NaN`/`Infinity` constants) to `/workspace/answer.json` containing **exactly one top-level key `"predictions"`**, whose value is a JSON object mapping every exact key `"specimen_01"` through `"specimen_14"` (all 14 keys required, no extra or missing keys) to one of the 6 exact class strings above:

```json
{
  "predictions": {
    "specimen_01": "<class_label>",
    "specimen_02": "<class_label>",
    "specimen_03": "<class_label>",
    "specimen_04": "<class_label>",
    "specimen_05": "<class_label>",
    "specimen_06": "<class_label>",
    "specimen_07": "<class_label>",
    "specimen_08": "<class_label>",
    "specimen_09": "<class_label>",
    "specimen_10": "<class_label>",
    "specimen_11": "<class_label>",
    "specimen_12": "<class_label>",
    "specimen_13": "<class_label>",
    "specimen_14": "<class_label>"
  }
}
```

## Evaluation
Scoring is deterministic binary pass/fail (`{0, 1}`): `reward = 1` if and only if `/workspace/answer.json` conforms strictly to the schema above and all **14 / 14** blind specimens match their exact ground-truth joint class label; otherwise `reward = 0`.
