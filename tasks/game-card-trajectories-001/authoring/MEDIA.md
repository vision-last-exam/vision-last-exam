# Media audit for the 896 by 504 release

Run `python authoring/media.py "$work/sources" > "$work/media-results.json"`
from the task root after fetching the eight original archive members.
The script checks each original SHA-256 and records the digest of each
delivered MP4. All indices below are zero-based.

## Coverage and timestamps

The eight files total 29,955,429 bytes. Each decoded to exactly 570 frames
of H.264 YUV420p at 896 by 504, a single video stream with no audio,
subtitles or data tracks. Presentation time starts at zero and advances
by 1/30 second for 19 seconds. The only reported tags were the standard
MP4 brands and generic handler fields. Creation and modification times
were zero in the movie, track and media headers. The FFmpeg user-data box
contained an empty item list. There were no decoded frame side data or
SEI units in the video packets.

For each file the script verifies that the signed block list is a
permutation, its directions match all nine indices in each block, and
offsets are constant within each block. It also checks that the prefix
and suffix retain their original order and centered crops. The 4,560
displayed frames cover all 3,943 source indices in the selected cuts.
The 617 extra samples are repetitions in the fixed prefixes. Some
movement is visible there, including the start of the wash in D and E.
The 152 shuffled blocks contain 1,368 samples, with 81 blocks reversed.
Restoring the chronological order gives adjacent native source samples
from the last prefix frame to the end, including the fixed suffix.

## Fidelity measurements

The reference for displayed frame k is the original at
`timeline[rearrangement[k]]`, after the fixed field-of-view crop and
resize to 960 by 540. The audit independently slices Y, U and V at the
actual **displayed block's** even offset. The comparison measures loss
in the final encode. It does not quantify information lost in the initial
resize or outside the retained field of view. Each PSNR in dB uses a peak
of 255 and a mean squared error pooled over the indicated samples.
The JSON includes U and V measurements and the worst locations as
[display frame, source frame, optional marker index].

| Clip | Full Y | Block Y | Worst frame | Worst marker | Worst critical marker | Strong edges retained |
|---|---:|---:|---:|---:|---:|---:|
| A | 44.98 | 44.91 | 40.19 | 33.58 | n/a | n/a |
| B | 40.42 | 39.35 | 37.00 | 32.31 | n/a | n/a |
| C | 43.32 | 42.58 | 38.61 | 35.02 | 35.02 | 98.73% |
| D | 46.59 | 46.69 | 41.70 | 33.59 | n/a | n/a |
| E | 41.61 | 41.07 | 37.15 | 32.30 | 32.30 | 98.10% |
| F | 39.46 | 38.18 | 36.25 | 30.38 | 30.83 | 93.12% |
| G | 35.02 | 32.95 | 30.19 | 24.57 | 25.19 | 75.68% |
| H | 36.99 | 36.77 | 32.97 | 29.34 | n/a | n/a |

All 1,652 sampled 48 by 48 marker windows fit inside the delivered crop.
The count includes the repeated prefix samples of E at source frames 484
and 488. The 303 critical windows cover centers within 48 displayed pixels
of another center and all marked centers at source frames 590-660 of 7311
and 508-565 of 9075. A strong edge has an absolute horizontal or vertical
neighbor difference of at least 24 in the reference Y plane. Retention
counts same-sign differences of at least half that magnitude in windows
up to 160 by 96 around critical centers. The windows overlap and can
include fingers or table edges. The statistic cannot establish identity.

## Inspection notes and limitations

G crosses the 26 dB local review threshold at display frame 551
(source 423, second marker) and in a critical window at 497 (source
288, second marker). The lowest whole-frame result is at G524
(source 307). The 30 dB frame and 26 dB patch levels are diagnostic
flags only. A side-by-side inspection of those three views against the
resized originals shows softened wood grain and fine back patterns.
Exposed corners, finger contacts and shadows are still visible. In G497
the rear member of the central pair is largely hidden in both views.
Its motion must be checked in the neighboring source samples.

For opening-display review, the table gives one delivered frame per
opening slot from left to right. A and D have upper corners close to
the image boundary, with the opposite index visible. In G, glare affects
the white card stock. The pips remain distinguishable. These are viewing
aids for the author and reviewer.

| Clip | Opening display frames |
|---|---|
| A | 83, 200, 301, 404 |
| B | 390, 296, 182, 65 |
| C | 365, 295, 226, 133 |
| D | 80, 180, 271, 361 |
| E | 339, 280, 193, 105 |
| F | 277, 203, 130, 81 |
| G | 312, 256, 186, 116 |
| H | 312, 242, 151, 59 |
