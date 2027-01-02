# Receipt audit

## Source and reproduction

Use the two pinned URLs in NOTICE. Download the User_1_User_16 file as
`12.mp4` and the User_16_User_1 file as `49.mp4`. Both are 480 square at
10 fps. The SHA-256 hashes match their Hugging Face LFS records.

```
22e19a97732d70c1990d21ad7a9a1fec549d329ef4dc817ad7840f27c8f7ee9d  12.mp4
1fcd56ff52135f230cec3ddda1eb007e889bfc55275179fc9827cf76322682aa  49.mp4
```

Run `sh prepare.sh public` with FFmpeg, then `python original.py` for
uncut source evidence. The 336 by 160 black view starts at frame 5980.
The 288 by 160 gray view starts at frame 5996. A common sound occurs
about 1.6 seconds later in the gray file. Cross-correlating the first
differences of the mono 16 kHz signals over 20 s starting at gray
580, 610 and 670 s gives black minus gray offsets of -1.603, -1.618
and -1.606 s. Broad searches can lock onto other noises in quiet windows,
including a spurious -32.875 s at gray 640. The bar handoff checks
alignment to about one video frame. Both crops follow the hands with
fixed coordinates to exclude faces. Gray ends before the corrected sheet
is shown. Black continues through the entire recount with separate PCM.
No internal cuts, changes of speed, overlays or added sounds.

## Independent evidence

All times below are seconds from the public start and all frames are
zero-based. The evidence images here are original field crops before
transcoding. In `6615.png` the two adjacent rows for 670 and 920 have
two ticks and one tick respectively. In `6892.png` after the correction
both have two. This second sheet view is held back. The part label in
`6230.png` shows 920 mm and 1/2 on the bar lifted for checking.
The complete recording shows both the carpet and the wrapping during
the exchange. The paper record, physical length label, second person's
microphone and hand trajectory are independent of the reconstruction
script. There is no electronic event log for the release indices.
Folder and narration metadata guided the search only.

## Public reconstruction

1. Gray frame 619 shows the seven size rows. Measure pen lines to the
   right of the printed descriptions, separately from the order quantities.
   In increasing size order from 254 through 2050, the counts are
   1, 0, 1, 2, 1, 1, 0. The reference detects dark stroke peaks with
   local paper subtraction. Shifting each sampled row together by up to
   one pixel, taking radii 0 through 2 and sweeping contrast and prominence
   together from 6 to 16 in steps of 2 recovers all counts in 50 of 54
   settings. Four lose only the weak pen mark in row six. Rows four and
   five are stable throughout.
2. Hear the request at about 70 s, then use the close voice from 74 s.
   It reads 670, 254, 500, 670, 920, 920, 1420. The other speaker
   confirms these calls. The unmarked copy therefore belongs to the
   920 row. The reference gives the exact listening windows and uses
   a transcription, not a speech model.
3. At 10–15 s the black gloves lay one bar and then one more parallel
   to it. The second is helped out of the wrapping by gray. The first
   two form the parallel pair nearest the chair in gray at 18.8–20.3 s.
   Both are already down before any of the three shorter bars in the fan
   has been released. At 20.8–21.8 s the gray hand lifts the nearer
   of this original pair back out. Its label reads 920 in gray at
   23.1–23.5 s. The staying bar is its same-length mate.
4. Check that last inference without relying on perspective length in
   one frame. The angled member of the fan stays to one side. The checked
   rail returns beside its mate. For the four tight parallel rails in
   black at 42.7 s the far ends start at rows 13, 11, 16, 47. At 48 s
   their near ends terminate at 141, 144, 70, 64, skipping the newly
   added long bar to their left. Both images show the same order.
   The first two match at both ends. The third would be a tempting
   substitute if one only considered starts. Run
   `python solution/witness.py environment/assets/black.mp4` from the
   task directory. Over 105 offset, width and intensity choices,
   97 resolve all ends, each separating the long pair's near tips by
   at least 41 pixels from the next two. Eight fail to resolve an end.
   The worker's sweep back across the floor at 74–89 s also places
   the repeated consecutive 920 calls next to the longest member.
5. During the inspection, count the three other bars. At 17–21 s one
   comes from each end of the bundle, followed by a shorter one in the
   black right glove. Compare black 20.0–21.1 with gray 18.8–21.4.
   By gray 25.2 the carpet holds the untouched mate, a pair that overlap
   for much of their lengths with offset ends, and the angled rail.
   The lifted one is still in gray's hands. Gray hands it back at
   26–27 s. It turns in black at 29.1–29.9 and is down by 30.5.
   Thus five distinct arrivals precede this return. The later compact
   piece and long bar bring the carpet total to seven via eight placements.
   Rearranging the fan does not introduce a new arrival. The exact order
   within the middle three has no effect on the answer.

## Checks

These observations and manual checkpoints are specific to this event.
No learned calibration, held-out performance estimate or claim that
muted reconstruction is impossible. The sheet alone favors a different
row if one picks the most marks. The delivered sound supplies the actual
recount. A solver might also exploit the label, physical lengths and
incomplete sheet together. Even granted the length, taking its two
spoken positions finds one correct placement and one spurious one.
Ignoring the return loses one placement. Splitting the first 50 s into
eight equal bins and taking the three largest by PCM RMS, high-pass peak,
or either movie's packet bytes all fail. PCM uses 200000 bytes per bin.
With eight placements, even given the correct length and answer cardinality,
a uniformly selected triple succeeds once in 56 choices. The release
window ends more than two seconds after the long bar is down.
