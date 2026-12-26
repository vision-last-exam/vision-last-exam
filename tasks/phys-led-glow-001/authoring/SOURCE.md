# Pilot LED flash timing

The source is [demo.mp4](https://github.com/13thrule/led-data-transmission/blob/b64de4832e5cbe79743fbca596d97f673b201688/demo.mp4) from [led-data-transmission](https://github.com/13thrule/led-data-transmission) by [13thrule](https://github.com/13thrule). The source repository specifies no media license at the cited revision. Redistribution permission has not been confirmed. Credit identifies the source and does not grant reuse rights. No MIT license is asserted for the video.

## Input

The demonstration shows a transmitter ring and a decoder panel side by side. The task retains only the light scattered inside the upper half of the ring. The original video, direct views of the lights, labels and decoder panel are excluded.

Using zero-based source pixels, crop columns 202–297 and rows 164–211 inclusive. Retain only pixels satisfying `(x - 250)^2 + (y - 212)^2 <= 1600` in the original coordinates. Set all other pixels to black. Apply a constant gain of three and enlarge fourfold with nearest-neighbor sampling. Encode all 617 frames in order at 20 fps without audio. The mask and gain are fixed across frames.

## Ground truth

In the original recording, compare mean red and green intensities in columns 660–664 and rows 92–96 of the decoder panel. Red exceeding green indicates SYNC. Take the first one-based frame of each contiguous SYNC interval.

Cross-check each frame against the pilot marker (mean green above 120 in columns 237–241 and rows 157–161) and a separate patch of light outside the retained area (mean green above 19 in columns 234–244 and rows 144–147). All three readings agree on every frame. The latter threshold was selected after inspecting the recording. All measurements come from the same video. No transmitter log was used.

The verifier requires all 27 onsets in strictly increasing order, each within one frame of its reference.

## Reference solution

The reference solution subtracts a background light measurement from the diffuse glow near the pilot. It uses only the delivered clip. No claim of a redistribution grant is made. This task is a draft pending a rights decision.
