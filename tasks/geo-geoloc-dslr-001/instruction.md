## Task

Using only visual geological, botanical, topographical, soil, lighting, and atmospheric cues, determine the camera's geographic coordinates `(lat, lon)` in decimal degrees (WGS84, North/East positive, South/West negative) for all 5 photographs.

## Inputs

The directory `/workspace/` contains 5 high-resolution, EXIF-stripped outdoor photographs (`photo_1.jpg` through `photo_5.jpg`) captured across 5 distinct geographical regions worldwide, containing zero road signs, text, or iconic built landmarks.

- Input images: `/workspace/photo_1.jpg` .. `/workspace/photo_5.jpg`

## Requirements

Report one location per photograph.

## Output Format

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

## Scoring

The verifier assigns a binary reward of `0` or `1`.
