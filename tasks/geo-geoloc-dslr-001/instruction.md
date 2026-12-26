The directory `/workspace/` contains 5 high-resolution, EXIF-stripped outdoor photographs (`photo_1.jpg` through `photo_5.jpg`) captured across 5 distinct geographical regions worldwide, containing zero road signs, text, or iconic built landmarks.

Using only visual geological, botanical, topographical, soil, lighting, and atmospheric cues, determine the camera's geographic coordinates `(lat, lon)` in decimal degrees (WGS84, North/East positive, South/West negative) for all 5 photographs.

- Input images: `/workspace/photo_1.jpg` .. `/workspace/photo_5.jpg`
- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "locations": {
    "photo_1": {"lat": <number>, "lon": <number>},
    "photo_2": {"lat": <number>, "lon": <number>},
    "photo_3": {"lat": <number>, "lon": <number>},
    "photo_4": {"lat": <number>, "lon": <number>},
    "photo_5": {"lat": <number>, "lon": <number>}
  }
}
```

Provide finite numeric WGS84 coordinates with `lat` in `[-90, 90]` and `lon` in `[-180, 180]`. To earn reward `1`, all five predictions must lie within `100.0 km` (inclusive) of ground truth by Haversine distance (`R = 6371.0088 km`); otherwise reward is `0`.
