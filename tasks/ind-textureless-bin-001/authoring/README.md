# Authoring & Validation Notes — `ind-textureless-bin-001`

- **Domain:** `D04 Industrial Engineering`
- **Capability:** `II. Hyper-Capacity`
- **Modality:** `multi_image` (`80` stripped JPEG images, `6.06 MiB` total, `audio_removed = true`, `strict_zero_face`)
- **Source:** `bop-benchmark/tless` (`CC-BY-4.0`, Hodan et al., WACV 2017)

## Solvability Reason

Diagnostic visual evidence resides in the 3 wide-spaced (`~120 deg` azimuth separation) cropped PrimeSense photographs per inspection bin (`bins/bin_01_v1..v3.jpg` .. `bin_16_v1..v3.jpg`) paired with the 30 four-view reconstructed part reference sheets (`references/part_01.jpg`..`part_30.jpg`) and exact millimeter bounding dimensions (`catalog.json`). Across the 3 viewpoints per bin, every one of the 116 physical industrial electrical components achieves high direct visibility (`>= 0.86` minimum best-view visibility across 15/16 bins and `>= 0.62` on the 18-part dense pile) while outer calibration markers are cropped out, allowing an ideal inspector to distinguish fine-grained 3D geometric traits (fluted vs. smooth caps, bore/pin profiles, stepped necks, collar ribs, and relative millimeter scale) and deduplicate stacked instances across views without triple-counting. Ground truth is the exact physical inventory placed in each T-LESS PrimeSense test scene (`scene_gt.json`), and exact all-16 multiset grading over 30 confusable textureless classes yields a negligible random-guess probability (`<< 10^-30`).

## Airgapped Frontier Model Failure Attribution (`--network none`)

Both official VLE flagship models were evaluated inside an isolated airgapped Docker container (`--network none`) with full `run_bash` (Python/NumPy/SciPy/OpenCV/PIL) AND high-resolution `view_images` tool access (`max_turns = 26`, `max_tokens = 16384`, `reasoning_effort = xhigh`):

| Model | Effort | Turns | Elapsed | Valid JSON | Exact Bins | Total L1 Count Err | Reward |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `GPT-6.3 Astra` (`gpt-6.3-astra-azure`) | `xhigh` | 26 | 661.0 s | Yes (`err=None`) | **12 / 16** | 7 | **0** |
| `Claude Opus 5.6` (`claude-opus-5-6-official`) | `xhigh` | 26 | 679.0 s | Yes (`err=None`) | **0 / 16** | 116 | **0** |

`GPT-6.3 Astra xhigh` solved 12/16 bins identically (confirming complete prompt clarity and visual solvability of the cropped multi-view bin photos and 4-view reference sheets) while failing 4 cluttered bins (`total_l1_count_error = 7`) due to genuine fine-grained 3D similarity among textureless sibling industrial parts under mutual occlusion. `Claude Opus 5.6 xhigh` produced schema-valid JSON but failed all 16/16 bins (`reward = 0`).
