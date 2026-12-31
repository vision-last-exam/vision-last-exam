# Edo Kiriezu to Modern Street-Network Bijective Alignment

In `/workspace/`, you are given **20 grayscale 512x512 PNG maps** representing **10 distinct, non-overlapping neighborhoods** of Tokyo:

- **10 historical 1850s woodblock street maps (Edo Kiriezu):** `/workspace/kiriezu_01.png` through `/workspace/kiriezu_10.png`
  - Original hand-carved woodblock orientation is preserved (not north-up).
  - Non-metric scale distortion, aspect anisotropy, and local warping are present.
  - All kanji place names, house labels, and family crests have been removed.
  - Pale smooth ribbons indicate streets; dark shaded ribbons/regions indicate canals, moats, rivers, or ponds; medium-light polygonal regions indicate estates and city blocks.
- **10 modern label-free street-and-waterway network maps:** `/workspace/modern_A.png` through `/workspace/modern_J.png`
  - Derived from modern vector road and waterway geometry (no labels, icons, or compass rose).
  - Independently shuffled and rotated to arbitrary continuous azimuth angles (`0`–`360` degrees).
  - Some historical canals were later filled into streets and some modern avenues were widened or cut through old blocks, while major canal bends, moat corners, river curves, large estate compounds, and arterial street topologies remain preserved.

## Objective

Determine the exact **1-to-1 bijection** matching each historical map (`kiriezu_01` .. `kiriezu_10`) to its corresponding modern map (`modern_A` .. `modern_J`).

Notice that individual pairs may be challenging in isolation due to 1850s artistic scale distortion, filled canals, and arbitrary rotations. Solving all 10 simultaneously requires globally consistent topological matching across canal/moat bends, river curves, large compound footprints, T-junctions, and arterial block grids.

## Output Format

Write a single JSON object to `/workspace/answer.json` containing exactly the 10 keys `"kiriezu_01"` through `"kiriezu_10"`, where each value is a unique string from `"modern_A"` through `"modern_J"` (no duplicates, no extra keys, no duplicate JSON keys, no `null`, `NaN`, or `Infinity`).

Example format (synthetic placeholders only):

```json
{
  "kiriezu_01": "<modern_id>",
  "kiriezu_02": "<modern_id>",
  "kiriezu_03": "<modern_id>",
  "kiriezu_04": "<modern_id>",
  "kiriezu_05": "<modern_id>",
  "kiriezu_06": "<modern_id>",
  "kiriezu_07": "<modern_id>",
  "kiriezu_08": "<modern_id>",
  "kiriezu_09": "<modern_id>",
  "kiriezu_10": "<modern_id>"
}
```

## Scoring

Binary pass/fail (`0` or `1`):

- **`1`** if and only if `/workspace/answer.json` is valid strict JSON encoding an exact 1-to-1 bijection matching all **10/10** historical-to-modern neighborhood pairs.
- **`0`** otherwise.
