# Planar Cycloid Gear-Linkage Kinematic Synthesis

## Task Overview

In `/workspace`, you are given:

1. **Ten silent overhead tabletop videos** (`clip_01.mp4` through `clip_10.mp4`, each `640×360`, `8.0 fps`, `72` frames, `9.00 s`) showing real planar mechanical cycloid drawing machines being configured and engaged on a circular rotating paper turntable.
   - Each machine couples a circular paper-holding turntable gear through one or more idler/drive gears to an eccentric crank pin, a fixed or gear-driven moving fulcrum (including orbiting center-gear and dual-rod fulcrum variants), a slotted primary connecting rod, and an orthogonal pen-holding T-arm.
   - Every clip reveals the complete active gear train, crank pin radius, fulcrum placement or drive gear, rod leverage ratio, and pen offset strictly on **blank white paper** — stopping before any geometric ink pattern is traced on the turntable.
2. **Eighteen standardized monochrome candidate curves** (`curve_A.png` through `curve_R.png`, each `512×512` 8-bit grayscale).
   - Each candidate image shows the finished planar trajectory produced by turning the hand crank through a complete closed cycle (or full dense envelope) on a full-size 8-inch turntable, extracted strictly inside the circular paper area at **true 1:1 physical turntable scale** and color-normalized to neutral dark ink on a uniform matte-white background (`246`).
   - Rotational orientation on the circular turntable is arbitrary; color cues, paper borders, wood frames, and text overlays have been completely removed.
   - Exactly **10** of the 18 candidate curves are the true unedited final patterns drawn by the setups in `clip_01.mp4` through `clip_10.mp4`.
   - The remaining **8** candidate curves are **hard decoys** drawn on the same family of full-size drawing machines under different gear ratios, fulcrum trajectories, or T-arm offsets — including close siblings sharing the exact same rotational symmetry order `k`.

## Objective

Through planar mechanical kinematic synthesis and geometric trajectory inversion — integrating gear tooth ratios and meshing directions, turntable-to-crank frequency ratio and nodal precession, fixed vs. orbiting fulcrum kinematics, primary rod leverage ratio, and orthogonal T-arm pen offset — injectively match each of the 10 query clips (`clip_01` through `clip_10`) to its exact resulting candidate curve from the 18-curve pool (`curve_A` through `curve_R`).

## Output Format

Write your final prediction to `/workspace/answer.json` as strict UTF-8 JSON containing **only** the top-level key `"matches"`, mapping each clip ID (`clip_01`..`clip_10`) to a **distinct** curve ID (`curve_A`..`curve_R`):

```json
{
  "matches": {
    "clip_01": "<curve_A..curve_R>",
    "clip_02": "<curve_A..curve_R>",
    "clip_03": "<curve_A..curve_R>",
    "clip_04": "<curve_A..curve_R>",
    "clip_05": "<curve_A..curve_R>",
    "clip_06": "<curve_A..curve_R>",
    "clip_07": "<curve_A..curve_R>",
    "clip_08": "<curve_A..curve_R>",
    "clip_09": "<curve_A..curve_R>",
    "clip_10": "<curve_A..curve_R>"
  }
}
```

## Evaluation Rules

- **Strict schema**: `/workspace/answer.json` must be valid UTF-8 JSON with no duplicate keys, no leading/trailing whitespace in keys or values, no `NaN`/`Infinity`, and no extra top-level or clip keys.
- **Strict injectivity**: All 10 assigned curve IDs must be drawn from `curve_A`..`curve_R` and must be pairwise distinct (each candidate curve may be used at most once).
- **Binary all-or-nothing scoring**: `reward = 1` if and only if all 10 clips match their exact ground-truth curves (`10/10`); otherwise `reward = 0`.
