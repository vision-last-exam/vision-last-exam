## Task

For each final resting slot (`slot_1` through `slot_6`, ordered left to right), determine:
- `top`: integer `1..6` of the face pointing vertically upward (`+Z`),
- `front`: integer `1..6` of the face pointing toward the viewer (`-Y`, front/south).

## Inputs

The silent video `/workspace/input.mp4` (`960x540`, `24 fps`, `18.0 s`, no audio) shows **6 standard right-handed Western six-sided dice** resting on a horizontal table across 6 slots (`slot_1` on the far left through `slot_6` on the far right).

### Sequence Structure

1. **Initial Calibration (`0.0 s - 1.2 s`):** Gold laser-projected pips briefly illuminate the visible faces of all 6 resting dice, uniquely determining each die's initial 3D orientation. By `t = 1.35 s`, the projection turns off, leaving **6 completely blank, visually identical ivory cubes**.
2. **Continuous Pause-Free Non-Abelian 3D Tumbling & Swapping (`1.65 s - 17.15 s`):** For 15.5 uninterrupted seconds, all 6 smooth unmarked cubes lift into mid-air and tumble continuously through asynchronous, arbitrary-axis 3D rotations (passing through generic tilted non-axis-aligned orientations with zero intermediate resting pauses) while pairs of cubes simultaneously swap table slots along collision-free curved paths. Only at `t = 17.15 s` do the 6 cubes touch down flat and axis-aligned on the 6 resting slots.
3. **Final Rest (`17.2 s - 18.0 s`):** All 6 unmarked cubes rest flat and axis-aligned in `slot_1` (leftmost) through `slot_6` (rightmost).

## Requirements

### Die Geometry & Coordinate Convention

Every die follows the standard right-handed Western pip layout:
- Opposite faces sum to `7`: `(1, 6)`, `(2, 5)`, and `(3, 4)`.
- In the right-handed table coordinate frame (`+X` right/east, `+Y` away/north into the scene, `-Y` front/south toward the viewer, `+Z` vertically up): when face `1` points straight up (`+Z`, top) and face `2` faces forward toward the viewer (`-Y`, front/south), face `3` faces right (`+X`, east), face `4` faces left (`-X`, west), face `5` faces away (`+Y`, back/north), and face `6` faces down (`-Z`, bottom).

The stationary overhead oblique camera views the horizontal table from the front/south side looking down and north (`+X` rightwards on screen, `-Y` toward the bottom of frame, `+Z` vertically upward), so both the top (`+Z`, upper visible face) and front (`-Y`, lower visible face) faces of resting dice are clearly visible.

## Output Format

Write a single UTF-8 JSON object to `/workspace/answer.json` with exact single top-level key `"final_slots"` (no duplicate keys and no extra keys):

```json
{
  "final_slots": {
    "slot_1": {"top": <int 1..6>, "front": <int 1..6>},
    "slot_2": {"top": <int 1..6>, "front": <int 1..6>},
    "slot_3": {"top": <int 1..6>, "front": <int 1..6>},
    "slot_4": {"top": <int 1..6>, "front": <int 1..6>},
    "slot_5": {"top": <int 1..6>, "front": <int 1..6>},
    "slot_6": {"top": <int 1..6>, "front": <int 1..6>}
  }
}
```

## Scoring

Strict binary reward (`1` or `0`): `reward = 1` if and only if all 6 final slots (`slot_1` through `slot_6`) match both `top` and `front` exactly (each `(top, front)` pair must be a valid orthogonal pair with `top != front` and `top + front != 7`); otherwise `0`.
