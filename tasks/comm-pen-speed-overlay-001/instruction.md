Eight people each drew the same kind of pattern on a pen tablet, a chain of linked upper and lower loops, in one continuous stroke from left to right. Their finished ink has been laid over one another in `/workspace/sheet.png`. The scale is 12 pixels per millimetre. All ink has the same constant width.

The tablet also logged pen speed. `/workspace/speed.csv` holds eight recordings, `R01` to `R08`, sampled at 100 Hz, in millimetres per second. Each recording is an uninterrupted 12 second excerpt taken from somewhere within the making of one drawing. Every drawing has exactly one recording. The order of the labels carries no information.

For every recording, find the point on the sheet where the pen was at the first sample.

Write one JSON object to `/workspace/answer.json` with exactly the eight keys `R01` to `R08`. Each value is a position `[x, y]` in pixels, measured from the top left corner of the image with x to the right and y downward. The format is shown here with placeholders.

```json
{"R01": ["<x>", "<y>"]}
```

Positions must be finite JSON numbers. To pass, every position must lie within 60 pixels (5 mm) of the recorded pen position.
