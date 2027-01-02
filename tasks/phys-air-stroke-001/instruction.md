What path did the ultrasound beam trace across a hand?

A moving focus drew a zigzag in midair against a participant's palm. You have two measurements of the skin's response. The beam is invisible. In each run its centre line advances at constant speed along the hand, while the focus sweeps back and forth at constant transverse speed between turns. There are at least two complete transverse cycles per hand length in each run. Both runs have the same transverse repetition frequency (one full out-and-back cycle per period). Infer the two signed longitudinal speeds in m/s and that common frequency in Hz. A pass towards the fingertip has positive speed.

In /workspace, A0.png through A4.png and B0.png through B4.png are chronological sheets for runs A and B. Each has 12 rows of 15 frames in reading order, left to right then top to bottom. One frame is 151 pixels high by 230 wide. Frames are spaced 0.2 ms apart. Each 16-bit grayscale frame is a map of normal skin velocity measured by a scanning laser and averaged across two repetitions. A value of zero indicates no measuring point. At a measuring point subtract 32768 and read the result in micrometres per second. These are measurements of tissue motion, including propagating waves.

The hand surface is projected onto its best-fit plane with a 1 mm pixel pitch. Columns increase towards the fingertip. The scan axis need not coincide with a row. Time offsets relative to the traversal can differ.

Write /workspace/answer.json with exactly the keys "A", "B" and "hz", each a finite number. Use valid JSON with unique keys and no extra fields. Reward is 1 if both signed speeds have absolute errors at most 0.5 m/s and the common frequency has absolute error at most 6.5 Hz. Otherwise reward is 0.
