# Multi-Projection Coronary Artery SYNTAX Tree Attribution in Cine Angiography

## Overview

`/workspace/` contains ten silent multi-center X-ray cine coronary angiography recordings and a query specification:

- `/workspace/clips/clip_01.mp4` through `/workspace/clips/clip_10.mp4`
- `/workspace/queries.json`

Each video is a real clinical coronary cine fluoroscopy acquisition at `512x512` pixels and `15 fps` (36–58 frames per clip, grayscale, no audio) capturing dynamic iodine contrast bolus wash-in from the diagnostic catheter ostium through the beating epicardial coronary arterial tree and subsequent wash-out. Each clip depicts either a **left coronary artery (LCA)** or **right coronary artery (RCA)** injection acquired from a distinct clinical C-arm angulation.

For each clip, `/workspace/queries.json` provides:
- `query_frame`: 0-indexed peak-opacification frame on which the five arterial probe coordinates are defined.
- `c_arm`: calibrated DICOM acquisition geometry (`primary_angle_deg`: `+` = LAO, `-` = RAO; `secondary_angle_deg`: `+` = Cranial, `-` = Caudal; `imager_pixel_spacing_mm`; `sid_mm`; `sod_mm`).
- `probes`: five interior arterial landmarks (`P01` through `P05`), each specified by pixel coordinates `(x, y)` on `query_frame` (`x` = column `0..511` left-to-right, `y` = row `0..511` top-to-bottom).

## Task

For every clip (`clip_01` through `clip_10`) and every probe (`P01` through `P05`), trace the beating arterial tree across the cine run using the C-arm projection geometry, contrast wash-in dynamics, and bifurcation hierarchy to classify each queried lumen into one of the **seven** exact bifurcation-delimited AHA/SYNTAX coronary branch classes:

- `"LAD"` — Left Anterior Descending main epicardial trunk (SYNTAX segments `6`, `7`, `8`: proximal, mid, and apical LAD coursing along the anterior interventricular groove toward the cardiac apex).
- `"DIAG"` — Diagonal branches arising anterolaterally off the LAD (SYNTAX segments `9`, `9a`, `10`, `10a`).
- `"LCX"` — Left Circumflex main epicardial trunk (SYNTAX segments `11`, `13`: proximal and distal circumflex coursing along the left atrioventricular groove).
- `"OM"` — Obtuse Marginal branches arising off the LCx over the lateral left ventricular free wall (SYNTAX segments `12a`, `12b`, `14`, `14a`, `14b`).
- `"RCA_main"` — Right Coronary Artery main epicardial trunk proximal to the crux (SYNTAX segments `1`, `2`, `3`: proximal, mid, and distal RCA).
- `"PDA"` — Posterior Descending Artery coursing along the posterior interventricular groove toward the apex (SYNTAX segment `4` from the RCA or segment `15` in left-dominant circulation).
- `"PLB"` — Posterolateral Ventricular Branches arising distal to the RCA crux (SYNTAX segments `16`, `16a`, `16b`, `16c`).

Class multiplicities vary across clips (a clip may contain zero, one, or multiple probes from a given branch class).

## Output Format

Write your predictions as valid UTF-8 JSON to `/workspace/answer.json` with the exact schema below:

```json
{
  "clips": {
    "clip_01": {
      "P01": "<LAD|DIAG|LCX|OM|RCA_main|PDA|PLB>",
      "P02": "<LAD|DIAG|LCX|OM|RCA_main|PDA|PLB>",
      "P03": "<LAD|DIAG|LCX|OM|RCA_main|PDA|PLB>",
      "P04": "<LAD|DIAG|LCX|OM|RCA_main|PDA|PLB>",
      "P05": "<LAD|DIAG|LCX|OM|RCA_main|PDA|PLB>"
    },
    "clip_02": {
      "P01": "<LAD|DIAG|LCX|OM|RCA_main|PDA|PLB>"
    }
  }
}
```

## Schema & Evaluation Rules

- Top-level JSON must be an object containing **only** the key `"clips"`.
- `"clips"` must contain **exactly** the ten clip keys `"clip_01"` through `"clip_10"` (no missing or extra keys).
- Each clip object must contain **exactly** the five probe keys `"P01"` through `"P05"` (no missing or extra keys).
- Duplicate JSON keys, whitespace-padded or colliding keys, and non-standard JSON tokens (`NaN`, `Infinity`, `-Infinity`) are rejected.
- Every probe value must be a JSON string equal to one of `"LAD"`, `"DIAG"`, `"LCX"`, `"OM"`, `"RCA_main"`, `"PDA"`, `"PLB"` (exact case, no surrounding whitespace).
- Grading is strict binary `{0, 1}`: `reward = 1` if and only if all `50 / 50` probes across all ten clips match ground truth exactly; any wrong label, missing/extra key, or malformed JSON receives `reward = 0`.
