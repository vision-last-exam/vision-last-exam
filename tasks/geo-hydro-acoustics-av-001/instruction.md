You are given **8 silent 6.20-second video clips** (`/workspace/video_01.mp4` through `/workspace/video_08.mp4`, each `640x360`, `186` frames at `30.00 fps`, uniform `bt709` color signaling, metadata stripped) and **8 shuffled mono audio tracks** (`/workspace/audio_01.wav` through `/workspace/audio_08.wav`, each `6.20 s`, `44.1 kHz` 16-bit signed PCM mono WAV, `546,884` bytes, cosine edge-tapered, zero-phase bandpass-filtered to `60 Hz - 9.0 kHz`, RMS-normalized to `-22.0 dBFS`, and TPDF-dithered).

All 8 clips are real-world, stationary-camera inland hydrological and open-channel fluid-flow recordings spanning distinct physical regimes (concrete floodgate spillway hydraulic jump, masonry thin-nappe overflow dam crest, shallow stony-cobble woodland creek riffle, enclosed limestone karst pothole vortex chute, snow-banked volcanic canyon plunge brink, basalt-gorge concentrated plunge waterfall, high-head free-falling granite cliff sheet cascade, and narrow vertical cliff veil waterfall into a smooth rock pool). Because every clip shares identical duration, frame count, frame rate, container signaling, file-size normalization, passband, and normalized RMS loudness — and all 8 exhibit stationary continuous turbulent envelopes without camera pans, speech, or discrete visual-audio impulse cues — metadata, loudness, and simple temporal envelope shortcuts cannot separate them. Instead, you must perform cross-modal physical fluid-acoustics reasoning: linking each scene's visible hydraulic geometry, drop head, channel depth, confinement, aeration sheet thickness, and plunge-pool structure to its corresponding acoustic spectral distribution (such as low-frequency submerged hydraulic-jump and cavity-vortex dominance, shallow-channel `< 200 Hz` acoustic cutoff with Minnaert bubble babble, thin-nappe mid-band weir hiss, bimodal rock-wall splash, and flat high-frequency droplet-impact sheen).

Determine the exact 1-to-1 bijection matching each silent video clip (`video_01.mp4` .. `video_08.mp4`) to its true synchronously recorded audio track (`audio_01.wav` .. `audio_08.wav`).

Write `/workspace/answer.json` with this exact JSON schema (illustrative placeholder example only; not ground truth):

```json
{
  "mapping": {
    "video_01.mp4": "audio_07.wav",
    "video_02.mp4": "audio_05.wav",
    "video_03.mp4": "audio_01.wav",
    "video_04.mp4": "audio_04.wav",
    "video_05.mp4": "audio_08.wav",
    "video_06.mp4": "audio_02.wav",
    "video_07.mp4": "audio_06.wav",
    "video_08.mp4": "audio_03.wav"
  }
}
```

Requirements and grading rules:

- `/workspace/answer.json` must be valid strict JSON (UTF-8 encoded, no duplicate object keys at any level; no `NaN`, `Infinity`, or `-Infinity` constants) with a single top-level key `"mapping"`.
- `"mapping"` must be a JSON object with exactly the 8 keys `"video_01.mp4"` through `"video_08.mp4"` (exact filenames, no extra or whitespace-padded keys).
- Each value must be a string naming a distinct audio file from `{"audio_01.wav", "audio_02.wav", "audio_03.wav", "audio_04.wav", "audio_05.wav", "audio_06.wav", "audio_07.wav", "audio_08.wav"}` (a valid 1-to-1 bijection).
- **Reward = 1** if and only if `/workspace/answer.json` satisfies all schema rules and all **8/8** video-to-audio pairs match ground truth exactly; **0** otherwise (including missing, empty, malformed, oversized, or non-bijective submissions).
