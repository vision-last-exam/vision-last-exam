You are given six photographs, `image_1.png` to `image_6.png`, taken by one fixed outdoor camera on a single day.

- Input images: `/workspace/image_1.png` ... `/workspace/image_6.png`
- Output file: `/workspace/answer.json`

The images are in chronological order and were taken exactly 30 minutes apart. The place, date and time are not given.

Determine when and where the pictures were taken:

1. `month`: the calendar month, as an integer from 1 to 12.
2. `solar_time`: the local apparent solar time at which **`image_1.png`** was taken, as `"HH:MM"` (24-hour). In local apparent solar time the sun crosses the local meridian at exactly 12:00. Do not give time-zone clock time or daylight saving time.
3. `continent`: one of `"Africa"`, `"Antarctica"`, `"Asia"`, `"Europe"`, `"North America"`, `"Oceania"`, `"South America"`.
4. `country`: the common English name of the country.
5. `latitude` and `longitude`: the camera position in decimal degrees (north and east positive), as numbers.

Write a JSON object to `/workspace/answer.json` with exactly this structure (the values below only illustrate the format):

```json
{
  "month": 1,
  "solar_time": "12:00",
  "continent": "Oceania",
  "country": "Fiji",
  "latitude": 0.0,
  "longitude": 0.0
}
```

The answer passes only if every field is correct: month, continent and country must be exactly right, the solar time must be within ±60 minutes (inclusive), and latitude and longitude must each be within ±2 degrees (inclusive).
