## Task

Watch the silent overhead piano performance in `/workspace/input.mp4`. Transcribe every new key attack by both hands, in chronological order. The keys follow standard piano tuning, with lower pitches on the left. Middle C (C4) is the white key immediately to the left of the two-black-key group nearest the horizontal midpoint of the image.

## Inputs

Video: `/workspace/input.mp4`

## Requirements

- Group the pitches of one simultaneous musical attack together, even if the hands land slightly apart. Keep successive attacks separate, including when the hands alternate. List each pitch once per group.
- Count each repeated strike, even when the same passage returns. Do not count held keys, ties, releases, pedal resonance or fingers resting on a key. Include only attacks that start inside the clip.
- Accidentals may use sharps or flats. Pitch order within a group does not matter. Octave, grouping, repetition and chronological order must all match.
- Use only the supplied video. Do not search for the recording or the score. Do not submit durations, fingering, song title or composer.

## Output Format

Write one JSON object to `/workspace/answer.json` with exactly one field named `notes`. Its value is a list of onset groups. Each group is a nonempty list of pitches in scientific pitch notation, from A0 to C8. Example format for three unrelated onsets:

```json
{"notes": [["D3"], ["F3", "A3", "Db5"], ["Db5"]]}
```

## Scoring

Scoring is binary. The complete ordered list of onset groups must match to earn 1. A missing or extra strike, wrong pitch or octave, or incorrect grouping or sequence earns 0. Edit-distance diagnostics give no partial credit.
