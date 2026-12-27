Two synthetic 1600 × 1200 images simulate photographs of a mirror-polished chrome sphere resting on a tabletop in a dark studio.

- Input images: `/workspace/mirror_1.png` and `/workspace/mirror_2.png`
- Output file: `/workspace/answer.json`

A curved display screen located behind the camera (outside the camera's direct field of view) displays a six-character code made of uppercase letters A–Z and digits 0–9. The screen itself is never in direct view; it appears only as a compressed reflection on the sphere, near the sphere limb. The code is printed normally left-to-right on the display (not mirrored).

Both photographs were captured with the same ideal pinhole camera:

- image size 1600 × 1200, principal point at pixel `(800, 600)`, focal length `f = 1800` pixels;
- the camera optical axis is aimed exactly at the centre of the sphere;
- the camera centre is `0.300 m` from the sphere centre;
- the sphere is a perfect specular sphere of radius `0.080 m` (its surface obeys mirror reflection: reflected direction `r = d − 2(d·n)n` for incident unit ray `d` and outward unit normal `n`).

The two photographs were taken from two nearby camera azimuths; either photograph can be solved independently. Unwrapping the specular environment map of the sphere restores the display and makes the six-character code readable.

Write a JSON object to `/workspace/answer.json` with exactly one field:

```json
{
  "code": "<six-character code>"
}
```

Scoring is binary: `1` if and only if the submitted string equals the printed six-character code after removing whitespace and converting to uppercase; malformed JSON, extra keys, non-string values, or wrong codes score `0`.