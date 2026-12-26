The silent video `/workspace/input.mp4` is 960x540 at 30 fps. It contains eight live clips of the same tuning-fork-in-water splash recording. The clips are separated by short black gaps and are numbered 1 through 8 by their appearance order in the input video. Audio is absent.

The eight clips were cut from one continuous slow-motion recording and then shuffled. Using only visible droplet trajectories, water-surface evolution, and the fork's visible interaction with the water, recover the clips' original temporal order from earliest to latest in the source recording.

A clip that begins earlier in the source recording must appear earlier in your answer, even when two clips overlap in time. Do not use the order in which clips appear in `/workspace/input.mp4` as a guess. Treat the black gaps as separators, not as clips.

Write the answer to `/workspace/answer.json` using exactly this schema:

```json
{
  "ascending_order": [<int>, <int>, <int>, <int>, <int>, <int>, <int>, <int>]
}
```

`ascending_order` must be a permutation of `[1, 2, 3, 4, 5, 6, 7, 8]`, listed from the earliest source clip to the latest source clip.
