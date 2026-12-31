## Task

Using the coupled visual indicators (fruit size, rind striping/dullness, impact hand velocity, and surface rebound) together with the acoustic resonance and damping of each tap, classify every watermelon as either `"ripe"` or `"unripe"`.

## Inputs

The video `/workspace/input.mp4` (`608×800`, `30 fps`, `8.0 s`, with `48 kHz` field audio and zero speech) shows 6 different watermelons in a field (`Melon 1` through `Melon 6`) being tapped by hand to assess ripeness. Each clip is preceded by a `0.6 s` silent title card followed by `0.73 s` of live tapping footage:

- `melon_1`: `0.60s – 1.33s`
- `melon_2`: `1.93s – 2.67s`
- `melon_3`: `3.27s – 4.00s`
- `melon_4`: `4.60s – 5.33s`
- `melon_5`: `5.93s – 6.67s`
- `melon_6`: `7.27s – 8.00s`

- Input video (with audio): `/workspace/input.mp4`

## Requirements

Assign one label to each melon.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "melons": {
    "melon_1": "<ripe|unripe>",
    "melon_2": "<ripe|unripe>",
    "melon_3": "<ripe|unripe>",
    "melon_4": "<ripe|unripe>",
    "melon_5": "<ripe|unripe>",
    "melon_6": "<ripe|unripe>"
  }
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
