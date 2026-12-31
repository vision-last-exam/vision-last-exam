## Task

Watch the silent, oblique view of a grand piano in `/workspace/input.mp4`. Transcribe every new key attack by both hands in chronological order. Pitch increases from the far left to the near right. On this 88-key piano the lowest white key is A0. Middle C (C4) is the white key immediately to the low-pitch side of the fourth pair of black keys counting from the bass end. Count the real keys only. The glossy panel reflects the hands and keyboard.

## Inputs

Video: `/workspace/input.mp4`

## Requirements

- Group the pitches of one simultaneous musical attack together, even if the hands land slightly apart. Keep successive attacks separate. List each pitch once per group.
- Count each repeated strike. Do not count held keys, ties, releases, pedal resonance or fingers resting on a key. Include only attacks that start inside the clip.
- Accidentals may use sharps or flats. Pitch order within a group does not matter. Octave, grouping, repetition and chronological order must all match.
- Use only the supplied video. Do not search for the recording or the score. Do not submit durations, fingering, song title or composer.

## Output Format

Write one JSON object to `/workspace/answer.json` with exactly one field named `notes`. Its value is a list of onset groups. Each group is a nonempty list of pitches in scientific pitch notation, from A0 to C8. Example format for three unrelated onsets:

```json
{"notes": [["D3"], ["F3", "A3", "Db5"], ["Db5"]]}
```

## Scoring

The reward is 1 for an exact match of the complete sequence of onset groups and 0 otherwise.
