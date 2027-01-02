# Cross-View Automotive FMCW Radar-to-Dashcam 3D Spatial Inversion

## Problem Statement

You are given two independently shuffled collections of real-world urban and suburban driving observations captured from the same roof-mounted autonomous vehicle sensor rig across **12 spatially non-overlapping locations**:

- **12 forward-facing RGB dashcam images:** `/workspace/cam/cam_01.png` through `/workspace/cam/cam_12.png` (`960x696` px, horizontal field of view `80.7°`, optical axis aligned straight forward along the ego vehicle's driving heading, with the lower foreground cropped so only a thin strip of the ego hood remains at the bottom center).
- **12 unoriented 360° Bird's-Eye-View (BEV) millimeter-wave FMCW radar scans:** `/workspace/radar/radar_01.png` through `/workspace/radar/radar_12.png` (`512x512` px grayscale, circularly masked at maximum range `R = 75.0 m`, motion-compensated to the exact camera capture instant).

Each dashcam image was captured simultaneously with **exactly one** of the 12 radar BEV scans (forming a strict 1-to-1 bijection). All 12 capture sites are separated by more than `185 m` (`> 2R`), so no two radar scans share scene geometry.

Before delivery, each radar BEV image was **rigidly rotated** around its center by an independent arbitrary azimuth in `[0°, 360°)` (pure 2D rotation only — **no mirroring/flipping** and **no translation** of the ego vehicle).

Your task is to recover, for every dashcam image `cam_01` through `cam_12`:
1. The exact matched radar scan ID (`radar_01` through `radar_12`, forming a valid 1-to-1 bijection), and
2. The vehicle's forward camera viewing azimuth `heading_deg` inside that matched radar BEV image.

## Sensor Geometry & Coordinate Conventions

- **Radar BEV scale and origin:**
  - The ego vehicle sits at the exact image center `(x, y) = (255.5, 255.5)`.
  - The circular boundary corresponds to radius `R = 75.0 m` (`255.5 px`, i.e., `0.2935 m/px`; `25 m ≈ 85 px`, `50 m ≈ 170 px`).
  - Bright pixels indicate strong 77 GHz millimeter-wave radar backscatter (building walls, vehicles, curbs, guardrails, poles, tree trunks, fences); dark pixels indicate open flat asphalt road surface, lawns, or radar-occluded shadow behind solid structures.
- **Azimuth (`heading_deg`) convention:**
  - `heading_deg` is measured in degrees in `[0.0, 360.0)`, increasing **clockwise from image UP (`-y`)**:
    - `0.0°` = straight UP (`-y`, 12 o'clock)
    - `90.0°` = straight RIGHT (`+x`, 3 o'clock)
    - `180.0°` = straight DOWN (`+y`, 6 o'clock)
    - `270.0°` = straight LEFT (`-x`, 9 o'clock)
  - **Left/right handedness (top-down view, no mirror flip):** Standing at the ego center `(255.5, 255.5)` and looking along `heading_deg`, the dashcam's `80.7°` horizontal field of view spans `[heading_deg - 40.36°, heading_deg + 40.36°]`:
    - Objects on the **right** side of `cam_XX.png` lie **clockwise** from `heading_deg` (`heading_deg + 0°` to `heading_deg + 40.4°`).
    - Objects on the **left** side of `cam_XX.png` lie **counter-clockwise** from `heading_deg` (`heading_deg - 40.4°` to `heading_deg - 0°`).

## Required Output Format

Write your final answer as a single valid UTF-8 JSON file at `/workspace/answer.json` with the exact top-level key `"alignments"` mapping each of the 12 camera IDs (`"cam_01"` through `"cam_12"`) to an object containing `"radar_id"` (string in `"radar_01"`..`"radar_12"`) and `"heading_deg"` (finite number in `[0.0, 360.0)`):

```json
{
  "alignments": {
    "cam_01": { "radar_id": "<radar_id>", "heading_deg": <float> },
    "cam_02": { "radar_id": "<radar_id>", "heading_deg": <float> }
  }
}
```

(Include all 12 keys `"cam_01"` through `"cam_12"` with no missing keys, no extra keys, no duplicate keys, and a strict 1-to-1 assignment of `"radar_01"` through `"radar_12"`.)

## Grading Criterion

Binary all-or-nothing reward (`1` or `0`):
- **Reward = `1`** if and only if `/workspace/answer.json` is valid JSON conforming strictly to the schema above, all 12 dashcam images are matched in a valid 1-to-1 bijection to their exact ground-truth `radar_id`, **and** every predicted `heading_deg` is within `<= 12.0°` circular angular error of the hardware-calibrated ground truth.
- **Reward = `0`** otherwise.
