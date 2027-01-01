# Audit of five pouch transfers

## What is being tested

The object changes shape in the jaws. A fold, the partly covered print and the angle of the seam give evidence that persists across the missing exposures. Within a transfer, a small buckle can sound louder than an entire lift. The critical measurements are the short deformation events and their position on a separate microphone clock.

This is D04 Industrial Engineering, I. Micro-Perception. In `ind-av-lathe-sync-001` and `art-av-tapdance-sync-001` a complete clip has one coextensive sound. Here each record must explain three separately indexed views of a turning object and two unknown time origins. Both errors in identity and errors in time matter.

## Solvability Reason

Compare the last half-second of each pickup with the flight and first 21 frames of each placement using the folded left wing, the purple print by the jaw, and the bend in the yellow back seal. For each candidate chain, align the short fold and recoil events with the microphone envelope while allowing a 4.6–5.4 s separation between the two clip starts. The five one-use records and the quieter secondary contacts break ties between similar loud collapses, with the clearest check in D4 at frames 12, 27 and 39. A frame spans 33.33 ms and the largest departure from the nominal clock is under 1.7 ms, so 70 ms covers two frame periods plus that drift.

## How to check the visual links

The five rows below are in pickup order. Each shows P frame 57, F frames 5 and 17, and D frames 4 and 20 from the supplied MP4. Each view is a fixed crop for its entire duration, with a small independent change of origin between clips. These are frame indices local to each clip.

![Fold and jaw comparisons over both missing intervals](folds.jpg)

| Pickup | Flight | Placement | Check on the held pouch |
| --- | --- | --- | --- |
| P1 | F3 | D3 | The orange graphic has very little purple exposed beside the jaw. Check the kink in the gold seal and the broad white wing below the barcode. |
| P2 | F4 | D2 | A broad dark fold remains near the right end of the print. The seal is nearly upright when the reverse first becomes visible. |
| P3 | F1 | D5 | A purple sliver remains above the orange print and the right fold is squeezed narrower. Compare the tilted underside and the crease crossing the bottom seal with P1. |
| P4 | F2 | D1 | The left flap folds short and the purple circle is clearly exposed next to the jaw on the turn. The black pad reaches across the white panel. |
| P5 | F5 | D4 | The left yellow triangle projects further, with the orange print standing high against the pad. The visible fold relaxes, tightens and relaxes again on the tray. |

## Contact timing from the inputs

`solution/align.py` replays **fixed visual observations**. Its chain table and frame marks represent the inspection above. The observations were prepared with author access. The script assumes them as fixed inputs. The script reads only the public WAV at runtime. It estimates both start times and assigns sounds using those marks, without reading the source clock. See [independent trials](self_eval.md) for input-only model results.

| Pick and placement | Local visual marks in P | Local visual marks in D | Audible evidence on the matched record |
| --- | --- | --- | --- |
| P1 and D3 | 24, 39, 54 | 50, 54 | S5 has a main collapse near 1.94 s, a second squeeze near 2.46 s, then two changes around 7.34 and 7.49 s. |
| P2 and D2 | 16, 29, 35 | 20, 48 | S2 has a pair near 2.27 and 2.47 s and tray events near 6.79 and 7.65 s. |
| P3 and D5 | 46 | 20, 48 | S4 has a single dominant pickup around 1.61 s. The later contact and opening are near 5.32 and 6.24 s. |
| P4 and D1 | 22, 31, 48 | 35, 43 | S1 has a distinct precursor near 1.91 s and collapse near 2.19 s. The tray onset near 7.49 s precedes a short release around 7.75 s. |
| P5 and D4 | 22, 28, 47 | 12, 27, 39 | S3 has three separate tray events around 6.50, 7.01 and 7.37 s. The middle event is the loudest. |

A close alternative is to interchange S1 and S5. The time from the early displacement to collapse is about 15 frames in P1 and 9 in P4. The microphone separations are about 14 and 8.4 frames respectively. An alignment based only on the loudest hit discards that distinction. Subtract the local event time from its microphone time to estimate each requested clip start.

Another alternative, seen in blind testing, swaps D1 and D2. Replay D1 near the smaller change at frame 35 and the rapid opening near 43. S1 has bursts about 0.26 s apart, or 7.8 frames. In D2, the first seating around frame 20 and the opening near frame 48 are much further apart. S2 has a pair near 6.79 and 7.65 s, about 26 frames apart. Shifting the time origin can line up one opening but cannot turn the shorter interval into the longer one.

