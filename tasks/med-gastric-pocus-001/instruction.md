# Perioperative Gastric Point-of-Care Ultrasound Content-State Decoding

## Clinical Background & Objective

You are provided with fifteen silent dynamic abdominal point-of-care ultrasound (POCUS) cine loops (`/workspace/cases/case_01.mp4` through `/workspace/cases/case_15.mp4`) and their manifest (`/workspace/cases.json`). Each case comes from a **distinct healthy adult volunteer** imaged with a curvilinear abdominal transducer (166 mm imaging depth, epigastric sagittal plane targeting the **gastric antrum** adjacent to the left lobe of the liver, anterior to the pancreas and abdominal aorta) under one of three investigator-controlled physiological gastric content states used in perioperative pulmonary aspiration-risk assessment:

- **`fasted`**: Volunteer fasted from solids and fluids for at least 8 hours. The gastric antrum appears empty and collapsed (flat or small round "bull's-eye" / "target" configuration with thick hypoechoic muscularis propria walls and minimal or absent intraluminal fluid) in both supine and right lateral decubitus (RLD) views.
- **`clear_fluid`**: Volunteer imaged shortly after ingesting 250 mL of clear water (standardized volume across participants). The gastric antrum becomes distended with an **anechoic (black)** or hypoechoic fluid lumen—often showing gravitational pooling from supine into the RLD view, dynamic swirling hyperechoic microbubbles ("starry-night" appearance) during peristalsis, an intact visible posterior antral wall, and frequently **posterior acoustic enhancement** deep to the fluid-filled lumen.
- **`solid_meal`**: Volunteer imaged shortly after ingesting a participant-chosen solid meal (requiring mastication so air is swallowed with the meal; neither meal composition nor volume was prescribed or recorded). The gastric antrum is distended with echogenic solid contents and intraluminal air producing a bright curved anterior **"frosted-glass"** interface accompanied by broad, dense **posterior acoustic shadowing** that obscures the posterior antral wall and deeper retroperitoneal structures (pancreas and abdominal aorta).

## Dual-View Video Layout

Every video in `/workspace/cases/` is a synchronized 5.0-second silent grayscale cine loop (`896x368`, `12.0 fps`, `60` frames) combining the two standard bedside scanning positions side by side:

- **Left panel (`x = 0..447`, `448x368`)**: **Supine** epigastric sagittal view of the gastric antrum.
- **Right panel (`x = 448..895`, `448x368`)**: **Right Lateral Decubitus (RLD)** epigastric sagittal view of the gastric antrum.

Note that nearby abdominal structures—such as the abdominal aorta, inferior vena cava, portal vein, gallbladder, and adjacent bowel loops—may appear as anechoic or echogenic mimics; diagnosis requires localizing the gastric antrum relative to the left hepatic lobe and retroperitoneal vascular landmarks and integrating dynamic appearance across both supine and RLD cine loops. Class counts across the fifteen cases are not required to be equal.

## Task & Output Format

Inspect all fifteen dual-view cine loops (`/workspace/cases/case_01.mp4` through `/workspace/cases/case_15.mp4`) and write your final predictions to `/workspace/answer.json`.

The JSON file must be a single JSON object containing a top-level `"cases"` object mapping every exact case ID (`"case_01"` through `"case_15"`) to one of the three exact lowercase strings: `"fasted"`, `"clear_fluid"`, or `"solid_meal"`.

```json
{
  "cases": {
    "case_01": "<fasted|clear_fluid|solid_meal>",
    "case_02": "<fasted|clear_fluid|solid_meal>",
    "case_03": "<fasted|clear_fluid|solid_meal>",
    "case_04": "<fasted|clear_fluid|solid_meal>",
    "case_05": "<fasted|clear_fluid|solid_meal>",
    "case_06": "<fasted|clear_fluid|solid_meal>",
    "case_07": "<fasted|clear_fluid|solid_meal>",
    "case_08": "<fasted|clear_fluid|solid_meal>",
    "case_09": "<fasted|clear_fluid|solid_meal>",
    "case_10": "<fasted|clear_fluid|solid_meal>",
    "case_11": "<fasted|clear_fluid|solid_meal>",
    "case_12": "<fasted|clear_fluid|solid_meal>",
    "case_13": "<fasted|clear_fluid|solid_meal>",
    "case_14": "<fasted|clear_fluid|solid_meal>",
    "case_15": "<fasted|clear_fluid|solid_meal>"
  }
}
```

## Grading Rules

- **Strict binary reward (`0` or `1`)**: You receive `1` if and only if `/workspace/answer.json` is valid strict JSON matching the exact schema above and **all 15 cases** match the investigator-controlled ground-truth gastric content state exactly (`15 / 15`). Any single misclassification yields `0`.
- **Strict JSON validation**:
  - Top-level must be a JSON object with exact key set `{"cases"}` (no missing or extra keys).
  - `"cases"` must be a JSON object with exact key set `{"case_01", ..., "case_15"}` (no missing, extra, duplicate, or whitespace-colliding keys).
  - Every value must be an exact lowercase string in `{"fasted", "clear_fluid", "solid_meal"}` (no extra whitespace, no case variation, no non-string types).
  - Non-standard JSON constants (`NaN`, `Infinity`, `-Infinity`) and duplicate keys are rejected (`reward = 0`).
