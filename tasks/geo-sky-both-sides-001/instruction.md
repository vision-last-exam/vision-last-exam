A camera on a roof photographed the whole sky on 28 different days. On each of those days a satellite photographed the same place from above a few minutes before or after. Work out which satellite picture belongs to which sky photograph.

- `/workspace/sky_01.jpg` to `/workspace/sky_28.jpg` are the sky photographs. The camera lies flat and looks straight up through a fisheye lens that covers the sky down to the horizon. The zenith is at the centre of the circle and north is at the top. All were taken at the same clock time, in the late morning.
- `/workspace/sat_01.jpg` to `/workspace/sat_28.jpg` are the satellite pictures. Each is 24 km x 24 km at 30 m per pixel, with north at the top and east to the right. The camera stands at the centre of every satellite picture.
- The satellite passed 2 to 4 minutes before or after the sky photograph, so the clouds may have drifted by up to a few kilometres and changed a little.
- The numbers in the file names are random. The days are from May to September of several years.

Each sky photograph has exactly one satellite picture, and each satellite picture has exactly one sky photograph.

Write `/workspace/answer.json` in exactly this form:

```json
{
  "matches": {
    "sky_01": "sat_<nn>",
    "...": "...",
    "sky_28": "sat_<nn>"
  }
}
```

Give all 28 sky keys and no others. Use each of the values `sat_01` to `sat_28` exactly once.

Scoring is pass or fail. To pass, all 28 matches must be correct.
