# 4D Dynamic Contrast-Enhanced Liver CT: Hemodynamic Chronology & Anatomical Lobe Inversion

## Overview

In `/workspace/cases/`, you are given four real clinical 4-phase dynamic contrast-enhanced (DCE) abdominal CT studies:

- `/workspace/cases/case_01/` through `/workspace/cases/case_04/`

Each case directory contains four shuffled lossless grayscale PNGs (`view_A.png`, `view_B.png`, `view_C.png`, `view_D.png`; `16` images total) corresponding to the four consecutive intravenous contrast phases of a single patient with a **solitary LI-RADS 5 hepatocellular carcinoma (HCC)**:

1. `non_contrast` (pre-contrast baseline)
2. `arterial` (late arterial phase)
3. `portal_venous` (portal venous phase)
4. `delayed` (equilibrium / excretory delayed phase)

## Image & 3D Geometry Specification

- Each PNG (`768 x 384`, grayscale) is a **bi-level 3D axial strip** concatenating two `384 x 384` axial CT slabs (`5.0 mm` slab thickness) ordered left-to-right from **cranial (superior) to caudal (inferior)** at `24.0 mm` spacing:
  - **Left slab (`x in [0, 383]`, superior level):** cuts directly through the solitary LI-RADS 5 HCC.
  - **Right slab (`x in [384, 767]`, `24.0 mm` inferior level):** provides deeper 3D abdominal anatomical and vascular context (portal bifurcation, splenic parenchyma, hepatic veins, and/or renal cortex and collecting system) to resolve 4D contrast kinetics and anatomical landmarks.
- **Standard Radiological Orientation + Independent Random SO(2) Rotation & Display Randomization:**
  - Before rotation, every axial CT slab is rendered in standard **unflipped radiological axial orientation** (viewed from inferior to superior: anterior up, spine posterior/down, patient's anatomical Right on image-left, patient's anatomical Left on image-right). No mirror flip is ever applied.
  - For each case, the four contrast phases are **randomly permuted** across `{"A", "B", "C", "D"}`. Each phase strip then undergoes an independent random pure in-plane rotation (`0` to `360` degrees, shared across both axial levels), small independent scale/translation jitter, an independent cranial-caudal Z-offset (on top of natural respiratory breath-hold motion between phases), and independent wide soft-tissue-anchored contrast window/level/gamma adjustment.
  - Global brightness histograms, intensity entropy, and raw image orientation therefore do not identify the phases or anatomical laterality; you must jointly decode 4D contrast pharmacokinetics across cardiovascular, hepatic, portal, splenic, renal, and lesion dynamics while registering across independent rotations to localize the solitary HCC and invert the rotation to establish true patient anatomical Left vs. Right.

## Task Requirements

For every case `case_01` through `case_04`, recover both coupled clinical targets:

1. **`phase_order`:** The exact one-to-one mapping from the four chronological phases (`"non_contrast"`, `"arterial"`, `"portal_venous"`, `"delayed"`) to the four view identifiers (`"A"`, `"B"`, `"C"`, `"D"`).
2. **`lesion_lobe`:** The clinical anatomical hepatic lobe (`"left"` or `"right"`) containing the solitary HCC, defined relative to Cantlie's line (the plane from the IVC / middle hepatic vein toward the gallbladder fossa separating Couinaud segments II–IV [`"left"`] from segments V–VIII [`"right"`]) in **true patient anatomical coordinates** after inverting the view's in-plane rotation.

## Output Format

Write your final prediction to `/workspace/answer.json` using this exact JSON structure (no missing keys, no extra keys, no duplicate or whitespace-colliding keys, and no `NaN`/`Infinity` values):

```json
{
  "cases": {
    "case_01": {
      "phase_order": {
        "non_contrast": "<A|B|C|D>",
        "arterial": "<A|B|C|D>",
        "portal_venous": "<A|B|C|D>",
        "delayed": "<A|B|C|D>"
      },
      "lesion_lobe": "<left|right>"
    }
  }
}
```

Include all four keys `"case_01"` through `"case_04"` inside `"cases"`.

## Grading & Pass Rule

- Evaluation is strictly offline and binary (`reward` in `{0, 1}`).
- For a case to pass, **both** conditions must hold simultaneously:
  1. `phase_order` is an exact bijection matching the ground-truth chronological assignment of all four phases (`non_contrast`, `arterial`, `portal_venous`, `delayed`) to `{"A", "B", "C", "D"}`; **and**
  2. `lesion_lobe` exactly matches the ground-truth clinical anatomical hepatic lobe (`"left"` or `"right"`).
- Final reward is **`1`** if and only if **all 4 of 4 cases** pass both conditions; otherwise **`0`**.
