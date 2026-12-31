## Task

Watch the silent performance in `/workspace/input.mp4`. Reconstruct the guitar tablature for the visible player's complete phrase. Report the actual string and fret used for each new musical note, in chronological order.

## Inputs

Video: `/workspace/input.mp4`

## Requirements

- In this view, string 1 is the thinnest string at the **bottom** of the fretboard and string 6 the thickest at the **top**. Standard tuning from string 1 to 6 is E4, B3, G3, D3, A2, E2.
- Count frets from the nut at screen right toward the body at screen left. Open is 0. The dark wrap near the nut is not a capo. The double dot marks fret 12. Use fret numbers 0 through 24.
- Include every new played pitch, including hammer-ons and pull-offs without a new pick stroke. Count rearticulations separately even at the same position. Exclude notes already ringing at the start, mere finger placements, damping, releases without a new pitch, incidental string noise and sustained notes.
- Simultaneous notes belong in one event, even if the pick crosses their strings slightly apart. Order within that group is irrelevant. Use each string at most once per event. Keep successive melodic notes separate. The same pitch on another string does not count as the same fingering.
- Use only this video. Do not search for the performer, recording or score. Omit times, durations, technique labels, song names and commentary.

## Output Format

Write exactly one JSON object to `/workspace/answer.json` with the single key `events`. Each event is a nonempty list of [string, fret] integer pairs. Unrelated example showing a single note, a simultaneous pair and another single note:

```json
{"events":[[[3,4]],[[1,3],[5,0]],[[3,4]]]}
```

## Scoring

The score is 1 only for the exact complete event sequence with correct grouping, string and fret. Otherwise it is 0. Edit counts are diagnostic only.
