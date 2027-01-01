You are given 36 real wide-angle hazard-avoidance camera images collected by the NASA Mars 2020 Perseverance rover across **18 geographically disjoint** forward driving segments in Jezero Crater:

- `/workspace/front/front_01.jpg` through `/workspace/front/front_18.jpg`: 18 **pre-drive Front Left Hazcam** views captured looking **forward** over the upcoming Martian terrain before each drive segment.
- `/workspace/rear/rear_01.jpg` through `/workspace/rear/rear_18.jpg`: 18 **post-drive Rear Left Hazcam** views captured looking **backward** over the traversed Martian terrain after Perseverance completed a direct forward drive segment (`3.2–17.9 m` actual path length along the corridor, straightness ratio `1.00–1.27`, with zero backing maneuvers and heading changes up to `~33°`).

Both directories have been independently and randomly shuffled. Multiple segments share similar Jezero Crater geological terrain archetypes (smooth sand slopes, fractured bedrock slabs, dusty track corridors, and rocky regolith plains), so accurate matching requires resolving fine-grained 3D geometric correspondence rather than coarse scene categorization.

Physical geometry note:
- Because the rover drove forward through the corridor and then photographed the traversed terrain looking backward from the far end, each true `(front_XX, rear_YY)` pair observes the overlapping ground corridor under an approximate **180° viewpoint reversal** (with any gentle steering/yaw turn shifting the corridor laterally): left and right are reversed, near and far ground distances are depth-inverted, 3D boulders and bedrock outcrops expose their opposite faces under potentially different solar illumination angles, and fresh rover wheel tracks plus the rover's shadow appear across the traversed ground in the `rear` view.

Your task is to recover the exact **1-to-1 bijection** pairing every `front_XX` image with its true post-drive `rear_YY` counterpart from the same drive segment.

Write your final answer to `/workspace/answer.json` using the exact JSON schema below (placeholder IDs shown):

```json
{
  "matches": {
    "front_01": "<rear_ID>",
    "front_02": "<rear_ID>",
    "front_03": "<rear_ID>",
    "front_04": "<rear_ID>",
    "front_05": "<rear_ID>",
    "front_06": "<rear_ID>",
    "front_07": "<rear_ID>",
    "front_08": "<rear_ID>",
    "front_09": "<rear_ID>",
    "front_10": "<rear_ID>",
    "front_11": "<rear_ID>",
    "front_12": "<rear_ID>",
    "front_13": "<rear_ID>",
    "front_14": "<rear_ID>",
    "front_15": "<rear_ID>",
    "front_16": "<rear_ID>",
    "front_17": "<rear_ID>",
    "front_18": "<rear_ID>"
  }
}
```

Requirements and grading rules:

- The top-level JSON object must contain only the `"matches"` key.
- `"matches"` must map every key `"front_01"` through `"front_18"` to a unique value from `"rear_01"` through `"rear_18"` (a valid 1-to-1 bijection).
- Strict binary pass/fail (`{0, 1}`): reward is `1` if and only if **all 18 out of 18** pairs exactly match the ground-truth drive segments; otherwise reward is `0`.
- Partial match count (`matched / 18`) is logged in `/logs/verifier/report.json`.
