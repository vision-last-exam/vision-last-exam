# Deep-sea target localization audit

A marine-survey team sampled five short sequences of real underwater imagery from moving cameras and midwater observations. The team annotated an initial target box for each individual of interest. Track each anchored physical object and recover its actual location in the requested later frames.

## Inputs

Under `/workspace/assets/`:

- `manifest.json` describes five clips (`A`–`E`), each with a scene type, chronological frame IDs, relative timestamps and original image paths.
- `queries.json` lists 34 individually anchored targets. Each query contains an ID, clip, anchor frame, the supplied initial bounding box `anchor_bbox_xywh`, and the target frame IDs to predict.
- `frames/*.jpg` contains the original-resolution 1920 × 1080 images. Intermediate frames are available to resolve motion and identity. There are **no later-frame detection boxes, candidate positions, or identity labels**.

The target is the same individual physical object enclosed by the supplied initial box, not another nearby look-alike. In later images a target may be translated, may change apparent size or shape, or may have left the field of view. Predict a tight axis-aligned pixel bounding box covering the visible object at each requested frame, or JSON null when that object is absent from the image.

## Output

Write `/workspace/answer.json` as UTF-8 JSON:

```json
{
  "tracks": {
    "<query-id>": {
      "<target-frame-id>": [101.2, 222.3, 35.5, 41.8],
      "<another-target-frame-id>": null
    }
  }
}
```

Each visible prediction must be an array of four finite numbers `[left, top, width, height]` in original-resolution pixels, with positive width and height and within the frame. Coordinate origin is the upper-left corner, x increases rightward, y increases downward. Use the JSON value `null` for an absent target, not a string or empty box. Include every requested query and target frame exactly once; no extra keys or anchor predictions.

Scoring is binary. All 166 requested predictions must pass. For a visible object, the predicted and expert boxes must have intersection over union (IoU) ≥ 0.50. Their center differences in each axis must also lie within `max(3 pixels, 0.25 × corresponding expert box width or height)`. Absent objects require exactly null. The standard IoU criterion and object-relative center criterion accommodate annotation precision while still validating location of the correct individual. Use only the supplied visual inputs.
