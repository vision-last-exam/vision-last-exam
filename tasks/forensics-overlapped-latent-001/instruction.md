## Task

**Overlapped Latent Fingerprint Separation and Attribution**

## Inputs

You are given **12 reference plain fingerprints** and **10 blind crime-scene overlapped latent fingerprint lifts** in `/workspace/assets/`:

- **Reference Gallery (12 fingers):** `/workspace/assets/ref_01.png` through `/workspace/assets/ref_12.png`
- **Blind Overlapped Latent Evidence (10 cases):** `/workspace/assets/case_01.png` through `/workspace/assets/case_10.png`

### Forensic Acquisition & Standardization

- **Reference impressions (`ref_01.png` .. `ref_12.png`):** `512 x 640` 8-bit grayscale optical live-scan plain impressions captured at `500 ppi`, centered upright on a uniform white canvas and contrast-standardized across all 12 gallery fingers.
- **Overlapped latent lifts (`case_01.png` .. `case_10.png`):** `680 x 596` 8-bit grayscale scans captured at the exact same native `500 ppi` physical scale (no rescaling between references and latents). Each image is a real physical double impression created by pressing two fingers over the same area on white paper, developing the superposed friction ridges with black forensic powder and brush, and scanning flat. Dynamic range is standardized across all 10 cases.

## Requirements

Each blind overlapped latent image (`case_01` through `case_10`) contains **exactly two physically overlapping finger impressions** from the 12-finger reference gallery (`ref_01` .. `ref_12`), deposited at independent arbitrary positions and in-plane rotations (`0`-`360` deg) with genuine cross-sensor skin elasticity and dense overlapping friction-ridge interference.

For every case (`case_01` .. `case_10`), separate the two superposed ridge fields and identify the **exact unordered pair of contributing reference finger IDs** by examining Level-1 ridge flow (whorl/loop core geometry, delta placement, ridge curvature), Level-2 minutiae constellations (ridge bifurcations, ridge endings, enclosures, inter-minutiae ridge counts), and persistent epidermal creases.

### Attribution Rules

1. **Same-finger double impressions allowed:** The two overlapping impressions in a case may come from **two distinct fingers** OR from the **exact same finger pressed twice** at shifted positions/angles. When the same finger appears twice in one case, list its reference ID twice (e.g., `["<ref_a>", "<ref_a>"]`).
2. **Non-bijective gallery usage:** This is **not** a 1-to-1 matching problem. A reference finger from `ref_01` .. `ref_12` may appear zero, one, or multiple times across the 10 cases.
3. **Unordered 2-element pair per case:** Element order within each 2-element list does not affect grading (ascending lexicographical order is recommended).

## Output Format

Write `/workspace/answer.json` as strict UTF-8 JSON with a single top-level key `"matches"` mapping every case (`case_01` .. `case_10`) to a 2-element list of reference IDs from `ref_01` .. `ref_12` (replace placeholders with actual reference IDs):

```json
{
  "matches": {
    "case_01": ["<ref_a>", "<ref_b>"],
    "case_02": ["<ref_a>", "<ref_b>"],
    "case_03": ["<ref_a>", "<ref_b>"],
    "case_04": ["<ref_a>", "<ref_b>"],
    "case_05": ["<ref_a>", "<ref_b>"],
    "case_06": ["<ref_a>", "<ref_b>"],
    "case_07": ["<ref_a>", "<ref_b>"],
    "case_08": ["<ref_a>", "<ref_b>"],
    "case_09": ["<ref_a>", "<ref_b>"],
    "case_10": ["<ref_a>", "<ref_b>"]
  }
}
```

## Scoring

- The JSON object must contain only the top-level key `"matches"`, with exact case keys `case_01` through `case_10` (no missing, extra, duplicate, or whitespace-padded keys).
- Every case value must be a JSON array of **exact length 2**, containing lowercase strings strictly from `ref_01` through `ref_12` (no whitespace padding).
- **Strict binary `{0, 1}` grading:** `reward = 1` if and only if all 10 cases exactly match their ground-truth unordered pair of reference IDs (including multiplicity for same-finger double impressions); otherwise `0`.
