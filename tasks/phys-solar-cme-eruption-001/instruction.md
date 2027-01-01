# Cross-Spacecraft Solar Coronal Eruption State & CME Launch Quadrant Inversion

## Overview
You are given **15 independent solar flare observation sequences** located in `/workspace/cases/case_01/` through `/workspace/cases/case_15/`.

- **Observation format (`multi_image`, `audio_removed = true`)**: Each `case_XX/` directory contains **6 chronological raw grayscale `512 × 512` extreme-ultraviolet (`193 Å`) solar coronal images** (`frame_0.png` through `frame_5.png`, spatial scale `1.2 arcsec/pixel`) centered on a major on-disk active-region solar flare from 15 distinct active regions (`2011–2024`). Every sequence uses a uniform `3.0`-minute cadence spanning `15.0` minutes (`t_EUV_peak - 9 min` through `t_EUV_peak + 6 min`), cropped strictly inside the solar disk with no solar limb visible.
- **Coordinate & Astronomical Orientation Convention**: All frames follow standard Helioprojective Cartesian solar orientation (**Solar North = UP**, **Solar South = DOWN**, **Solar East = LEFT**, **Solar West = RIGHT**):
  - **NE** (`PA 0°–90°`, strictly inside `10°–80°`) = **upper-left** quadrant (`-x, -y`)
  - **NW** (`PA 270°–360°`, strictly inside `280°–350°`) = **upper-right** quadrant (`+x, -y`)
  - **SE** (`PA 90°–180°`, strictly inside `100°–170°`) = **lower-left** quadrant (`-x, +y`)
  - **SW** (`PA 180°–270°`, strictly inside `190°–260°`) = **lower-right** quadrant (`+x, +y`)
- **5-Class Physical Inversion Target**: Each sequence belongs to an **undisclosed, non-uniform distribution** across 5 mutually exclusive outer-corona physical outcomes independently measured later by the `SOHO/LASCO` white-light coronagraph (NASA CDAW CME Catalog):
  1. `"confined"`: The overlying coronal magnetic strapping arcade remains closed and arrests the flare/eruption, producing **zero** CME in `SOHO/LASCO` (including compact confined flares and failed eruptions where rising dark filament/dome material is trapped beneath intact overarching loops).
  2. `"eruptive_NE"`: Confirmed non-Halo CME launching toward **Solar NE (upper-left, `PA 10°–80°`)**.
  3. `"eruptive_NW"`: Confirmed non-Halo CME launching toward **Solar NW (upper-right, `PA 280°–350°`)**.
  4. `"eruptive_SE"`: Confirmed non-Halo CME launching toward **Solar SE (lower-left, `PA 100°–170°`)**.
  5. `"eruptive_SW"`: Confirmed non-Halo CME launching toward **Solar SW (lower-right, `PA 190°–260°`)**.

All 15 sequences depict major on-disk flares; peak intensity, CCD blooming spikes, or simple global dimming totals alone do not reliably separate failed-eruption confined events from true CME eruptions or identify the non-rigid launch direction.

## Available Tools
The container provides Python 3.11 with `numpy`, `scipy`, `opencv-python-headless` (`cv2`), and `pillow` for offline image registration, exposure normalization, base/running differencing, optical flow, and visualization.

## Output Specification
Write your final predictions to `/workspace/answer.json` as a regular UTF-8 JSON file (**no UTF-8 BOM**, **no symlink**) conforming strictly to:

```json
{
  "predictions": {
    "case_01": "<class_label>",
    "case_02": "<class_label>",
    "case_03": "<class_label>",
    "case_04": "<class_label>",
    "case_05": "<class_label>",
    "case_06": "<class_label>",
    "case_07": "<class_label>",
    "case_08": "<class_label>",
    "case_09": "<class_label>",
    "case_10": "<class_label>",
    "case_11": "<class_label>",
    "case_12": "<class_label>",
    "case_13": "<class_label>",
    "case_14": "<class_label>",
    "case_15": "<class_label>"
  }
}
```

*(Replace each `<class_label>` placeholder above with one of the 5 exact allowed class strings.)*

### Strict Grading & JSON Validity Rules
Your `/workspace/answer.json` is graded by an automated binary verifier (`reward = 1` iff all `15/15` cases match the exact 5-class ground-truth outcome; otherwise `reward = 0`). To avoid an automatic `reward = 0`, ensure:
1. `/workspace/answer.json` is a regular file (not a symlink or directory), valid UTF-8 with **no BOM**, and `<= 1 MiB`.
2. Standard strict JSON only: **no `NaN`, `Infinity`, or `-Infinity`**, and **no duplicate keys** (including whitespace-colliding keys such as `"case_01"` and `" case_01 "`) at any object nesting level.
3. The root value is a JSON object containing the exact single key `"predictions"` mapped to a JSON object with **exact keys** `"case_01"` through `"case_15"` (no missing or extra keys).
4. Every value in `"predictions"` is an exact string in `{"confined", "eruptive_NE", "eruptive_NW", "eruptive_SE", "eruptive_SW"}` (exact casing, no leading/trailing whitespace, no nulls/numbers/lists).
