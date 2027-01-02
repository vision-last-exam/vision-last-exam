A carbon-fibre panel took a single blow. Where should an inspector put a 50 mm diameter circular inspection head so that it covers the point of impact?

You see only the central window of the laser scan. The impact point lies outside that window. Its position changes the waves that return to the centre of the panel.

The square panel is 500 mm by 500 mm and 2 mm thick, with a quasi-isotropic layup. A stiffener runs parallel to the x axis on the back. The panel was tested twice, once before impact (A) and once after (B). The impact itself is absent from both recordings. Each test uses a 10 mm piezoelectric disk near the centre of the back face to launch a five-cycle Hann-windowed burst at 100 kHz. A scanning laser Doppler vibrometer measures out-of-plane velocity on the flat front face. The two surveys share nominal coordinates. Allow for gain changes and a few millimetres of registration error on remounting.

The files A00.png through A13.png and B00.png through B13.png in /workspace contain the two measured wavefields. Each PNG contains 32 consecutive frames, tiled in four rows of eight. Read tiles left to right, then top to bottom, with no gaps. The first frame of each survey is time zero. Samples are 1/1,280,000 second apart. Decode each unsigned 16-bit grayscale sample as (value - 32768) / 256000 metres per second.

Within each 125 by 125 tile, column c and row r represent the position (x, y) = (188 + c, 188 + r) in millimetres. Both indices start at zero. The y coordinate increases down the image. The square panel runs from 0 to 500 on both axes. The source is nominally at (250, 250).

Write /workspace/answer.json as one JSON object containing only the key "centre_mm" with a two-element array [x, y] of finite numbers. Both coordinates must lie in [0, 500]. Boolean values, extra keys and duplicate keys are invalid. Reward is 1 if the Euclidean distance from this centre to the recorded impact point is at most 25 mm, including the boundary, and 0 otherwise.
