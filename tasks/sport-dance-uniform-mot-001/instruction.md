# Clone-Uniform Multi-Athlete Formation Identity Persistence Tracking (MOT)

## Objective

In `/workspace`, you are given **16 silent `20 fps` (`960x540`) synchronized dance-formation video clips** (`clips/formation_01.mp4` through `clips/formation_16.mp4`, `3.05–8.40 s` each, `1,601` frames and `134` total performers) featuring ensembles of **6 to 14 identically dressed ("clone-uniform") performers** executing multi-stage horizontal lane crossovers and full-body occlusions, together with bounding-box detections in `/workspace/formations.json`.

For each clip `formation_01` .. `formation_16` in `/workspace/formations.json`:
- `start_athletes` gives the bounding boxes `[x, y, w, h]` (in `960x540` pixel coordinates, top-left `(x, y)` and `(w, h)` width/height) of the `k` athletes `"A1"` .. `"Ak"` on **frame `0`**, ordered strictly left-to-right by box center `x + 0.5 * w`.
- `intermediate_checkpoints` gives a list (possibly empty `[]` for end-to-end un-anchored clips such as `formation_05`, `06`, `07`, `09`, `10`) of sparse intermediate keyframe entries `{"frame_index": <int>, "unlabeled_boxes": [[x, y, w, h], ...]}`. Each `unlabeled_boxes` array contains the `k` athlete boxes on zero-based frame `frame_index`, **unlabeled and randomly deranged** (bearing no correlation with athlete ID or left-to-right position).
- `end_boxes` gives the **unlabeled, randomly deranged** bounding boxes `[x, y, w, h]` of the exact same `k` athletes `"B1"` .. `"Bk"` on the **final frame** (`frame_count - 1`).

Because all performers within each clip wear identical uniforms (including `14`-performer ensembles wearing identical black shirts and face masks) and execute rapid multi-person crossovers and foreground-over-background occlusions across long un-anchored spans (up to `132` consecutive frames between keyframes), static appearance/color re-identification, no-crossover ordering, and frame-to-checkpoint nearest-box assignment all fail. You must continuously track every athlete through the intermediate video frames to recover the exact 1-to-1 bijection from `A1..Ak` to `B1..Bk`, the left-to-right horizontal ordering of `A1..Ak` at every intermediate checkpoint frame, and the final left-to-right ordering of `A1..Ak`.

## Workspace Layout

- `/workspace/formations.json` — Manifest listing `formation_01` .. `formation_16`, each with `clip_id`, `clip_path`, `fps` (`20`), `frame_count`, `resolution` (`[960, 540]`), `start_athletes`, `intermediate_checkpoints`, and `end_boxes`.
- `/workspace/clips/formation_01.mp4` .. `/workspace/clips/formation_16.mp4` — Silent H.264 `20 fps` videos (`960x540`).

## Output Format

Write UTF-8 JSON (without duplicate or whitespace-colliding keys, `<= 256 KiB`) to `/workspace/answer.json` matching this exact schema (synthetic `4`-athlete placeholder shown; actual clips have `6` to `14` athletes):

```json
{
  "clips": {
    "formation_01": {
      "identity_mapping": {
        "A1": "B3",
        "A2": "B1",
        "A3": "B4",
        "A4": "B2"
      },
      "checkpoint_left_to_right_orders": {
        "15": ["A2", "A1", "A4", "A3"]
      },
      "end_left_to_right_order": ["A2", "A4", "A1", "A3"]
    },
    "formation_02": { "...": "..." },
    "formation_05": {
      "identity_mapping": { "...": "..." },
      "checkpoint_left_to_right_orders": {},
      "end_left_to_right_order": ["..."]
    },
    "formation_16": { "...": "..." }
  }
}
```

Where for every clip `formation_01` .. `formation_16`:
- `identity_mapping`: a strict 1-to-1 bijection mapping every start athlete ID `"A1"` .. `"Ak"` to its exact final-frame box ID `"B1"` .. `"Bk"`.
- `checkpoint_left_to_right_orders`: a JSON object whose keys are the stringified `frame_index` values (`"<frame_index>"`) of every entry in that clip's `intermediate_checkpoints` (`{}` if `intermediate_checkpoints` is empty), mapping each keyframe to the exact permutation of `["A1", ..., "Ak"]` sorted in ascending order of their matched checkpoint bounding-box horizontal center `x + 0.5 * w`.
- `end_left_to_right_order`: the exact permutation of `["A1", ..., "Ak"]` sorted in ascending order of their matched final-frame bounding-box horizontal center `x + 0.5 * w`.

## Evaluation

Binary pass/fail (`1` or `0`): you pass (`reward = 1`) if and only if `/workspace/answer.json` is valid JSON with no duplicate or whitespace-colliding keys and **all `16 / 16` clips** match **every single athlete and checkpoint** (`134 / 134` exact `identity_mapping` entries, all `23 / 23` exact `checkpoint_left_to_right_orders` permutations, and all `16 / 16` exact `end_left_to_right_order` permutations).
