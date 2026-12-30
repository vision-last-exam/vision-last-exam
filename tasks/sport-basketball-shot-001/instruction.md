The silent video contains 6 basketball shots filmed from behind the shooter. Each shot is preceded by a title card (`Shot 1` .. `Shot 6`) and is cut after the release, before the ball reaches the rim:

- `Shot 1`: `0.60s – 1.79s`
- `Shot 2`: `2.39s – 3.56s`
- `Shot 3`: `4.16s – 5.34s`
- `Shot 4`: `5.94s – 7.13s`
- `Shot 5`: `7.73s – 9.11s`
- `Shot 6`: `9.71s – 11.09s`

Decide whether each shot is a make or a miss.

- Input video: `/workspace/input.mp4`
- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "shots": {
    "shot_01": "<make|miss>",
    "shot_02": "<make|miss>",
    "shot_03": "<make|miss>",
    "shot_04": "<make|miss>",
    "shot_05": "<make|miss>",
    "shot_06": "<make|miss>"
  }
}
```

Each value must be `make` or `miss`. Reward is 1 only if all 6 shots are correct.
