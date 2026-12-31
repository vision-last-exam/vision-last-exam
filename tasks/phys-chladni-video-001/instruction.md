## Task

All audio has been removed. Using only the visual standing-wave nodal patterns and live grain dynamics, order the 8 clips from **lowest resonant excitation frequency to highest resonant excitation frequency**.

## Inputs

The silent Full-HD video `/workspace/input.mp4` (`24.0 s`) shows 8 consecutive clips (`Clip 1` through `Clip 8`, each preceded by a `0.5 s` title slate followed by `2.5 s` of live footage) of the exact same center-driven square copper Chladni plate sprinkled with fine salt and vibrating at 8 distinct pure sinusoidal resonant frequencies between `500 Hz` and `5000 Hz`.

- Input video: `/workspace/input.mp4`

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "ascending_order": [<int>, <int>, <int>, <int>, <int>, <int>, <int>, <int>]
}
```

where `ascending_order` is a permutation of `[1, 2, 3, 4, 5, 6, 7, 8]` from lowest frequency to highest frequency.
