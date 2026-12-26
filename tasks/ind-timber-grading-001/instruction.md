Inspect all 24 sawn-timber production scans in `/workspace/boards/01.jpg` through `/workspace/boards/24.jpg`. Report **every instance** of the five features below, including small pin knots and sound knots. Inspect the wood only. Ordinary growth bands, surface roughness, saw or planer marks and the conveyor are outside the grading scope.

| Grade | Definition |
|---|---|
| `intact_knot` | A retained branch section or pin knot, whether intergrown or dark-rimmed, with no visible fissure across its interior. |
| `cracked_knot` | A retained knot with a distinct open fissure across its interior. |
| `missing_knot` | A fallen branch plug leaving a cavity or an open notch at the edge. |
| `crack` | A split in the board outside a knot, including an end check. |
| `resin` | A localized pitch pocket or resin bead in the wood. |

Count each knot once. A split confined to a knot belongs to that knot. For a cracked knot, any point on the knot counts. For a missing knot, mark the cavity.

Write `/workspace/answer.json` as a single UTF-8 JSON object of at most 65,536 bytes. Use exactly the 24 filename stems `"01"` through `"24"` as keys, each once. Each value is an unordered array of detections, or `[]` for a scan with no reportable features. Each detection has exactly two fields, `defect_type` for the grade and `point` for one pixel on that feature. A hypothetical array is `[{"defect_type":"crack","point":[285,413]},{"defect_type":"intact_knot","point":[1649,794]}]`.

Use integer coordinates `[x,y]` in the original 2304 × 1024 scan. The upper-left pixel is `[0,0]`, x increases to the right through 2303 and y increases downward through 1023.

Each detection must match a distinct annotated feature of the same grade in that scan. Its Euclidean distance to the nearest pixel center in that feature's mask must be at most 16 pixels. A reward of 1 requires a complete one-to-one match in every scan, with no omissions, duplicate detections or extra detections. Otherwise the reward is 0.
