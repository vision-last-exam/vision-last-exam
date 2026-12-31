## Task

Watch the silent split-screen classical guitar performance in `/workspace/input.mp4`. The left panel shows the plucking hand and the right panel shows the fretting hand for the same passage. Transcribe every new musical note in the clip, in order, using the actual string and fret played.

## Inputs

Video: `/workspace/input.mp4`

## Requirements

- Strings 1 through 6 are tuned E4, B3, G3, D3, A2, E2. In the right panel the thin first string runs along the lower-right edge of the neck, the thick sixth string along the upper-left edge. The light nut is at the upper right. Count fret spaces from the nut toward the body at lower left. The first space is fret 1. Open strings are fret 0. Use frets 0 through 19.
- Include both melody and bass. Report only strings that sound a new note. Count each rearticulation, including notes played on a string that is already held down. Ignore silent finger placements, continuing notes, damping, handling noise and releases without a new musical pitch. The cut may fall inside a measure. Do not complete the phrase beyond the clip.
- Group notes of the same musical attack, including a bass and treble played slightly apart. For this clip, group onsets within five video frames of the first onset of the group (about 0.167 seconds). Keep later attacks separate. List each string at most once per group. Order within a group does not matter.
- Use only the supplied video. Do not search for the performance or a score. Do not include timestamps, pitch names, finger numbers, durations or commentary.

## Output Format

Write exactly one JSON object to `/workspace/answer.json` with the single field `events`. Each event is a nonempty list of [string, fret] integer pairs. Unrelated example:

```json
{"events":[[[4,2]],[[1,3],[6,0]],[[4,2]]]}
```

## Scoring

The complete ordered sequence must match exactly for a score of 1. Any missing, extra or misgrouped note, or any wrong string or fret, scores 0. The same pitch played on a different string is not equivalent. Edit distance is diagnostic only.
