## Task

Recover the sound source and every upshift for each of 14 silent excerpts from one ride on a four-stroke twin motorcycle.

## Inputs

- `/workspace/mount.avi` contains 14 consecutive blocks of 220 frames at 60000/1001 fps. The moving crop shows the ignition area and instrument housing. The gear display is outside the crop.
- `/workspace/engine.wav` contains 14 consecutive three-channel blocks of 136136 samples per channel at 24000 Hz. Each is a digital mix of three different continuous recordings from that ride. Exactly one recording in each mix covers one of the video blocks in full at original speed, with extra audio before and after it. Every video is used once.

Each channel sums the same three sources with the same gains. A source has two constant signed integer delays relative to channel 2, one for channel 1 and one for channel 3. A positive value means the sound arrives later in that channel. The three ordered pairs in a mix are distinct. Individual delays may coincide.

## Requirements

Number blocks in each file from 1. Measure all times in seconds from the beginning of the matched audio block on channel 2. An upshift is an increase in the displayed gear, timed halfway between the last readable old digit and the first readable new digit in the original full view. Report only the target motorcycle's upshifts during the video interval. Ignore downshifts.

## Output Format

Write `/workspace/answer.json` as a UTF-8 JSON array (at most 65536 bytes) of 14 objects in video order. Each object must contain exactly these keys.

- `"audio"` is the matching audio block number. Use every number exactly once.
- `"delays"` is an array of the target source's two delays in samples, in channel 1 then channel 3 order, each in [-18, 18].
- `"start"` is the time of the first video frame, a finite number in [0, 2.002].
- `"upshifts"` is a strictly increasing array of finite times in [0, 5.672333333333333), empty if none.

Use integers without decimal points or exponents for audio and both delays. Duplicate keys are invalid.

## Scoring

All matches, delays and counts must be exact. Absolute tolerances are 0.08 seconds for each start and 0.15 seconds for each ordered upshift, both inclusive.
