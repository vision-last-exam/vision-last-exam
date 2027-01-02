# Which holes got more than one whir?

Two workers take a round table apart and put it back together in another room. **Which holes have at least two sustained motor sounds, in the order the electric driver worked on them?**

Use the two clips in `/workspace/`. Each MP4 runs at 10 frames per second and has a matching WAV starting at the same instant.

* In `loosen.mp4`, seen by the helper, name the eight holes A through H in the order the worker unscrews them with the hand screwdriver. The labels stay with the holes in the wooden top, regardless of which screw goes back in.
* In `tighten.mp4`, seen by the worker with the tool, the screws are back in place. Assign each sustained sound in `tighten.wav` to the hole the driver is working on at the sound's midpoint.

**Sound measurement.** From sample zero, split the 16 kHz mono WAV into consecutive nonoverlapping 320-sample blocks (20 ms), dropping any incomplete final block. Use raw signed 16-bit PCM values converted to float64 without rescaling. For each block `x`, compute `s = abs(np.fft.rfft(x * np.hanning(320))) / 160`. Mark the block if `np.median(s[45:125]) > 0.6` (2250–6200 Hz inclusive). Apply `scipy.ndimage.binary_closing` once to the full Boolean sequence with `structure=np.ones(3, dtype=bool)` and default zero borders. Count each maximal run of at least seven consecutive true blocks as one sustained sound. For a run from block `i` inclusive to `j` exclusive, numbered from zero, use midpoint `(i+j)/100` seconds. This measures sustained sounds detectable in the recording. It cannot establish every physical trigger press.

Write `/workspace/answer.json` as a JSON object with exactly one key, `holes`. Use an array of distinct uppercase single-letter strings from A through H. Only the exact ordered list scores 1. Malformed answers, duplicate keys, missing or extra entries score 0.
