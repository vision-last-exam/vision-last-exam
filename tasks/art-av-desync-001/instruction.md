## Task

For each of the 6 clips, determine the signed audio offset in milliseconds (`offset_ms`).

## Inputs

The video `/workspace/input.mp4` (about 24 s, with audio) contains six clips of hands typing on a mechanical keyboard, recorded with a close-up microphone and no background music. Each clip begins with a title card followed by 3.2 s of typing footage.

The time windows below are nominal. The frame ranges identify the typing footage in the supplied 30 fps video, using zero-based indices with both endpoints included. Use the original audio and video timestamps when comparing events.

| Clip | Nominal window (s) | Typing frames |
| --- | --- | --- |
| `clip_1` | 0.8–4.0 | 25–120 |
| `clip_2` | 4.8–8.0 | 145–240 |
| `clip_3` | 8.8–12.0 | 265–360 |
| `clip_4` | 12.8–16.0 | 385–480 |
| `clip_5` | 16.8–20.0 | 505–600 |
| `clip_6` | 20.8–24.0 | 625–720 |

- Input video (with audio): `/workspace/input.mp4`

## Requirements

Within each clip independently, a constant artificial audio-video time offset `offset_ms` (in milliseconds, between `-350` and `+350` ms) has been applied to the audio track relative to the original synchronized video:
- A **positive** `offset_ms` (`> 0`) means the **audio is delayed (lags behind the video)** — you hear each keystroke `offset_ms` milliseconds *after* the finger visually strikes the key.
- A **negative** `offset_ms` (`< 0`) means the **audio leads the video** — you hear each keystroke `|offset_ms|` milliseconds *before* the finger visually strikes the key.
- `0` means audio and video are synchronized.

## Output Format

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

## Scoring

The score is 1 if all six signed offsets are within 40 ms of their respective reference offsets, inclusive. Otherwise it is 0.
