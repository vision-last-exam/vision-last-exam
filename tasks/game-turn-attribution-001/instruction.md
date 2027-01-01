# Reconstruct hidden states from finger movements

A single player solved a physical 3×3×3 puzzle cube 14 times. The cube logged layer turns. A camera recorded the hands. Each solve has one complete turn log and two partial camera clips. The clips have been shuffled, and the colors of the cube have been masked. Associate the clips with the logs, recover which interval each one covers and in which direction it plays, and reconstruct the three stickers on a specified corner.

## Turn logs

`/workspace/recorder.json` has one key `"logs"` with 14 entries. Number the logs from 1. Each entry is a chronological list of quarter turns, starting scrambled and ending completely solved. When solved, each face has nine stickers matching its center. There are no timestamps or orientation readings.

The centers define a reference frame attached to the cube. The faces are U (up, white), R (right, red), F (front, green), D (down, yellow), L (left, orange), B (back, blue). A face letter means a clockwise quarter turn of that layer viewed directly from outside that face. An apostrophe reverses the turn. Rotating the whole cube in the hands does not change these labels and is not listed as a layer turn. Each quarter turn is logged separately.

## Camera clips

`/workspace/input.mp4` contains 28 consecutive silent clips of 240 frames each. Number them from 1. Clip j starts at zero-based video frame 240 × (j − 1). There are no separators. The log order and clip order were shuffled independently. Each clip can play forward or backward.

The camera exposures are real. A grayscale skin mask retains parts of the moving hands and suppresses the colored cube. It can also remove parts of fingers or retain background patches. Framing and lighting vary. Turns, repeated turns and changes of grip produce characteristic movement patterns, but the player may use different fingers at different times. There are no pre-matched examples.

For a log of n turns let m be n/2 rounded to the nearest integer, with half-integer ties rounded to the even integer. State k means the cube just after the first k logged turns. In chronological order the early interval runs from state 2 to state m − 2. The late interval runs from state m + 2 to state n − 2.

The 240 target progress values per interval are evenly spaced between these indices, including both endpoints. At progress p the nominal camera time is obtained by interpolating the original turn times at index p + 0.5, with the first turn numbered 1. Distinct chronological exposures were selected before the possible clip reversal. The clocks were aligned approximately and some frames can show a turn in progress. Use the exact **nominal state indices** above for the corner question. The encoded 10 fps is a playback rate.

## Answer

Write `/workspace/answer.json` as a UTF-8 JSON object with exactly one key `"states"`. Its value must be a list of 28 rows in **clip order**. Each row is a list of five JSON integers `[log, interval, up, right, front]`.

- `log` is the 1-based index in `"logs"`. Use each log twice, once per interval.
- `interval` is 1 for early or 2 for late, with a negative sign if the clip plays backward.
- Use the nominal state at the **last frame in playback order**. This is m − 2 or n − 2 for forward early or late clips, and 2 or m + 2 for backward early or late clips.
- In that state find the corner slot shared by the U, R and F faces in the cube's fixed reference frame. Give the colors on its U-facing, R-facing and F-facing stickers in that order. Encode white, red, green, yellow, orange and blue as 1, 2, 3, 4, 5 and 6 respectively.

The entire table must match exactly for a score of 1. No extra or duplicate keys. Maximum file size is 65536 bytes.
