Each of the 10 silent overhead time-lapse videos (`/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`) records a physical laboratory granular-mechanics shortening experiment conducted in the same tabletop shear-compression sandbox. In every run, a stratified pack of dry granular sand—containing pre-formed linear or oblique basin troughs (pink surface cover) separated by thicker platform domains (blue surface cover), with varying hidden basal detachment rheologies (brittle high-friction sand, low-friction glass microbeads, ductile viscous PDMS silicone putty, or a buried rigid basal plate) and basin-fill mechanics—is compressed from left to right by a rigid vertical moving wall. Every video shows only the top surface during shortening and ends strictly before post-experiment covering and vertical sectioning, so the internal 3D subsurface stratigraphy and fault geometry remain completely occluded underneath the sand.

On the left and right dark border margins of each video, a pair of red triangular markers (`▸` and `◂`) marks the exact horizontal transect line (parallel to the shortening direction) along which the solidified sand pack was physically sliced open with a knife after shortening.

The 18 images (`/workspace/section_A.png` through `/workspace/section_R.png`) are standardized vertical cross-sections (`720x160`, 8-bit grayscale, contrast-normalized, true 1:1 physical aspect ratio, with varying foreland crop extent and zero labels or rulers) photographed perpendicular to the knife-cut plane in the same laboratory apparatus. Every cross-section is oriented consistently with the top-view videos: the moving-wall hinterland is on the **left** and the undeformed foreland is on the **right**; the dark sand band draped directly over the deformed strata is the post-shortening protective cover marking the final surface topography. Exactly 10 of these 18 cross-sections are the true vertical reveals of `/workspace/clip_01.mp4` through `/workspace/clip_10.mp4` along their red-marked transects; the remaining 8 are unused real cross-sections from sibling experiments in the same sandbox (parallel platform thrusts, oblique platform-to-basin inversion crossings, and weak-fill basin interiors).

For each video clip, analyze the spatiotemporal evolution of surface thrust scarps, fault spacing and taper, back-thrusting, fold wavelength, oblique lateral ramps, basin-margin reactivation, and rheological deformation style along the marked transect to infer the hidden subsurface vertical stratigraphy and match the clip to its unique cross-section among `section_A` through `section_R`. Every clip maps to a distinct cross-section (strict injection; no cross-section may be assigned to more than one clip).

- Input videos: `/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`
- Candidate vertical cross-sections: `/workspace/section_A.png` through `/workspace/section_R.png`
- Output file: `/workspace/answer.json`

Write a single UTF-8 JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "matches": {
    "clip_01": "<section_A..section_R>",
    "clip_02": "<section_A..section_R>",
    "clip_03": "<section_A..section_R>",
    "clip_04": "<section_A..section_R>",
    "clip_05": "<section_A..section_R>",
    "clip_06": "<section_A..section_R>",
    "clip_07": "<section_A..section_R>",
    "clip_08": "<section_A..section_R>",
    "clip_09": "<section_A..section_R>",
    "clip_10": "<section_A..section_R>"
  }
}
```

Grading rules:
- The top-level JSON object must contain only the key `"matches"`, mapping the exact key set `clip_01` through `clip_10` (no missing, extra, duplicate, or whitespace-padded keys) to exact canonical section IDs `section_A` through `section_R` (string values with no leading or trailing whitespace).
- The assignment must be strictly injective: all 10 assigned section IDs must be distinct (reusing any section ID earns `0`), and 8 decoy sections remain unassigned.
- Non-standard JSON constants (`NaN`, `Infinity`, `-Infinity`) and malformed JSON are rejected.
- Strict all-or-nothing binary grading: reward is `1` if and only if all 10 clip-to-section matches equal ground truth; otherwise `0`.
