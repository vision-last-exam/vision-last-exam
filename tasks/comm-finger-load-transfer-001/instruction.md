# Find the strongest reversal of fingertip load

A touch interface recorded ten five-finger presses. Its two cameras stored the gestures in different orders. The pressure logger retained separate fingertip records but lost their gesture and finger labels. Which two presses show the strongest reversal in the way the fingers share load? Identify the leading donor finger in each of those two presses.

## Evidence

- `/workspace/touch.mp4` contains two reels from cameras on opposite sides of the pad, presented side by side at 15 fps. The left panel is camera A and the right is camera B. Each panel is 660 × 680 pixels. Each reel shows **the same ten presses in independently shuffled order**. The panels in a given frame need not show the same press.
- Each reel has 300 frames. Blocks of 30 consecutive frames each contain one press, with no time warping. Two blocks that depict the same press show the same 30 instants in the same order. Number the presses **1 through 10 in camera A order**. The participant uses each hand for five presses. The fingers never cross, but a finger can be hidden by the hand in one view.
- `/workspace/pad.json` contains 50 independently shuffled `contacts` rows of the form `[hand, u, region, fingertip]`. Every press has exactly one record per finger. Use every row once. The hand is the participant's anatomical `left` or `right` hand. The scalar `u` is the pressure-weighted column coordinate of that fingertip over the active interval. The other pad coordinate is unavailable.
- The arrays `region` and `fingertip` each contain 30 simultaneous load readings in common units at 15 Hz. Sample 0 aligns with frame 0 of each matching camera block, and likewise through sample 29. There is no unknown lag, reversal or time warp within a block.
- `region` sums every raw sensor reading in the area closest to that contact. The five regions of a press partition the entire pad, so their sum is the raw **whole-pad** signal. `fingertip` includes only readings above the noise floor within 12 sensor units of that finger's contact centre and inside its own region.

## Active interval and loads

1. For every press, sum its five **region** traces sample by sample. Separately for each hand, find the maximum of that whole-pad signal over all 30 samples of all five presses made by that hand.
2. For a given press, the active interval is the contiguous run of samples where the whole-pad signal is **strictly greater than 2%** of that hand's maximum. Each press has one such run. All five fingers of a press share that interval.
3. For each finger, sum its **fingertip** trace over the first five active samples for its early load and over the last five active samples for its late load. Use the raw regions only to determine timing. The filtered fingertip traces can give different interval boundaries.

## Calibration

The active pad spans 185 × 105 sensor units, or 235 × 135 mm. The pad origin `(u,v) = (0,0)` is at world coordinates `(149,-1,16)` mm. Increasing `u` runs along world +Z for 235 mm and increasing `v` runs along world −X for 135 mm. The surface lies at Y = −1 mm.

The two `cameras` entries in `pad.json` are in A, B order. Each `world_to_camera_mm` is a homogeneous transform acting on column vectors in millimetres, with positive camera depth along +Z. The supplied pinhole intrinsics are for the original images. Use the pinhole model without distortion, then subtract `crop_origin_px` to get panel-local coordinates. Pixel x increases rightward and y downward from the panel's top left. Calibration is approximate. The calibration can help you register the camera views. The pressure centre is underneath the finger pad, offset from the visible nail and silhouette.

## Comparing two presses

For each finger, its early share is its early load divided by the total early load of that press. Compute its late share with the corresponding late total. Let `d[p,f]` be **late share minus early share** for finger `f` in press `p`. Compare anatomical fingers across hands, so a left index and a right index both count as index.

For two different presses `p` and `q`, count the share a finger loses in `p` that it gains back in `q`, up to the smaller of the two changes.

```text
donation(p, q, f) = max(0, min(-d[p,f], d[q,f]))
reversal(p, q) = sum over all five fingers f of
                 (donation(p, q, f) + donation(q, p, f))
```

Find the unordered pair with the highest reversal among all 45 pairs. For that pair, the donor for `p` is the finger maximizing `donation(p, q, f)`. For `q`, maximize `donation(q, p, f)`. Both maxima are positive. The pair and both donors are unique. Use the supplied load values without intermediate rounding.

## Answer

Write one JSON object to `/workspace/answer.json` with only the key `reversal`. Its value must be a list of two `[press_number, donor]` pairs, in either order. Use distinct camera A press numbers from 1 to 10 as integers and uppercase `T` for thumb, `I` for index, `M` for middle, `R` for ring and `L` for little finger.

The following illustrates the structure with out-of-range placeholders.

```json
{"reversal":[[98,"X"],[99,"Y"]]}
```

The reward is 1 if both press numbers and their associated donors are correct and 0 otherwise. Missing, malformed or duplicate-key JSON scores 0.
