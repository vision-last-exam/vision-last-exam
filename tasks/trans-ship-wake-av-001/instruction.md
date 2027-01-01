# Maritime Vessel Bow-Wave, Wake & Propulsion Audio-Visual Matching

## Overview
You are given **8 muted video clips** (`/workspace/assets/videos/video_01.mp4` through `video_08.mp4`) and **8 standalone audio recordings** (`/workspace/assets/audios/audio_01.wav` through `audio_08.wav`).

- **Media format (`audio_removed = false`)**: Each `.mp4` file is an intentionally muted 5.60-second (`140` frames at `25.0 fps`, `1280x720`, H.264) exterior clip of a civilian watercraft cruising horizontally on open or harbor water (canal towboat with barges, ferries, heavy cargo vessel, passenger liner, high-speed catamaran/hydrofoil, and planing outboard motorboat). The audio track was not discarded; instead, all 8 original audio tracks were separated, standardized (`5.60 s`, `246,960` samples at `44,100 Hz`, mono 16-bit PCM, zero-phase `60 Hz - 9,200 Hz` bandpass, normalized to `-20.00 dBFS` RMS), and independently shuffled into `/workspace/assets/audios/audio_01.wav` .. `audio_08.wav`.
- **Cross-modal physics**: All 8 clips were captured horizontally near the water surface by 8 independent recordists with no speech, horns, or music. Pairing requires linking each vessel's visible hull geometry, Froude-number bow wave, aerated stern wake, and propulsion regime to its corresponding broadband hydrodynamic wash and marine machinery acoustic signature.
- **Bijection constraint**: Every video `video_01` .. `video_08` pairs with **exactly one** distinct audio track `audio_01` .. `audio_08` (a strict 1-to-1 permutation).

## Available Tools
The container provides Python 3.11 with `numpy`, `scipy`, `opencv-python-headless` (`cv2`), `pillow`, and `ffmpeg` / `ffprobe` for offline frame extraction, optical flow, spectral analysis (STFT, Welch PSD, modulation spectra, cepstra), and visualization.

## Output Specification
Write your final answer to `/workspace/answer.json` as a regular UTF-8 JSON file (**no UTF-8 BOM**, **no symlink**) conforming strictly to:

```json
{
  "mapping": {
    "video_01": "audio_02",
    "video_02": "audio_04",
    "video_03": "audio_01",
    "video_04": "audio_08",
    "video_05": "audio_03",
    "video_06": "audio_05",
    "video_07": "audio_06",
    "video_08": "audio_07"
  }
}
```

*(The JSON block above is a purely synthetic format example and not the answer.)*

### Strict Grading & JSON Validity Rules
Your `/workspace/answer.json` is graded by an automated binary verifier (`reward = 1` iff all `8/8` pairs match the ground-truth bijection; otherwise `reward = 0`). To avoid an automatic `reward = 0`, ensure:
1. `/workspace/answer.json` is a regular file (not a symlink or directory), valid UTF-8 with **no BOM**, and <= 1 MiB.
2. Standard strict JSON only: **no `NaN`, `Infinity`, or `-Infinity`**, and **no duplicate keys** (including whitespace-colliding keys such as `"video_01"` and `" video_01 "`) at any object nesting level.
3. The root value is a JSON object containing `"mapping"` as a JSON object with **exact keys** `"video_01"` through `"video_08"` (no missing or extra keys).
4. Every value in `"mapping"` is an exact string in `"audio_01"` through `"audio_08"`, and all 8 audio labels appear **exactly once** (valid 1-to-1 bijection).
