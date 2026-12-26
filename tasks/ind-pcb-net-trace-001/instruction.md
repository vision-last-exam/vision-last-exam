Trace the copper connections between 12 pairs of pads on a printed circuit board. For each connected pair, locate the vias where the path changes layers, in order from the first pad to the second.

## Inputs

- `/workspace/top.png` and `/workspace/bottom.png` are full-board X-ray CT slices of the two outer copper layers of the same board. Both images use the same orientation, scale and pixel grid. Do not mirror the bottom image.
- `/workspace/targets.json` gives 16 pad locations in `pads` and the 12 directed query keys in `pairs`. Each pad has a `layer` (`top` or `bottom`) and an interior point `x`, `y`. The top-left pixel is (0, 0). The x coordinate increases to the right and y increases downwards.

Use only these files and local computation. All coordinates refer to the original 7017 × 4959 images.

## What counts as a connection

Follow the board's copper traces and pads. A plated through via connects the two outer layers at its hole. Overlapping traces on different layers do not connect just because they cross in projection. The selected signals use only the two shown layers and through vias. Ignore internal power and ground planes and any connections through components.

Determine the intended copper routing despite CT noise. The selected connections have a unique simple path. For a key `X-Y`, start at X and end at Y. Include only the vias where that path changes layers. Exclude unused branches and detours. A pad can occur in several queries and may connect to multiple pads.

## Answer and scoring

Write a UTF-8 JSON object to `/workspace/answer.json` with exactly one key, `routes`. Its value must be an object containing exactly the 12 keys in `pairs`, spelled in the given direction. Object key order is immaterial. Each entry must have exactly two fields.

- `connected` is a JSON boolean.
- `vias` is an ordered array of hole centers `[x, y]`. Use integer pixel coordinates with 0 ≤ x < 7017 and 0 ≤ y < 4959. Use an empty array for a disconnected pair or a path with no layer changes.

The following fictitious keys and coordinates illustrate the format only.

```json
{
  "routes": {
    "Q-R": {"connected": true, "vias": [[1330, 811], [2725, 1630]]},
    "S-T": {"connected": false, "vias": []}
  }
}
```

Score is 1 only if all 12 decisions are correct and every via list has the exact count and traversal order, with each center at most 8 pixels from its reference center in Euclidean distance. Otherwise the score is 0. Missing files, malformed JSON, duplicate keys at any depth, extra fields, a byte order mark or files larger than 64 KiB score 0.
