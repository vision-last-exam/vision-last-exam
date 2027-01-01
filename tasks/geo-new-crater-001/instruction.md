# Find the new crater

The folder `/workspace/images/` holds 10 pairs of spacecraft photographs of the surface of the Moon, `pair_01_before.png` / `pair_01_after.png` to `pair_10_before.png` / `pair_10_after.png`. In every pair the two photographs show the same ground, taken years apart.

Between the two photographs of a pair, a meteoroid struck the ground and left **exactly one new impact crater** with a diameter between 5 and 14 metres. Its rim, its shadowed wall and its sunlit wall are visible in the "after" photograph. The "before" photograph shows the same ground without it. Every other crater of that size in the "after" photograph is older and already existed in the "before" photograph.

About the images:

- 8-bit greyscale, north is up, east is right, scale 1.0 metre per pixel.
- The two photographs of a pair are not exactly registered. A small shift, rotation and scale difference remains, so the same ground point can be displaced by up to about 120 pixels.
- The Sun stood in a different direction in the two photographs, so slopes that are bright in one can be dark in the other. The table gives the azimuth of the Sun (degrees clockwise from north, the direction the light comes from) and its height above the horizon (degrees).
- Brightness was stretched separately for each image.

| pair | image size (pixels) | before: Sun azimuth / height | after: Sun azimuth / height |
|---|---|---|---|
| pair_01 | 1700 x 1700 | 271 / 41 | 86 / 45 |
| pair_02 | 1180 x 1180 | 88 / 44 | 274 / 29 |
| pair_03 | 1360 x 1360 | 256 / 32 | 98 / 19 |
| pair_04 | 1600 x 1600 | 250 / 41 | 109 / 42 |
| pair_05 | 1700 x 1700 | 48 / 31 | 305 / 24 |
| pair_06 | 1700 x 1700 | 266 / 11 | 103 / 34 |
| pair_07 | 1280 x 1280 | 270 / 42 | 87 / 37 |
| pair_08 | 1440 x 1440 | 102 / 33 | 257 / 38 |
| pair_09 | 1700 x 1700 | 225 / 45 | 101 / 18 |
| pair_10 | 1700 x 1700 | 256 / 26 | 105 / 25 |

## Task

For each pair, give the position of the centre of the new crater in the **"after"** image, in pixels: `x` to the right and `y` down, with (0, 0) at the centre of the top-left pixel.

A position is correct if it lies within 8 pixels of the reference position. The task is passed only if all 10 positions are correct.

## Output

Write `/workspace/answer.json` with exactly these ten keys. Each value is a list of two numbers `[x, y]`:

```json
{
  "pair_01": [<number>, <number>],
  "pair_02": [<number>, <number>],
  "pair_03": [<number>, <number>],
  "pair_04": [<number>, <number>],
  "pair_05": [<number>, <number>],
  "pair_06": [<number>, <number>],
  "pair_07": [<number>, <number>],
  "pair_08": [<number>, <number>],
  "pair_09": [<number>, <number>],
  "pair_10": [<number>, <number>]
}
```

Replace each `<number>` with a JSON number (integer or decimal). Missing, extra or duplicate keys, or values that are not two finite numbers, score 0.
