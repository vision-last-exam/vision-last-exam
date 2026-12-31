## Task

For each clip, inspect the metallic meniscus geometry, solder wetting, lead-to-pad contact, and flux/paste state to identify **two** physical properties:

1. **`component`** — the electronic package / joint type shown (one of 3 values):
   - `"gull_wing"`: surface-mount gull-wing IC leads (TSOP/SOIC lead row)
   - `"qfn"`: quad-flat no-leads (QFN) package perimeter pads/edges
   - `"through_hole"`: plated through-hole header pins and annular pads

2. **`defect`** — the primary IPC-A-610 micro-soldering condition shown (one of 6 values):
   - `"normal_acceptable"`: properly reflowed, flat-seated leads with smooth, concave/conical wetted fillets and no shorts or exposed bare pads
   - `"unreflowed_paste"`: matte, dull, granular unmelted solder paste smeared across leads/pads prior to reflow
   - `"solder_bridge"`: continuous molten/solidified metallic solder shorting across two or more adjacent IC leads (distinct from clear glossy flux residue)
   - `"lifted_floating_lead"`: package seated high/tilted with visible air gap and floating perimeter leads disconnected above the PCB pads
   - `"insufficient_or_unsoldered"`: bare gold/copper pads or severely starved perimeter/through-hole pads lacking proper wetted solder fillets
   - `"excess_solder_blob"`: oversized convex spherical solder dome bulging excessively over the pin and pad

## Inputs

You are given **10 silent, high-magnification optical digital-microscope video clips** (`640×360`, `60 fps`, uniform duration `2.50 s` each, audio removed, microscope UI and captions cropped out) inspecting electronics solder joints across multiple IC packages and viewing angles:

- `/workspace/joint_01.mp4` through `/workspace/joint_10.mp4`

## Requirements

- Every key `joint_01` through `joint_10` must be present with valid `component` and `defect` strings from the allowed vocabularies above.

## Output Format

Write a JSON file to `/workspace/answer.json` with this exact schema:

```json
{
  "joints": {
    "joint_01": {"component": "qfn", "defect": "normal_acceptable"},
    "joint_02": {"component": "gull_wing", "defect": "solder_bridge"},
    ...
    "joint_10": {"component": "through_hole", "defect": "excess_solder_blob"}
  }
}
```

## Scoring

- A clip counts as **correct** if and only if **both** `component` and `defect` exactly match ground truth.
- Binary pass/fail (`1` or `0`): reward is `1` if and only if **all 10 out of 10** clips are completely correct.
