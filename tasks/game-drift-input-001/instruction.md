# Recover a driver's steering and trigger balance through a continuous drift

A driver links several bends while the rear of the car is sliding. Steering can reverse before the car stops rotating. The car may also slow down while the throttle is still open. Recover the **displayed inputs** that accompanied the scored video.

Use only the supplied files in `/workspace`. Both silent clips are 768 × 256, 30 frames per second and 600 frames long. Frame numbers are zero-based and restart with each clip. The controller display, clock, score, instruments and player identifiers have been cropped or masked. Fixed black areas are the same in both clips.

- `sample_chain.mp4` is a different interval from the same run. In `demo.json`, `raw` gives a pair per frame, `lt` and `rt` are the displayed left and right trigger levels, and `curve` gives the corresponding six-frame averages for this example.
- `chain.mp4` is the only scored interval. Its inputs are hidden.

## Output

Write a single UTF-8 JSON object to `/workspace/answer.json` with exactly one field, `curve`. This is a list of 92 rows. Each row contains two numbers in the same order as the pairs in `raw`.

1. Horizontal displacement of the left stick, normalized from −1 (fully left) through 0 (centered) to +1 (fully right).
2. Right trigger minus left trigger, `RT − LT`. Each trigger ranges from 0 to 1. Positive means the right trigger dominates. The two triggers can be held at the same time, so a zero difference does not identify a unique pair of trigger levels.

For the reference display, each stick position and each trigger level is rounded to tenths per frame. Subtract the two trigger levels within each frame before averaging. The targets are the means of these displayed values, independent of the delay between controller motion and vehicle response. No time alignment is applied by the grader.

Score the region `[18, 570)` in consecutive groups of six frames. Row `i`, starting at 0, covers frames `18 + 6i` through `23 + 6i` inclusive. The first row covers F18–23 and the last covers F564–569. Observe the remaining frames for context. Each entry must be a JSON number in [−1,1] with at most six decimal places. The file limit is 128 KiB. Missing output, duplicate keys, extra fields, strings, booleans, non-finite values and other malformed submissions earn zero.

## Scoring

For predicted and reference vectors `p` and `g` define agreement as `2 sum(p_i g_i) / sum(p_i² + g_i²)`, or 1 if both vectors are zero. Each of the two columns is evaluated separately.

| Component | Vectors compared | Weight | Minimum |
| --- | --- | ---: | ---: |
| Level | The full two sequences in this column | 0.40 | 0.65 |
| Change | Row i + 2 minus row i, for all valid i | 0.35 | 0.45 |
| Intensity | Differences between pairs of rows with the same recorded direction | 0.25 | 0.45 |

For intensity, use all pairs `i, j` with `j ≥ i + 2` where the reference values have the same nonzero sign, both magnitudes are at least 0.10 and the absolute difference is at least 0.40. Compare `p_i − p_j` with `g_i − g_j` for the same pairs. The component minima apply to the original agreements. Floor each negative component at zero when forming the weighted column score.

Reward is 1 if all six component minima hold and the mean of the two column scores is **at least 0.80** before rounding. Otherwise reward is 0.
