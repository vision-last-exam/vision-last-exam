# Oblique Aerial-to-Topographic Contour Inversion of Volcanic Landforms

## Task Overview

In `/workspace`, you are given:

1. **Ten silent oblique aerial drone videos** (`clip_01.mp4` through `clip_10.mp4`, each `640×360`, `8.0 fps`, `72` frames, `9.00 s`) capturing unbroken real-world oblique aerial flyovers and orbits of ten distinct volcanic landforms across the Western United States (cinder cones, palagonite tuff cones, breached horseshoe cones/tuff rings, explosion maars, and nested shield-crater complexes).
   - Every clip presents continuous oblique multi-angle camera motion (no nadir orthophotos, no subtitles, no text overlays, no audio) revealing the three-dimensional rim elevation profile, crater depth and floor geometry, rim breaches or saddles, nested inner vents or satellite pits, radial erosion gullies, and surrounding flank ridges.
2. **Eighteen standardized monochrome topographic contour disks** (`contour_A.png` through `contour_R.png`, each `512×512` 8-bit grayscale).
   - Each image is derived from official USGS 3DEP LiDAR digital elevation data centered on a real Western US volcanic landform and cropped cleanly to a circular aperture on a matte-white background (`246`), with all text labels, coordinates, north arrows, roads, and color cues removed.
   - **Random proper 2D rotation**: Each circular contour disk has been independently rotated by an arbitrary angle in the horizontal plane (`0°–360°`, **proper rotation only** — true top-down left/right chirality is strictly preserved; no mirror flips).
   - **Normalized relative contour levels**: Every disk renders exactly **16 equally spaced elevation isolines** spanning its local circular relief range (so absolute mountain height or contour-line count cannot serve as a shortcut). Every 4th contour is drawn slightly heavier as a standard index contour.
   - **Standard USGS depression hachures**: Closed topographic depressions (crater interiors, collapse pits, annular moats) carry short perpendicular **inward hachure ticks pointing strictly downhill** toward lower elevation, unambiguously distinguishing recessed craters from elevated peaks or inner domes.
   - Exactly **10** of the 18 contour disks correspond to the real landforms filmed in `clip_01.mp4` through `clip_10.mp4`.
   - The remaining **8** contour disks are **hard decoys** from other real Western US volcanic landforms in the same volcanic fields and geomorphological families — including close geological twins sharing the same crater morphology (intact cones, breached horseshoe cones/rings, and deep maars/nested-dome rings).

## Objective

Through three-dimensional perspective-to-orthographic topographic synthesis and rotation-invariant contour inversion — jointly reconciling rim elevation asymmetry and saddle azimuths, breach width and orientation, relative slope gradients, inner-vent/satellite-pit offsets, flank drainage ridges, and top-down chirality — injectively match each of the 10 aerial clips (`clip_01` through `clip_10`) to its exact topographic contour disk from the 18-disk pool (`contour_A` through `contour_R`).

## Output Format

Write your final prediction to `/workspace/answer.json` as strict UTF-8 JSON containing **only** the top-level key `"matches"`, mapping each clip ID (`clip_01`..`clip_10`) to a **distinct** contour disk ID (`contour_A`..`contour_R`):

```json
{
  "matches": {
    "clip_01": "<contour_A..contour_R>",
    "clip_02": "<contour_A..contour_R>",
    "clip_03": "<contour_A..contour_R>",
    "clip_04": "<contour_A..contour_R>",
    "clip_05": "<contour_A..contour_R>",
    "clip_06": "<contour_A..contour_R>",
    "clip_07": "<contour_A..contour_R>",
    "clip_08": "<contour_A..contour_R>",
    "clip_09": "<contour_A..contour_R>",
    "clip_10": "<contour_A..contour_R>"
  }
}
```

## Evaluation Rules

- **Strict schema**: `/workspace/answer.json` must be valid UTF-8 JSON with no duplicate keys, no leading/trailing whitespace in keys or values, no `NaN`/`Infinity`, and no extra top-level or clip keys.
- **Strict injectivity**: All 10 assigned contour IDs must belong to `contour_A`..`contour_R` and must be pairwise distinct (each candidate disk may be used at most once).
- **Binary all-or-nothing scoring**: `reward = 1` if and only if all 10 clips match their exact ground-truth contour disks (`10/10`); otherwise `reward = 0`.
