## Task

Using the synchronized smash biomechanics, shuttlecock exit dynamics, and racket-string impact acoustics, order the 7 clips from **lowest string tension to highest string tension**.

## Inputs

The video `/workspace/input.mp4` (`608×600`, `30 fps`, `10.7 s`, with `48 kHz` indoor court audio) shows 7 consecutive live badminton overhead smashes (`Clip 1` through `Clip 7`) performed by the same player on the same indoor court using rackets strung at **7 strictly distinct string tensions** spanning from `11 lbs` (lowest tension) to `31 lbs` (highest tension).

- Input video (with audio): `/workspace/input.mp4`

## Requirements

Each clip is preceded by a `0.6 s` silent title card (`Clip 1`..`Clip 7`) followed by `0.93 s` of live smash footage and native impact sound:
- `Clip 1` (`1`): `0.60s – 1.53s`
- `Clip 2` (`2`): `2.13s – 3.07s`
- `Clip 3` (`3`): `3.67s – 4.60s`
- `Clip 4` (`4`): `5.20s – 6.13s`
- `Clip 5` (`5`): `6.73s – 7.67s`
- `Clip 6` (`6`): `8.27s – 9.20s`
- `Clip 7` (`7`): `9.80s – 10.73s`

`ascending_order` must be a permutation of integers `1` through `7` ordered from lowest string tension (`11 lbs`) to highest string tension (`31 lbs`).

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "ascending_order": [c1, c2, c3, c4, c5, c6, c7]
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
