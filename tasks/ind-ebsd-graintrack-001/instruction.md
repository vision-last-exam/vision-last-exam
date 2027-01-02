# 3D Serial-Section Correlative SEM-BSE to EBSD Crystallographic Grain Tracking

You are given real 3D serial-sectioning correlative microscopy data from an additively manufactured (laser powder bed fusion) **Inconel 625 (IN625)** nickel-based superalloy bar from the **NIST AM Bench 2022** benchmark (`doi:10.18434/mds2-2765`). During serial sectioning, calibrated mechanical polishing removes `1.80 um` of alloy per section step along the vertical build axis (`Z`), with both **Electron Backscatter Diffraction (EBSD)** and **Scanning Electron Microscope Backscattered Electron (SEM-BSE)** imaging recorded on registered physical sections.

## Workspace Assets

- `/workspace/manifest.json` — lists all 16 reference EBSD crystallographic maps, their paired labeled overlays (`G01`..`G24`), and all 16 anonymous SEM-BSE micrographs with image dimensions.
- `/workspace/ebsd_ipfz/ebsd_01.png` through `/workspace/ebsd_ipfz/ebsd_16.png` — **16 independently shuffled** `512 x 512` RGB **EBSD Inverse Pole Figure Z (`IPF-Z`)** crystallographic orientation maps (`360 x 360 um` physical field of view, `0.703 um/px`) extracted from 16 completely disjoint 3D subvolumes in the equiaxed IN625 bar (`4` widely spaced build heights separated by `52 um` along `Z` x `4` non-overlapping `XY` quadrants). Each color encodes the cubic crystal lattice direction aligned with the build axis (`Z`): `[001]` = red, `[101]` = green, `[111]` = blue, with straight annealing twin lamellae and high-angle grain boundaries delineating individual 3D crystal grains.
- `/workspace/ebsd_labeled/ebsd_01.png` through `/workspace/ebsd_labeled/ebsd_16.png` — exact pixel-aligned overlays of `ebsd_01`..`ebsd_16` showing crisp dark outlines and high-contrast ID badges **`G01` through `G24`** for **24 strictly interior candidate crystal grains** on each EBSD map. Candidate IDs `G01`..`G24` are randomly assigned per map with no ordering by grain area, orientation, or spatial coordinate.
- `/workspace/bse/bse_01.png` through `/workspace/bse/bse_16.png` — **16 independently shuffled** `224 x 224` circular high-resolution **SEM-BSE** electron-channeling contrast micrographs (crystal disc diameter `200 px`, nominal `140 um` physical diameter, `~0.70 um/px` nominal spacing matching the EBSD maps). Four non-occluding white rim ticks at the 12, 3, 6, and 9 o'clock outer border point directly to the exact center pixel `(112, 112)` of each micrograph.

### Physical Relationship Across Modalities and Polishing Depth (`Delta z = 9.0 um`)

In industrial failure analysis and 3D materials characterization, a specimen is frequently re-polished after EBSD mapping before high-resolution SEM inspection, requiring re-linking of each SEM-BSE crystal grain back to its archived EBSD orientation map:

1. **Non-invertible cross-modal contrast**: In `SEM-BSE`, grayscale intensity arises from electron channeling contrast (plus subtle topography and subgrain variation), NOT a monotonic function of IPF-Z RGB color. Two adjacent crystal grains with completely different EBSD IPF-Z colors can exhibit nearly identical gray levels in SEM-BSE, while a bright-red grain in EBSD may appear dark gray, mid-gray, or near-white in SEM-BSE depending on full 3D lattice orientation relative to the electron beam.
2. **Real 3D serial-section polishing offset (`Delta z = 9.0 um`)**: Every `bse_i` micrograph was acquired **`5` physical polishing slices (`9.0 um`) deeper along `Z`** than its matching reference `ebsd_k` map. Because 3D crystal grain boundaries and `{111}` annealing twin planes are inclined at oblique angles to the polishing plane, every boundary migrates laterally by several micrometers in its own 3D plane-normal direction between the EBSD plane and the SEM-BSE plane. Small grains can shrink or vanish while new neighboring grains emerge, breaking rigid 2D pixel/edge coincidence while preserving the recognizable 3D multi-grain neighborhood constellation and twin-band topology.
3. **Unknown 5-DoF specimen remounting transform**: Each `bse_i` micrograph differs from its matching `ebsd_k` reference plane by an unknown **chirality flip** (unflipped or horizontally mirrored), an unknown **continuous in-plane rotation** in `[0, 360)` degrees, an unknown **independent `+/- 10%` magnification jitter**, and an unknown **2D location** inside the `360 x 360 um` EBSD field of view.

## Task

Each SEM-BSE micrograph (`bse_01`..`bse_16`) corresponds to **exactly one** EBSD reference map (`ebsd_01`..`ebsd_16`), forming a strict **1-to-1 bijection** across all 16 pairs. Moreover, the exact center pixel `(112, 112)` of each `bse_i` micrograph (indicated by the four white rim ticks) lies strictly inside the 3D continuation of **exactly one** labeled candidate crystal grain (`G01`..`G24`) on its matching EBSD map (verified in 3D via raw EBSD Bunge Euler angles across both serial sections with `< 3.5 deg` cubic crystal disorientation and generous boundary clearance on both planes).

For each `"bse_01"` through `"bse_16"`, determine:
1. `"ebsd_id"`: the exact matching reference EBSD map (`"ebsd_01"`..`"ebsd_16"`), and
2. `"grain_id"`: the exact labeled 3D crystal grain (`"G01"`..`"G24"`) on that EBSD map whose 3D crystal volume contains the center `(112, 112)` of `bse_i`.

## Required Output

Write a regular UTF-8 JSON file (`<= 1 MiB`, standard JSON only — no duplicate or whitespace-colliding keys, no `NaN`/`Infinity`, no unpaired surrogates) to `/workspace/answer.json` with sole top-level key `"grains"`.

`"grains"` must map exact keys `"bse_01"` through `"bse_16"` to JSON objects with exact keys `"ebsd_id"` and `"grain_id"`:

```json
{
  "grains": {
    "bse_01": {
      "ebsd_id": "<ebsd_01..ebsd_16>",
      "grain_id": "<G01..G24>"
    }
  }
}
```

Validation rules:
- `"grains"` must contain all 16 exact keys `"bse_01"`..`"bse_16"` and no extra keys.
- Each entry must contain exact keys `"ebsd_id"` and `"grain_id"`.
- `"ebsd_id"` must be a string in `"ebsd_01"`..`"ebsd_16"`, forming a strict **1-to-1 bijection** (every EBSD map appears exactly once across `"bse_01"`..`"bse_16"`).
- `"grain_id"` must be an exact uppercase grain label string in `"G01"`..`"G24"`.

## Scoring

- Binary reward (`1` or `0`).
- Reward is **`1`** if and only if `/workspace/answer.json` passes all structural and bijection rules AND **all 16** SEM-BSE micrographs (`bse_01`..`bse_16`) match BOTH their exact ground-truth `"ebsd_id"` AND their exact ground-truth 3D crystal `"grain_id"`; otherwise **`0`**.
