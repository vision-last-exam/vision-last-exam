## Task

Jointly analyze both the visual dynamics in the engine bay and the synchronized `48 kHz` native mechanical audio to classify each clip into one of **8 teardown-verified mechanical states**:

- `"normal"`: Healthy running / clean startup (no abnormal mechanical fault)
- `"rod_knock"`: Bottom-end connecting-rod bearing knock
- `"valvetrain_rocker_lifter"`: Top-end valvetrain rocker-arm / lifter / cam-lobe tick
- `"belt_tensioner"`: Failing serpentine belt tensioner oscillation / slap
- `"timing_vtc_rattle"`: Cold-start variable valve timing (VTC) actuator / timing chain rattle
- `"idler_pulley_bearing"`: Failed accessory idler pulley bearing grind / whine
- `"ac_compressor_clutch"`: Slipping / chattering A/C compressor electromagnetic clutch
- `"ignition_misfire"`: Cylinder ignition misfire / combustion stumble

## Inputs

The audio-visual video `/workspace/input.mp4` (`1280x720`, `30 fps`, `48 kHz` native stereo audio, no background music or narration) shows **10 consecutive open-engine-bay diagnostic clips** (`Clip 1` through `Clip 10`), each preceded by a `0.5 s` silent title slate.

- Input video: `/workspace/input.mp4`

## Requirements

Note: Individual states (including `"normal"`) may appear zero, one, or multiple times across the 10 clips.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "diagnoses": {
    "1": "<state>",
    "2": "<state>",
    "3": "<state>",
    "4": "<state>",
    "5": "<state>",
    "6": "<state>",
    "7": "<state>",
    "8": "<state>",
    "9": "<state>",
    "10": "<state>"
  }
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
