## Task

**The first instant of a bursting bubble is missing**

A soap bubble touches a solid surface. The film opens and the rim races up the bubble. The actual start of the rupture is missing from your copy of the high-speed schlieren sequence. Where did it first show up, and how long ago?

## Inputs

`/workspace/before.png` and `/workspace/Rim0.png` through `/workspace/Rim7.png`

`before.png` is one intact view shortly before the event. The gap from that view to the rupture is unknown. `Rim0.png` through `Rim7.png` are eight consecutive exposures from the same fixed camera after the opening has started. The image scale and orientation are unchanged. The frame interval is constant. The image is 352 pixels wide and 432 pixels tall.

## Requirements

Estimate two integers from the visible rim motion and the bubble geometry.

- `x` is the horizontal coordinate of the first visible rupture signal at the bottom of the bubble, measured from the leftmost column at 0. Its allowed range is 0 through 351.
- `age` is the number of original frame intervals from that onset exposure to `Rim0.png`, inclusive of the interval ending at Rim0. An onset in the immediately preceding exposure would give an age of 1. The age is between 1 and 35.

For a reproducible reference, onset in the complete recording is the first exposure after the intact view in which at least 20 pixels in rows 386 through 431 brighten by more than 35 grayscale levels relative to the preceding exposure. The reference x is the median column of those pixels. This defines an observable camera event. It does not require locating a microscopic tear before it became visible.

## Output Format

Use only the supplied images. Write one JSON object to `/workspace/answer.json` with exactly two keys, `x` and `age`, and integer values.

## Scoring

Reward is 1 if both absolute errors are within tolerance, inclusive. The tolerances are 5 pixels in x and 1 frame interval in age. Otherwise reward is 0.
