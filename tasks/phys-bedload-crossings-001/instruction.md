# Passing in projection

Twelve large transparent beads pass through a narrow channel of moving water and smaller grains. Other large beads are also present. The same bead can pass in front of a neighbour, fall behind, then catch up again. **Which two labelled beads spend the longest single uninterrupted run in deep projected overlap, and where along the channel is that encounter centred?**

- `/workspace/reach.mp4` shows 341 consecutive silent camera frames in slow motion. The current runs from right to left. No frame is repeated or removed.
- `/workspace/gates.csv` identifies each labelled bead six times along the channel. Each row gives one ID followed by six triples of frame number and approximate centre (x, y), from entry through four interior checkpoints to exit. The four interior measurements were taken nearest to x = 816, 612, 408 and 204 respectively, rounded to the nearest pixel. Frames start at 0. Pixel (0, 0) is the centre of the top left pixel. x increases right and y down. Each bead's six observations refer to the same physical bead. Its scored transit includes both gate frames.
- The bead centres are the centres of their outer circular rims in the **image plane**. A pair is in deep overlap if the Euclidean distance between centres is at most 10 pixels, about one large bead radius. This need not mean physical contact. Only consider frames in both transits. Greater separation breaks a run. Compare the longest individual runs, without summing separate encounters. The winning pair is unique.

An optical detail may help. The dark outer rim of one bead often survives inside the image of a second one. A single strong circular response can hide a weaker, displaced rim. Look for residual arcs after accounting for the dominant rim, and check whether both paths can be continued smoothly through all their own checkpoints. Unlabelled beads also produce rims. A useful way to test a proposed pair of paths is to compare the changes in the velocity of each bead from one frame to the next. Two rim responses can temporarily collapse into one peak during a real overlap.

For that single encounter, average the two centres’ x coordinates in each frame, then take the arithmetic mean over every frame in the run. This locates the overlap along the channel. A later encounter between the same beads may occur elsewhere. The longest run is unique.

Write a UTF-8 JSON object with exactly two keys to `/workspace/answer.json`.

- `pair` is the two distinct uppercase letters of the winning pair in alphabetical order with no separator.
- `x` is the mean horizontal position in pixels, as a finite JSON number. The archived mean is rounded to the nearest 0.001 pixel before grading. Absolute error up to and including 20 pixels (one large bead diameter) is accepted.

An exact pair and a location within tolerance together score 1. Every other answer scores 0, including a missing or invalid file, duplicate or extra keys, a byte order mark, trailing non-whitespace or more than 4096 bytes. Omit times and durations.
