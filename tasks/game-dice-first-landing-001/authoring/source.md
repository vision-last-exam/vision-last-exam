# Original recording and reproduction

Nesnad, September 2018, [Dice rolling](https://commons.wikimedia.org/wiki/File:Dice-rolling-slowmotion-2018-9.webm), own work. We select CC BY 4.0 from the offered licenses. See NOTICE for the terms. There is no added soundtrack. The scene shows dice on a reflective surface, with no people. The shot contains its own outcome.

The following commands are for the author, outside evaluation. Run in a clean directory. Source SHA-256 is mandatory to reproduce this edition.

```sh
curl -fL https://upload.wikimedia.org/wikipedia/commons/9/96/Dice-rolling-slowmotion-2018-9.webm -o dice.webm
echo '02b814e8ff7e3032fc97eb0fdf16c5bff47c79f11cf8ac23710d713ea0b89bbf  dice.webm' | shasum -a 256 -c -
ffmpeg -threads 1 -filter_threads 1 -i dice.webm -map 0:v:0 -an -map_metadata -1 -vf setpts=N/30/TB -frames:v 288 -r 30 -c:v mpeg4 -q:v 2 -pix_fmt yuv420p -threads 1 throw.mp4
ffmpeg -threads 1 -filter_threads 1 -i dice.webm -map 0:a:0 -vn -map_metadata -1 -af atrim=start_sample=14700:end_sample=438060,asetpts=PTS-STARTPTS -fflags +bitexact -c:a pcm_s16le -threads 1 throw.wav
```

| Packaged file | SHA-256 |
|---|---|
| throw.mp4 | cd0787afb66ea326c1c75fd0a32cb6c6cb5cc5b9dd6cd3bf3c949dd76a36fee3 |
| throw.wav | 65cc466e6257007ff34c4fa1ea29df640b16c3f6c4d4b5f2f6d0c4dae2d06d7f |

The 10.017 s WebM has 300 video frames with uneven timestamps, alternating between roughly 22 and 44 ms. Its 45.24 stream rate would be misleading for frame-by-frame work. Decode once and play consecutive frames at 30 Hz. Every one of the first 288 frames is preserved in order. Full-frame BGR PSNR against those source frames was at least 39.60 dB. No cropping, interpolation, masks, spatial edits, inserted frames or cuts inside the action. The terminal positions can be checked past the end of the excerpt in source frames 288–299.

## Why trim audio at the front?

The source plays back the action in slow motion with a global sound lag. On the constant 30 Hz frame clock, the first obvious large rebound near 31.5 and the later right tiny rebound near 56.35 in the exploratory visual traces have sound onsets at 41.54 and 66.49 source frame equivalents. These anchors agree on a ten-frame shift rounded to a whole frame. Keep 9.6 seconds common to both channels, using raw audio from sample 14700 and matching the end to frame 288. This is one global trim of the recording with no per-event edits or volume changes. The other impacts are checks on this calibration within the same throw, with no external clock. The final extraction in audit.py measures a slightly different visual proxy and gives raw offsets of 9.29 to 11.38 frames across all six changes. Codec builds can affect the output hashes.

## Selection and review

One throw, selected for multiple overlaps, distinguishable landings, intact terminal view, original sound and license. Exploratory viewing included the outcome. No test-set performance claim. Early alternatives were sparse blitz footage, an animation of draughts and other board-game data already under study. The preliminary plan was to sort the visible outcomes by landing. Before evaluation we chose the full six-clack question so that intervening impacts matter, without a time tolerance on the answer. Read observations.md for uncertainty and checks. The author scripts and solution were developed with AI. Independent review and offline frontier evaluation are pending.
