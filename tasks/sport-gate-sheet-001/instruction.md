# Eight laps, seven gates

Use `/workspace/race.mp4` to restore the lap and gate order of the 8 × 7 table stored in `/workspace/sheet.csv`. Each cell contains a short gyroscope recording from one gate passage. Match these recordings to the motion in the video to identify which table row belongs to each lap and which table column belongs to each gate. In `/workspace/answer.json`, submit only the eight row IDs in chronological lap order and the seven column IDs in gate order.

## The run

- `/workspace/race.mp4` contains the entire flight in capture order. Each lap starts at gate 1, the high single opening, and continues through gates 2 to 7 in order. The side-by-side pair and the vertically stacked pair each count as two distinct gates. The ninth passage through gate 1 ends the run and has no entry in the record.
- `/workspace/sheet.csv` has 57 lines and 33 CSV columns. Line 1 is the header. Each of lines 2–57 records **one cell** of the 8 × 7 table. CSV column 1 (`row`) gives the table row ID. The file contains eight blocks of seven records, one block for each row ID from 1 to 8. Each block represents one lap. CSV column 2 (`column`) gives the table column ID, running from 1 to 7 within each block. The same column ID denotes the same gate across all eight laps. The lap and gate labels were shuffled independently, once for the entire table. CSV columns 3–33 contain 31 consecutive gyroscope samples for that passage.
- `/workspace/course.json` gives the surveyed gates in racing order, in metres in a right-handed frame with +Z up. Each `rim` lists the four corners of the opening in cyclic order. The surveyed corners can deviate slightly from a plane.

## How the trace was measured

An external motion-capture system tracked a fixed point on the airframe, the body origin. A passage occurs when that point crosses the plane through `center` with normal `forward` inside the opening, in the direction of the normal. The passage time was interpolated linearly between position samples. The centre of each trace is 20 ms after this timestamp on the sensor clock to compensate for the approximate gyro lag. It corresponds approximately to the passage in the video.

In CSV columns 3–33, each header is the time offset in milliseconds from the trace centre. The offsets run from `-150` to `150` in steps of 10. Column 3 is 150 ms before the centre, column 18 (`0`) is at the centre and column 33 is 150 ms after it. Each data value is the filtered angular velocity about the drone’s **body up axis**, in milliradians per second, positive by the right-hand rule. This axis tilts with the drone. The complete gyro signal was linearly resampled at 500 Hz starting at its first timestamp and filtered with a 20–40 Hz Butterworth bandpass (`scipy.signal.butter(4, [20, 40], btype="bandpass", fs=500, output="sos")` followed by `sosfiltfilt` with default settings). The filtered values were linearly interpolated at the listed offsets and rounded to the nearest integer, with ties to even.

The video plays at a nominal 120 fps. Actual frame intervals vary slightly. The `camera` entry gives an approximate OpenCV fisheye calibration in pixels for the 640 × 480 frames and the lens position relative to the tracked point in body axes (forward, left, up). At the nominal mount, camera right is body right and the optical axis tilts upward by `tilt_up_deg` from body forward. Apply `mount_correction_rotvec_rad` as an additional right-handed rotation in body axes. The estimated exposure time of image row *y* relative to the frame centre is `readout_frames` × (*y* / 480 − 0.5) in frame periods, with *y* increasing downward.

## Answer

Write a single UTF-8 JSON object to `/workspace/answer.json` with the following exact schema.

```json
{
  "rows": [r1, r2, r3, r4, r5, r6, r7, r8],
  "columns": [c1, c2, c3, c4, c5, c6, c7]
}
```

- `rows` must be a permutation of the integers `1` through `8`. The entry at position *i* is the sheet row ID for lap *i*, from the first lap to the eighth.
- `columns` must be a permutation of the integers `1` through `7`. The entry at position *j* is the sheet column ID for gate *j*, from gate 1 to gate 7.
- Positions are one-based. Replace each placeholder with a JSON integer. Strings, booleans, decimal or exponent forms, nonstandard constants, duplicate keys and extra keys are invalid.

The score is 1 only if both permutations are exactly correct. Missing, invalid or incorrect answers score 0.
