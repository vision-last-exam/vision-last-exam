# Lung Adenocarcinoma Mitotic Subphase & Hard-Mimic Cytomorphology

You are given **7 lossless 40x H&E-stained human lung adenocarcinoma histopathology plates** (`1024 x 1024` RGB PNG, `0.24 um/pixel`) and **16 queried nuclear coordinates** listed in `/workspace/queries.json`.

## Workspace Inputs

- `/workspace/plates/plate_01.png` through `/workspace/plates/plate_07.png`: 7 native-resolution `1024 x 1024` 40x H&E histopathology tiles.
- `/workspace/queries.json`: JSON file listing the 16 queried targets (`cell_01` through `cell_16`). Each entry contains:
  - `query_id`: unique identifier (`"cell_01"` .. `"cell_16"`)
  - `plate`: relative path under `/workspace/` (e.g., `"plates/plate_01.png"`)
  - `x`, `y`: integer pixel center coordinates (`0`-indexed `x` = column, `y` = row, origin `(0, 0)` at top-left) centered directly on the target cell or chromatin figure.

Every queried cell lies cleanly inside its plate (`>= 53 px` from all image edges on `0..1023`, and `>= 167 px` from every other queried target on the same plate). A centered `96 x 96` pixel native-resolution crop centered at `(x, y)` fits unclipped for every target and captures the full chromatin figure and surrounding cytoplasm (clamp or pad at image boundaries if inspecting wider context).

## Task

For each of the 16 queried coordinates in `/workspace/queries.json`, classify the centered nuclear figure into **exactly one** of four mutually exclusive cytomorphological classes:

1. **`non_mitotic`**: A non-dividing dark-chromatin mitotic mimic — such as a pyknotic or apoptotic hyperchromatic body (including one inside a bright cytoplasmic retraction halo or vacuole), a condensed dark spindle/fibroblast nucleus, an intact hyperchromatic lymphocyte, or a segmented/multilobed neutrophil. These structures display smooth, rounded, or lobulated nuclear contours without true mitotic chromosome spikes/arms, an aligned equatorial metaphase plate, or segregating daughter chromatid plates.
2. **`metaphase`**: A single condensed linear or gently curved equatorial chromosome plate aligned along one central axis, exhibiting characteristic dark feathery/spiculated chromatin margins and absence of an intact nuclear membrane, with no separation into distinct opposing poles and no multipolar radiating arms or detached lagging fragments.
3. **`anaphase_telophase`**: A symmetric **bipolar two-pole** mitotic division — either two parallel separating daughter chromatid plates moving apart along a single spindle axis (anaphase) or two opposing condensed daughter chromatin poles separated by a clear interzonal gap (telophase), with balanced two-pole symmetry and no third pole, chromatin bridge, or detached lagging chromatin clumps.
4. **`atypical`**: An abnormal mitotic division exhibiting disorganized or non-bipolar chromatin geometry, including any of:
   - **multipolar** division (`>= 3` radiating chromatin arms or poles, e.g., Y-shaped tripolar, star, or quadripolar figures),
   - **ring / hollow** circular chromatin arrangement,
   - **dispersed / exploded** scattered chromosome fragments within an enlarged mitotic clearing, or
   - **asymmetric / bridged / lagging** division with unequal poles, persistent chromatin bridges, or detached lagging chromosome fragments between or outside separating poles.

## Output Specification

Write a single JSON object to **`/workspace/answer.json`** mapping every `query_id` (`"cell_01"` through `"cell_16"`) to its exact lowercase class string (`"non_mitotic"`, `"metaphase"`, `"anaphase_telophase"`, or `"atypical"`).

Illustrative format (synthetic placeholder keys and values):

```json
{
  "example_cell_a": "metaphase",
  "example_cell_b": "non_mitotic",
  "example_cell_c": "anaphase_telophase",
  "example_cell_d": "atypical"
}
```

### Formatting Rules

- Top-level JSON must be a flat object (`{...}`) containing **exact** keys `"cell_01"` through `"cell_16"` (no missing keys, no extra keys, no duplicate keys).
- Every value must be an exact lowercase string from `{"non_mitotic", "metaphase", "anaphase_telophase", "atypical"}` (no leading/trailing whitespace, no uppercase variants, no nulls or arrays).
- Write valid UTF-8 JSON to `/workspace/answer.json`.

## Grading

Grading is **strict binary pass/fail (`{0, 1}`)**:

- **`reward = 1`** if and only if `/workspace/answer.json` is valid, passes all schema checks, and **all 16 of 16** queried nuclear targets match their ground-truth cytomorphological class exactly.
- **`reward = 0`** otherwise (any schema violation or even 1 misclassified cell).
