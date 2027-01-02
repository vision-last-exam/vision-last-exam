A rover drove across the surface of Mars and stopped 12 times. `/workspace/map.png` is a picture of the area taken from orbit before the rover arrived. Find each stop on the map.

- The map is 2000 x 2000 pixels. One pixel is 0.25 m, so the map is 500 m on each side. North is up and east is to the right.
- `/workspace/stop_01.png` to `/workspace/stop_12.png` are panoramas, one per stop, taken by a camera on the rover's mast about 1.9 m above the ground. They are in random order.
- Each panorama is level and covers the full circle of compass directions. It is 3600 pixels wide at 10 pixels per degree. The left edge looks due north, and the direction turns clockwise through east, south and west from left to right. The top row is 12 degrees above the horizontal and the bottom row is 50 degrees below it, also at 10 pixels per degree.
- The panoramas are joined from several frames, so brightness steps between frames mean nothing. Black areas were not photographed. Parts of the rover itself are in view, and so are wheel tracks, which are newer than the map.

Write `/workspace/answer.json` in exactly this form. Give the map position directly below the camera at each stop, as `[x, y]` in map pixels, with x counted from the left edge and y from the top edge.

```json
{
  "stops": {
    "stop_01": [<x>, <y>],
    "...": ["...", "..."],
    "stop_12": [<x>, <y>]
  }
}
```

Give all twelve stop keys and no others. Each value is a list of two finite numbers.

Scoring is pass or fail. To pass, every stop must be within 40 pixels (10 m, inclusive, straight-line distance) of its surveyed position.
