You are performing precision industrial macro visual quality inspection on two electronic/electrical component families (`cable` cross-sections and TO-92 `transistor` packages) captured at `1024×1024` pixels under standardized studio lighting.

**Reference Defect-Free Samples:**
- `/workspace/images/ref_cable_good.png` (`1024×1024`) — pristine 3-core insulated power cable cross-section (green top core, blue bottom-left core, grey bottom-right core, intact white outer sheath, neatly cut stranded copper conductors).
- `/workspace/images/ref_transistor_good.png` (`1024×1024`) — pristine TO-92 black plastic transistor mounted vertically on a copper perfboard with three intact, straight, symmetrically spaced metallic leads.

**Blind Inspection Samples:**
Inspect all 10 blind test images in `/workspace/images/`:
- `/workspace/images/item_01.png` through `/workspace/images/item_10.png` (each `1024×1024` pixels).

Each image is either **defect-free** (`status = "good"`, `defect_type = "none"`, `point = null`) or **defective** (`status = "defective"`), containing a single industrial defect from the following taxonomy:
- For **cable** images:
  - `bent_wire` — protruding or bent stranded copper wires sticking out of a core
  - `cut_inner_insulation` — cut, nicked, or torn colored inner wire insulation
  - `poke_insulation` — puncture/pinhole indentation in the white outer insulation sheath
  - `cable_swap` — wrong wire color-code configuration (e.g., duplicate color replacing one of green/blue/grey)
  - `missing_wire` — hollow inner insulation jacket missing its copper conductor bundle
- For **transistor** images:
  - `bent_lead` — one of the three metallic legs is bent/deflected out of alignment (often subtly near the tip)
  - `cut_lead` — one of the three metallic legs is clipped/shortened
  - `damaged_case` — chip, crack, or surface damage on the black epoxy transistor body

For every defective image, also localize the defect by reporting a single pixel coordinate `[x, y]` (`0 <= x < 1024`, `0 <= y < 1024`, origin at top-left, `x` rightward, `y` downward) falling on the defective region.

**Scoring:** A binary reward of 1 requires all 10 items to match the exact status and defect type. Every defect-free item must include `"point": null`. For defective items, the point is rounded to the nearest integer pixel (ties to even), checked against the image bounds, and must lie within the ground-truth defect mask or its Euclidean 16-pixel dilation (inclusive). Any incorrect item gives reward 0.

Write `/workspace/answer.json` with this exact JSON schema:

```json
{
  "items": {
    "item_01": {"status": "good" | "defective", "defect_type": "<type_or_none>", "point": [x, y] | null},
    "item_02": ...,
    ...
    "item_10": ...
  }
}
```
