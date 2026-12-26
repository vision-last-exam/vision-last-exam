# Synchronize two views of a rotating book

Two fixed cameras recorded a person turning the same book. Camera A produced
`/workspace/A1.mp4`, `/workspace/A2.mp4` and `/workspace/A3.mp4`.
Camera B produced `/workspace/B1.mp4`, `/workspace/B2.mp4` and `/workspace/B3.mp4`.

Exactly one of the nine cross-camera pairs shows the **same ten capture
instants**. Find that pair. Compare the frames in order, starting with the
first frame of each clip. There is no time offset, reversal or speed change.
All clips are silent, 448 × 360 pixels and sampled at 10 fps. Similar motion
can recur at different times.

Use the six clips and `/workspace/cameras.json` only. Its keys `A` and `B`
give 3 × 4 projection matrices in a shared world coordinate system. For a
point in metres, multiply the column (X, Y, Z, 1) by the corresponding
matrix to get (U, V, W). A point in front of the camera has W > 0 and
projects to (U/W, V/W). Pixel (0, 0) is the centre of the top-left pixel.
Coordinates increase rightwards and downwards. The matrices include the
fixed crops. Use the supplied pinhole approximation without further
distortion correction.

Write one regular file `/workspace/answer.json` containing a UTF-8 JSON
object of at most 4096 bytes. It must have exactly one key, `match`, whose
value is the string `Ai+Bj` with each index replaced by a digit from 1 to 3.
Use uppercase letters, A first, and no spaces within the string. Duplicate
keys are invalid. The reward is 1 for the correct pair and 0 otherwise.
