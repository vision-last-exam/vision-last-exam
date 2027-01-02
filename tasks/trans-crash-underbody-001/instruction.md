Twenty-seven different cars were each driven straight into the same wall at about 56 km/h. Cameras beside the track and in a glass-covered pit under the track filmed every crash. Work out which underbody belongs to which car.

- `/workspace/car_01.jpg` to `/workspace/car_27.jpg` show the 27 cars from the side at the moment the front bumper reaches the wall. The wall is on the right.
- `/workspace/under_01_front.jpg`, `/workspace/under_01_middle.jpg`, `/workspace/under_01_rear.jpg` and so on up to `under_27` show the 27 underbodies, seen from the pit looking straight up. The front of the car points to the right, and the car's right-hand side is at the top.
  - `front`: the part next to the wall, at the same moment as the side picture.
  - `middle`: the part further back, at the same moment as the side picture.
  - `rear`: taken by the same fixed camera as `middle` but 80 ms later, when the front of the car has been crushed and the rest has moved closer to the wall. It shows parts that lie further back on the car.
- Every pit picture shows the full width of the pit opening from top to bottom, and the pit is equally wide in all of them. How far the `middle` and `rear` pictures reach along the car differs from crash to crash, and the pit cameras were not always aimed at exactly the same place. The thin straight lines across the pictures and the bright round spots are glass joints, cables and lamps of the pit, not parts of the car.
- Grey rectangles cover labels. The numbers in the file names are random.

Each underbody belongs to exactly one car, and each car has exactly one underbody.

Write `/workspace/answer.json` in exactly this form:

```json
{
  "matches": {
    "under_01": "car_<nn>",
    "...": "...",
    "under_27": "car_<nn>"
  }
}
```

Give all 27 underbody keys and no others. Use each of the values `car_01` to `car_27` exactly once.

Scoring is pass or fail. To pass, all 27 matches must be correct.