The envelope uses RMS over 20 samples, square-root compression and Gaussian smoothing over 0.75 frame periods. Each stage contributes its mean response at the marked frames. The best timing for each pickup and sound pair defines an affinity matrix. A one-use assignment then selects a sound per row. Four smoothing widths from 0.4 to 1.5 frames gave full credit. The default estimate differs from the capture by at most 35.34 ms. These checks apply to this recording. No timed human study was performed.

## Independent ground truth

Source SHA-256 `af095148c06dfce865763e2196a3ad820dc5b05f6a36170319e514582441b78a`. One iPhone camera recording contains all five operations. None was removed by model result or reference error. The contributor keeps the private source, including the surrounding room and unfiltered conversation. Only the workbench and a speech-suppressed audio band are included in the proposed task.

The original presentation clock is 600 ticks/s. The audio sample rate after processing is 24,000 Hz, exactly 40 samples per tick. `timeline.json` records the source exposure indices and ticks of each window. The key uses the absolute tick difference from that sound record's first exposure, converted to sample counts. The grader compares the prediction multiplied by 24 with these counts and accepts a difference of at most 1,680 samples. It never rounds the measured time. Neither the timing marks nor the predictions define the key.

`continuity.mov` is a reviewer-only reel with five uninterrupted ten-second windows in sound order. Its 640 × 512 viewport has origin (160,720) in the upright camera frame. The only soundtrack is the same filtered PCM used for the challenge. The extraction log preserves the original source indices of every cut. `check_clock.py` independently locates every one of the 15 clips against all possible starts of all five records, checks all 1,200,000 audio samples, then applies the original timestamps. On the released files, correct crop matches have mean squared grayscale errors below 2 on reduced frames. The nearest competing window is above 47 for every clip.

## Preparation and controls

The upright source is 1080 × 1920. Each queue uses a native 288 × 128 crop without spatial resizing. Nominal origins within the reviewer reel are (256,256), (178,148) and (120,202) for P, F and D. To prevent camera drift from labeling the recordings, each crop has a separate deterministic translation of up to three pixels per axis. The same translation applies to every exposure in that clip. Lanczos sampling preserves the dimensions. The untimed offsets in `framing.json` are used only to register the reviewer comparisons. The 60-frame P windows end before the sustained turn and the 60-frame D windows cover seating and release. The 18-frame F window is centered between them. For each clip, only pixels spanning at most 18 levels in **every** color channel across all its frames are held at their temporal median. This suppresses the phone codec's periodic refresh on quiet surfaces without replacing high-contrast moving edges. The MP4 uses intra frames and a constant access-unit budget. The first packet carries extra headers and all remaining packets are 18,003 bytes each.

The phone captured audio at 44.1 kHz. A centered 321-tap bandpass retains 14–19 kHz, multiplication by a 13 kHz carrier translates the crackles to 1–6 kHz, and polyphase resampling removes the upper copy. All five records share one gain. The processing never inserts impacts, clips the records to their largest peak, or changes duration. There is no AAC track. The WAV has fixed-size, contiguous PCM records. No files containing coordinates or other side information are in the workspace.

The shuffles use separate random seeds derived from the original file digest and the queue name. Four sets of labels are assigned without using the solution score. With pickup labels fixed, uniform guessing of the three bijections succeeds with probability at most `1/(5!)³ = 1/1,728,000` before either timing test.

Run from the task directory with the Python packages in the solver image and FFmpeg on PATH.

```bash
python3 authoring/check_clock.py
python3 authoring/controls.py
python3 authoring/replay.py
```

The first check uses the hidden audit reel and cannot be used by a solver. Controls include prompt-only, container-only, sound-only, packet sizes with sound, still background, a 29-frame phase check and 24 combinations of SIFT, affine inliers, global frame change, audio correlation and assignment. None passed the complete task. See `self_eval.md` for limits and the development history.

Only a holder of the private source needs the optional rebuild command. Use an empty, new output path. Local tests used Python 3.11.15, OpenCV 4.13.0, NumPy 2.4.4, SciPy 1.17.1 and FFmpeg 4.2.2 on macOS arm64. Encoded bytes can vary between builds.

```bash
python3 authoring/rebuild.py --source "$SOURCE_MOV" --out "$NEW_OUTPUT"
```
