A football replay editor wants two one-second shots followed by a ten-second hold. Find **four disjoint pairs of opponents** who all reverse their left-right order between the same two shots, then return to their original order for the entire hold. Identify the players in both rosters and mark where and when to center the replay on each change of order.

Read `/workspace/part1.mp4` followed immediately by `/workspace/part2.mp4`. They form one continuous view, each with 750 frames at 25 fps and 6500 × 1000 pixels. Number frames 0 through 1499 in presentation order. Block s consists of frames 25s through 25s + 24 inclusive, for integer s from 0 to 59.

In `/workspace/roster.json`, the opening roster is at global frame 235 and the closing roster at global frame 1401. Each has a frame number and a map of IDs to full-body boxes [left, top, width, height] in pixels from the top left. Both show the same ten white (W) and ten blue (B) outfield players. The labels are assigned independently at each end and are unrelated to shirt numbers. Ignore goalkeepers, officials and the ball.

Use the horizontal center of each player's full-body box, left + width/2, in original image pixels increasing to the right. Estimate the whole player through brief occlusions. The reference uses dataset boxes, including interpolated positions. Do not project onto the pitch.

### Select the shots

Average each player's x across the 25 frames of each block. For each pair let d(s) be the white player's mean x **minus** the blue player's mean x in block s. Choose integers 0 ≤ a < b < c ≤ 50 common to all four pairs. Use a and b as the short shots and c through c+9 as the hold. Each pair must satisfy either pattern independently.

- d(a) ≥ 60, d(b) ≤ −60 and d(s) ≥ 60 for **every** block of the hold.
- d(a) ≤ −60, d(b) ≥ 60 and d(s) ≤ −60 for **every** block of the hold.

These inequalities apply to unrounded reference means. There is no per-frame separation requirement. No player can be used twice. Report the signed gaps d(a) and d(b) for each pair.

### Mark the two crossings per pair

At frame t, smooth each player's x by averaging frames t−12 through t+12 inclusive. At the center of block s, frame 25s+12, the smoothed difference (white minus blue) equals d(s).

For the transition from a to b, find the **first** frame after the center of a and up to and including the center of b where the smoothed difference has the same strict sign as d(b). A zero does not count. For b to c use the same rule with d(c) as the target sign. Additional crossings are allowed. For each of these two marks give the global frame number and the midpoint of the two smoothed x values at that frame, even if the players are far apart vertically.

### Submit the edit

Write one UTF-8 JSON object to `/workspace/answer.json` with exactly the fields shown. Replace the placeholders. Supply exactly four rows in any order. Use opening IDs for `white` and `blue`, and closing IDs in white, blue order for `end`. Give the crossings in chronological order, first a to b, then b to c. All numbers must be JSON integers without quotes, decimal points or exponents. Duplicate keys are invalid.

```json
{
  "shots": ["<a>", "<b>", "<c>"],
  "pairs": [
    {"white": "<W ID>", "blue": "<B ID>", "end": ["<closing W ID>", "<closing B ID>"], "gaps": ["<d(a)>", "<d(b)>"], "crossings": [["<frame 1>", "<x 1>"], ["<frame 2>", "<x 2>"]]},
    {"white": "<W ID>", "blue": "<B ID>", "end": ["<closing W ID>", "<closing B ID>"], "gaps": ["<d(a)>", "<d(b)>"], "crossings": [["<frame 1>", "<x 1>"], ["<frame 2>", "<x 2>"]]},
    {"white": "<W ID>", "blue": "<B ID>", "end": ["<closing W ID>", "<closing B ID>"], "gaps": ["<d(a)>", "<d(b)>"], "crossings": [["<frame 1>", "<x 1>"], ["<frame 2>", "<x 2>"]]},
    {"white": "<W ID>", "blue": "<B ID>", "end": ["<closing W ID>", "<closing B ID>"], "gaps": ["<d(a)>", "<d(b)>"], "crossings": [["<frame 1>", "<x 1>"], ["<frame 2>", "<x 2>"]]}
  ]
}
```

You score 1 if the format, player identities, shared shots and all reversal conditions are correct, every reported gap is within **14 pixels**, and each crossing is within **12 frames** and **20 horizontal pixels** of its reference. Each tolerance is inclusive and applied separately against unrounded values. Crossing x is compared to the midpoint at the reference frame. Any qualifying answer is accepted. Otherwise you score 0.
