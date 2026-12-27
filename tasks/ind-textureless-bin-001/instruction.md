# Dense Textureless Industrial Component Bin Inventory

You are given **16 cluttered industrial inspection bins** (`bin_01` through `bin_16`), each photographed from **3 wide-spaced camera angles** (`v1`, `v2`, `v3`) so that every physical component in the bin is visible from at least one viewpoint. All components are real, textureless matte white/gray industrial electrical parts (ceramic fuses, ceramic lamp sockets, distribution connectors, switches, junction boxes, and plug adapters) piled together in arbitrary 3D orientations with mutual occlusion.

## Workspace Inputs

- `/workspace/catalog.json` — Complete catalog of **30 anonymized industrial part types** (`part_01` through `part_30`), including:
  - `overview_sheets`: two quick-browse 5×3 overview grids (`references/catalog_overview_1.jpg`, `references/catalog_overview_2.jpg`) showing isometric thumbnails of all 30 parts with millimeter dimensions.
  - `parts.<part_id>`: individual 4-view reference sheet (`Top +Z`, `Bottom -Z`, `Side +X`, `Isometric`), `bbox_mm` (`[size_x, size_y, size_z]`), and `diameter_mm`.
- `/workspace/bins.json` — List of the 16 inspection bins (`bin_01`..`bin_16`) and their 3 viewpoint image paths (`bins/bin_XX_v1.jpg`, `v2.jpg`, `v3.jpg`).

Every physical electrical component inside every bin belongs exclusively to the 30-part catalog (`part_01`..`part_30`). Parts may appear in multiple copies within a single bin, may be stacked or partially occluded in any single view, and include near-identical sibling variants differing only by millimeter-scale geometry (flute profile, collar width, stepped neck, recessed bore/pin layout, side knockout ribs, or socket depth). Ignore any background bench, black bin tray, or supporting books beneath the electrical components.

## Task

For each bin (`bin_01` through `bin_16`), determine the **exact integer count** of every catalog part type physically present in that bin (counting each physical component once across the 3 views—do **not** triple-count across `v1`, `v2`, `v3`).

## Required Output Format

Write strict UTF-8 JSON to `/workspace/answer.json` with a single top-level key `"bins"` mapping each bin ID (`"bin_01"`..`"bin_16"`) to a dictionary of **only the non-zero part counts** present in that bin (positive integers `>= 1`; omit parts with count `0`):

```json
{
  "bins": {
    "bin_01": {
      "part_02": 2,
      "part_14": 1,
      "part_27": 3
    },
    "bin_02": {
      "part_05": 1,
      "part_19": 4
    }
  }
}
```

*(The JSON above illustrates schema only and contains placeholder IDs and counts, not ground-truth values.)*

## Grading Rules

Grading is 100% offline, deterministic, and strictly binary (`reward = 1` if and only if **all 16/16 bins match the exact physical part inventory**; otherwise `reward = 0`):

- Exact JSON schema: top-level key `"bins"` only; exact keys `"bin_01"`..`"bin_16"`; no missing/extra keys, no duplicate or whitespace-padded keys.
- Within each bin: keys must be valid catalog IDs (`"part_01"`..`"part_30"`), values must be positive JSON integers (`>= 1`, booleans/floats/strings/zeros rejected), and the multiset `{part_id: count}` must match ground truth identically for all 16/16 bins.
