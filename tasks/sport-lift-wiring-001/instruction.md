# Reconnect the twelve accelerometers

One weightlifter performs five clean and jerks. Twelve accelerometers stayed in place throughout the set. Match the twelve anonymous data columns to the parts of the lifter's body that produced them.

## Recordings

- `/workspace/front.mp4` and `/workspace/side.mp4` show the same uninterrupted set from the front and side. Both are silent, 30 fps, with 1,954 frames each. The lifter's **left** is on the viewer's **right** in the front view. The cameras are approximately synchronized.
- `/workspace/motion.csv` contains columns `accel_1` through `accel_12`, with 6,200 rows of observations at 100 Hz after the header. Each entry represents the magnitude of the three-axis accelerometer reading, which includes gravity at rest. It is a percentile bin from 0 to 99 **within that column**. A high number means a large magnitude for that sensor. Direction and absolute scale are unavailable.
- Each column covers one continuous 62-second stretch of this set in recording order. Its starting sample was chosen independently within the first 3.13 seconds of the source log. The recording system also has timing offsets on the order of a second. The same row in different columns need not represent the same instant. Allow for these offsets when comparing motions.

Each side has one sensor on each of six segments. Moving away from the torso, the sensors sit beyond the shoulder, elbow, wrist, hip, knee and ankle, respectively. For example, the shank sensor is below the knee and the foot sensor is beyond the ankle. Other visible straps and electronics belong to the recording system. Only the twelve specified sensors appear in the file.

One calibration fact is available. In independent recordings with this equipment, the root mean square of the differences between consecutive percentile bins was higher on the shank than on the thigh of the same leg. You may use that ordering here. It says nothing about the order of the feet or the arms.

## Answer

Write a single UTF-8 JSON object to `/workspace/answer.json` with exactly one key, `sensors`. Its value is an array of twelve integer-valued numbers. Give the column IDs for the following segments in order.

| Positions | Side of the lifter | Segment order |
| --- | --- | --- |
| 1–6 | Left | upper arm, forearm, hand, thigh, shank, foot |
| 7–12 | Right | upper arm, forearm, hand, thigh, shank, foot |

```json
{"sensors": [<LU>, <LF>, <LH>, <LT>, <LS>, <LP>, <RU>, <RF>, <RH>, <RT>, <RS>, <RP>]}
```

Replace each placeholder with a number. Use every ID from 1 through 12 exactly once. The score is 1 for the correct mapping and 0 otherwise. Invalid JSON, duplicate or extra keys, strings, booleans and nonfinite numbers are invalid. Do not submit timing estimates.
