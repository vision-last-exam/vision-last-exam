The video `/workspace/input.mp4` (`24.0 s`, with audio) consists of 6 consecutive clips (`Clip 1` through `Clip 6`) of hands typing on a mechanical keyboard recorded with a close-up microphone and zero background music. Each clip is preceded by a `0.8 s` silent title card (`Clip 1`..`Clip 6`) followed by `3.2 s` of typing footage:
- `clip_1`: `0.8s – 4.0s`
- `clip_2`: `4.8s – 8.0s`
- `clip_3`: `8.8s – 12.0s`
- `clip_4`: `12.8s – 16.0s`
- `clip_5`: `16.8s – 20.0s`
- `clip_6`: `20.8s – 24.0s`

Within each clip independently, a constant artificial audio-video time offset `offset_ms` (in milliseconds, between `-350` and `+350` ms) has been applied to the audio track relative to the original synchronized video:
- A **positive** `offset_ms` (`> 0`) means the **audio is delayed (lags behind the video)** — you hear each keystroke `offset_ms` milliseconds *after* the finger visually strikes the key.
- A **negative** `offset_ms` (`< 0`) means the **audio leads the video** — you hear each keystroke `|offset_ms|` milliseconds *before* the finger visually strikes the key.
- `0` means audio and video are synchronized.

For each of the 6 clips, determine the signed audio offset in milliseconds (`offset_ms`).

- Input video (with audio): `/workspace/input.mp4`
- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "offsets_ms": {
    "clip_1": <number>,
    "clip_2": <number>,
    "clip_3": <number>,
    "clip_4": <number>,
    "clip_5": <number>,
    "clip_6": <number>
  }
}
```

The score is 1 if all six signed offsets are within 40 ms of their respective reference offsets, inclusive. Otherwise it is 0.
