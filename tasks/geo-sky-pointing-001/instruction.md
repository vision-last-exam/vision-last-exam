# Where was the camera pointing?

The eight photographs `/workspace/sky_1.png` to `/workspace/sky_8.png` show the night sky. One camera took them from one place on the ground, within a few minutes. Between photographs, a motorised mount turned the camera to a new direction. The file numbers are random.

For each photograph, find the direction the mount was set to: its elevation above the horizon and its azimuth.

## What is known

- The images are 1024 × 768 pixels, 8-bit grayscale. The lens and focus did not change. The focal length is not given. The pixels are square, the optical axis is close to the image centre and lens distortion is small. The images are not mirrored.
- The camera was always upright: the top edge of every image points towards the zenith, and the horizontal image axis is parallel to the horizon. The mount held this to within about 1.5°.
- `/workspace/stars.csv` lists the stars down to magnitude 6.5 over the whole sky: right ascension and declination in degrees (J2000) and visual magnitude.
- The place, the date and the time are not given.
- North means the direction of the north celestial pole along the horizon. You can neglect precession since J2000, proper motion, atmospheric refraction and the turning of the sky between the photographs.

## Output

Write `/workspace/answer.json`:

```json
{
  "photos": {
    "sky_1": {"elevation_deg": <number>, "azimuth_deg": <number>},
    "sky_2": {"elevation_deg": <number>, "azimuth_deg": <number>}
  }
}
```

- `photos` must have exactly the eight keys `sky_1` to `sky_8`. The example shows only two.
- `elevation_deg` is the angle of the image centre above the horizon, from 0 (horizon) to 90 (zenith).
- `azimuth_deg` is the compass direction of the image centre, from 0 up to but not including 360, measured from north through east. North is 0, east is 90.
- Use finite JSON numbers. Extra, missing or repeated keys make the answer invalid.

## Scoring

The reference is the elevation and azimuth recorded for the mount. The reward is 1 if, for all eight photographs, the elevation is within 3.0° of the reference and the azimuth is within 3.0° of the reference (the shorter way round the circle). Otherwise it is 0.
