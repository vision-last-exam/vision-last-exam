# Registering fingertip load across gestures

## Solvability

Each press appears once in each reel. The thumb is visible from one
side and the ring and little fingers from the other. Register the two
views using the shared index and middle fingers. The pad column constrains
where a contact can be. The change in the surrounding skin and pad as the
finger descends and lifts further constrains which pressure trace belongs
there. Combining these cues recovers all 10 camera pairs and all 50
fingertip records, including the 10 whole-pad activity windows.

**Difficulty limitation.** Corrected column estimates alone yield the
winning pair and both donors even with six mismatched rows. The final
answer therefore does not demonstrate that every correspondence must be
correct or that a detailed temporal model is necessary.

## Independent sensor truth

Use the full 15 Hz [PressureVisionDB release](https://github.com/facebookresearch/PressureVision#downloading-the-models-and-pressurevisiondb-dataset) and the [9010_cray_crane.zip link in the official downloader](https://github.com/facebookresearch/PressureVision/blob/main/recording/downloader.py). The 3 Hz release is unsuitable. Keep the two folders `press_fingers_high_5x_left` and `press_fingers_high_5x_right` under the same source directory. Each needs `camera_0/`, `camera_3/`, `force/` and `metadata.json`. See [NOTICE](../NOTICE) for the data license.

From the task directory, with NumPy, SciPy, Pillow and FFmpeg with libx264 installed, run the following in a fresh output directory.

```bash
python3 authoring/build.py /path/to/source /path/to/rebuilt
diff tests/gt.json /path/to/rebuilt/tests/gt.json
diff environment/assets/pad.json /path/to/rebuilt/environment/assets/pad.json
cmp environment/assets/touch.mp4 /path/to/rebuilt/environment/assets/touch.mp4
```

The script extracts float32 payloads without executing pickle instructions. It keeps **every press** in the two high-load five-finger recordings. The interval boundaries below are zero-based and end-exclusive. No press was removed on the basis of reconstruction or model performance.

| Source hand | Active intervals in source frames | Press numbers in reel A | Press numbers in reel B |
| --- | --- | --- | --- |
| Left | 29–49, 64–87, 101–126, 143–168, 180–202 | 10, 1, 3, 6, 4 | 2, 9, 7, 8, 4 |
| Right | 39–66, 87–112, 140–166, 191–213, 240–263 | 2, 9, 7, 8, 5 | 6, 3, 1, 5, 10 |

The activity gate is 2% of the full recording's peak frame sum, ignoring runs shorter than three frames. In each mean pressure map, four-connected regions above 5% of its maximum and larger than six cells yield exactly five islands. Their order in increasing sensor column is thumb to little on the right hand and the reverse on the left. This order holds in these uncrossed gestures and can be checked against the video. Assign readings above 0.5 raw sensor units to the nearest island centre within 12 cells. Between 99.42% and 99.77% of the raw signal remains in each press.

Each contact has two 30-sample traces. The raw region is the sum of
**all** sensor cells assigned to that centre by nearest distance. The
filtered fingertip trace uses the noise and radius criteria above. Each
sample is rounded to six decimal places. The one retained spatial
coordinate is the mean column weighted by filtered load over the active
interval, rounded to four decimals. The other coordinate and the gesture
and finger labels are absent from the public rows.

The reference is computed from the original groups before shuffling,
using the first and last five active samples of the filtered traces.
The builder checks that the five raw regions reproduce the active frames
obtained from the original full recording. The two signals matter. Using
only the filtered sum to determine timing moves the onset of A3 from
sample 3 to 4 and changes its leading donor from little finger to thumb.
The score compares changes in load fractions. It makes no assumption
about direct physical force transmission between fingers.

The physical coordinates and pinhole model follow the [source plane convention](https://github.com/facebookresearch/PressureVision/blob/main/recording/sequence_reader.py). Camera A is source camera 0 cropped from (700, 180) and B is camera 3 cropped from (530, 200). Both crops are 660 × 680 pixels at native sampling. Each press contributes the same 30 source instants to both reels, starting 15 frames before the integer midpoint of its active interval. The two reels and the packet table are shuffled separately. A fresh build with NumPy 1.26.4, SciPy 1.15.3,
Pillow 12.0.0 and FFmpeg 7.0.2 (libx264, CRF 18) reproduced the silent
movie, public data and reference byte for byte. Decoder and encoder
builds can affect video bytes. Pillow 11.3.0 produced identical JSON and
different video bytes in a separate rebuild.

| File | SHA-256 |
| --- | --- |
| pad.json | `19ba2227b5aa271749be58f0b17ceeea46d2c19bc87983155d5614a90e5a3220` |
| touch.mp4 | `fcae5f5b1a2453dfc57ed4f42dec860b1a3a4e1c476913f09fbc257ceafa46a1` |
| gt.json | `78eca79b7231355dec0e770dfffd432e06ef62f4a8cb972280a9da76761a1b44` |

## Visual measurements

[Review the image landmarks](landmarks.jpg) or regenerate them with the command below. Each numbered tile contains A and B in delivered reel order. The dots and letters show **only the RGB observations**. The two panels within a tile need not correspond. There are no sensor points in the overlay.

```bash
python3 -B authoring/audit.py --preview /tmp/touch-review.jpg
```

The lists in `solution/recover.py` are author-side visual readings of the unmarked centre frames, measured on the original crops before encoding. They are part of the solution only. To reproduce them, use local frame 15, counting from zero. Locate the lower edge where the distal skin meets the surface, taking care to separate the fingertip from its shadow. When the thumb is on the near side, read T, I, M. From the opposite side read I, M, R, L. The two shared fingers bridge both views. The opposite hands reverse the roles of the two cameras.

The solver takes median locations over frames 12 through 18 using local optical flow for stabilization. After unprojecting the marks to the pad, it pairs recordings by minimizing squared discrepancies for the shared index and middle fingers under the complementary-view constraint. Stabilization is optional for pairing. For A blocks 1 through 10, the B blocks are 9, 6, 7, 4, 10, 8, 1, 5, 3, 2. Forbidding each selected edge and minimizing again yields a 383.42 squared sensor-unit gap to the next assignment.

For each visible finger, measure mean absolute RGB difference in a
25 × 25 window about its contact edge relative to the median over frames
12 through 18. Standardize the negative differences over time and sum
the available views. This gives a similarity to settled appearance.
Compare it to whether each candidate trace exceeds 5% of its own peak.
That threshold is a correspondence cue only. The activity gate for
scoring uses the raw whole-pad sum as specified in the instructions.

Minimize squared column error plus 90 times one minus the correlation
with the contact state, subject to a one-to-one assignment within each
hand. A three-cell error costs as much as a correlation loss of 0.10.
The first pass matches 46 of 50 rows. The visible edge and the centre
of pressure have a systematic offset. For each digit in each press,
estimate that offset as the median residual for the same digit in the
other four presses of that hand. Repeat the assignment using these
corrected columns. This step uses the first-pass matches alone.

## Controls and sensitivity

Run `python3 -B authoring/audit.py` with NumPy, SciPy and OpenCV. The audit
uses the original permutations only to count correct assignments. Each
entry shows the number of correctly placed rows out of 50 and the final
binary reward. Only the winning pair and its associated donors are graded.

| Matching evidence | 25 × 25 window | 49 × 49 window |
| --- | --- | --- |
| File order | 0, reward 0 | 0, reward 0 |
| Projected column only | 36, reward 0 | 36, reward 0 |
| Corrected column only | 44, reward 1 | 44, reward 1 |
| Per-finger appearance only | 7, reward 0 | 14, reward 0 |
| Column and appearance before correction | 46, reward 1 | 46, reward 1 |
| Corrected column and continuous force | 48, reward 1 | 50, reward 1 |
| Corrected column and contact state | 50, reward 1 | 50, reward 1 |
| Correct matches with the wrong activity gate | 50, reward 0 | 50, reward 0 |

For fixed corrected columns, the cost gap to the next assignment is
9.048 for the small window and 1.808 for the larger window. Changing
the correlation weight from 90 to 45 or 180 preserves the answer in
both windows, with 48 to 50 identities correct.

As a whole-frame control, use a single appearance trace for all fingers
of a press in camera A. Compare the 165 × 170 image to frame 15 or the
seven-frame median, using mean absolute or root mean square difference.
Without column information, all four variants fail with 2 to 8 matches.
With corrected column information all four pass with 48 matches. These
are variations on one recording, so they do not estimate a population
success rate.

The winning score is 0.13885893 and the runner-up is 0.11239885. The winning directional contributions are 0.03386758 versus 0.02313453 for the next donor in one direction, and 0.05502673 versus 0.02114143 in the other. The two camera permutations are independent of the logger permutation. Even knowing the winning sensor rows, without the movie order a uniform guess of the correct unordered pair succeeds with probability 1/45. Giving the two visible hand groups reduces the unknown positions to five per hand and the winning pair here uses opposite hands, yielding a 1/25 chance with that extra information.
