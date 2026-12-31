# Two views of one move

## Revision 1.1.0

Version 1.0.0 left room for disagreement over very short whirs and overlapping knocks. Version 1.1.0 publishes the exact sustained-sound definition already implemented by the original reference function whirs(). All four input files, the reference implementation, ground truth, tests and binary grading remain byte-identical. No parameters were refitted. The measurement establishes sustained sound intervals in the supplied recording. Neither camera measures physical trigger presses.

The CC BY 4.0 source and credits are in NOTICE. See rebuild.sh for acquisition, SHA-256 checks and exact processing (FFmpeg 8.0.1 here). Both original recordings are 480×480, 10 fps. The release contains two continuous excerpts. Each retains its own camera's audio, with no gain adjustment. The native recording level is low. Increase playback volume or inspect the spectrogram. The cuts exclude transit, setup and unrelated work. Fixed crops keep the workspace in view without faces. Total duration in task.toml is the sum of the two phases.

The helper's camera (d85) supplies frames 962 through 1706 for disassembly. The operator's camera (d25) supplies frames 6747 through 7124 for powered tightening. Frames below start at zero within the respective excerpts. The other camera supplies a separate witness for each phase and is omitted from that phase's input. Both witnesses were available during design. They are corroboration, not an unseen test set. No labels from an action recognition model or independent tool telemetry were used.

## Recover the holes

Trace the small white sticker on the wood just outside an edge of the black plate. Its text is immaterial. A head turn moves it, but neither wearer turns the top over during either clip. Traverse the perimeter clockwise from the corner just before the sticker. This resolves the four rotational choices, and following the same face of the top preserves handedness. The letter order around that perimeter is A B D E H G F C.

|Manual frame|Observation|Check on original d25, frame|
|---|---|---|
|8|Corner immediately before the sticker|969|
|118|Middle beside the sticker|1062|
|207|Hand covers the preceding edge midpoint. See its bright head at 118 and its change after the hand departs at 247.|1135|
|314|Top corner at the other end of the sticker edge|1223|
|388|Tip just right of the pole. Compare 348 and 425, with the rightmost corner head still bright.|1313|
|457|Lower corner, across the plate from the top corner. The approach at 448 shows contact.|1420|
|544|Green tool at the midpoint up and right of that corner. The corner farther right still has its head at 631.|1483|
|687|Far right corner, followed by taking away the final screw|1619|

Those original d25 checks are representative close-ups from each action, not timestamps for the exact same frame. For example, d25 frame 1313 shows the fifth screw on the side adjacent to the sticker edge, clarifying what the pole partly hides. The seventh and eighth are in an important order. At manual frame 544 the bit is on a side and the bright corner is untouched. The shaft reaches the corner only in the next operation.

The second camera initially sees the sticker on the right behind the pole. Confirm its edge at frames 140 and 293. Track the plate edges past the pole. At 258 the worker engages the midpoint right by the sticker. The bit subsequently disappears behind the pole before reappearing near the upper corner at 281–293. The two contacts are distinct.

The reference uses approximate visual checkpoints with four ordered corners and a tip coordinate for each operation. Compare the tip to the corners and their pairwise edge midpoints. The narrowest nearest-versus-runner-up margin is over 22 pixels. Thus even displacements of 5 pixels in any direction on each point cannot flip the assignment, by the triangle inequality. This is a consistency check on the readings, not a statistical guarantee. The visual readings are manual inputs to the method. No claim of automatic landmark detection is intended.

## Measure the sustained sounds

|Tighten frame|Position from manual clip|Measured run starts in seconds|
|---|---|---|
|37|H|3.68, 4.34, 5.62, 6.24|
|101|E|9.66, 10.04, 10.88|
|140|D|13.84|
|175|G|16.92, 17.44|
|225|F|22.60|
|258|B|27.26|
|293|A|31.44|
|341|C|34.98, 35.54|

The published measurement yields 15 runs. The extra sound from 10.48 to 10.56 s lasts only four blocks after closing, so it does not enter the count. At the final hole the runs at 34.98–35.40 s and 35.54–36.06 s are separated by seven blocks even though the operator hardly shifts the tool. For a contrary case, the knocks around 31.7 s lie within one continuous broadband whir. The low thump at 14.44 s could be mistaken for a second run at D. The closed interval from 14.40 to 14.46 s spans just three blocks, below the required seven. The following energy comparison illustrates the acoustic difference and has no role in the rule. In 120 ms Hann windows the power above 2 kHz relative to that below 1 kHz falls from +2.89 dB at 13.95 s to −23.65 dB at 14.44 s. The latter event has five times the waveform RMS, but is a short bass impact with no sustained motor band. Compare the two clear whirs at 17.05 and 17.51 s, both above +5 dB.

On the originals, 20 s waveform correlations at 660 and 690 s put d85 later than d25 by 0.3120 and 0.311875 s. To check independently, run the sound() function from rebuild.sh with d85, 675.012, 712.812 and a new output name. Applying whirs() to this second microphone gives the same 15 sustained runs, with onset discrepancies of at most 20 ms. Original d85 frames 6785, 6836, 6921 and 7084 confirm the four repeat positions. At the third visit the pole obstructs d85, while d25 clearly shows the tool on the corner. Physical trigger movement and exact screw torque cannot be inferred. The scored definition uses only the supplied microphone for the powered phase.

## Limits and controls

Run authoring/audit.py from the repository with the image's Python packages. The guided solution uses the median FFT amplitude over 2250 through 6200 Hz, 20 ms windows, and a conservative run-length filter. An initial level of 4 in raw spectral units calibrated on a different desk (User_2_User_14_411_2310_1) found only four runs, all at different holes. The released measurement uses the reference settings from before the revision, calibrated for this recording. Only the exact instruction settings count for scoring. The parameter sweep describes sensitivity to alternative definitions. Of 54 nearby settings 51 yield the same answer. Three settings at the lowest tested level and longest gap fill merge the final pair.

Using the true audio categories with forward or reverse removal order recovers one or three members of the set respectively, both in an incorrect sequence. Selecting the four longest visual visit windows recovers two. A quarter-turn error in the correspondence also recovers only two members. Empty metadata-only output fails. The MP4s have no sound tracks, WAVs are fixed-rate PCM, and there are no auxiliary labels. Even if the number of repeats were known, uniform guessing among ordered selections of four distinct holes has probability 1/1680. This is a nominal combinatorial baseline, not a model success prediction.
