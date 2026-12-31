You are given **8 silent 1.87-second video excerpts** (`/workspace/video_01.mp4` through `/workspace/video_08.mp4`, each `960x540`, `56` frames at native `29.97 fps`) and **8 shuffled mono audio tracks** (`/workspace/audio_01.wav` through `/workspace/audio_08.wav`, each `1.87 s`, `48 kHz` 16-bit mono PCM WAV, zero-phase bandpass-filtered to `60 Hz - 12 kHz` and RMS-normalized to `-20 dBFS`).

All 8 excerpts are drawn from disjoint, non-repeating continuous-arco legato passages of a single fixed-camera wide-stage performance by a full symphony orchestra (strings, woodwinds, brass, percussion, and conductor in the same concert hall and framing). Because every clip shares the same ensemble, hall acoustics, camera angle, framing, duration, and normalized loudness, single-modality classification and simple envelope or metadata shortcuts cannot separate them. Instead, you must perform fine-grained cross-modal audio-visual reasoning: aligning synchronized violin and cello bowing directions, bow-change phrasing, section entries/exits, woodwind/brass participation, and conductor phrasing gestures visible in each silent video to the harmonic, timbral, and rhythmic structure of its exact original audio track.

Determine the exact 1-to-1 bijection matching each silent video clip (`video_01.mp4` .. `video_08.mp4`) to its true corresponding audio track (`audio_01.wav` .. `audio_08.wav`).

Write `/workspace/answer.json` with this exact JSON schema (illustrative placeholder example only; not ground truth):

```json
{
  "mapping": {
    "video_01.mp4": "audio_01.wav",
    "video_02.mp4": "audio_02.wav",
    "video_03.mp4": "audio_03.wav",
    "video_04.mp4": "audio_04.wav",
    "video_05.mp4": "audio_05.wav",
    "video_06.mp4": "audio_06.wav",
    "video_07.mp4": "audio_07.wav",
    "video_08.mp4": "audio_08.wav"
  }
}
```

Requirements and grading rules:

- `/workspace/answer.json` must be valid strict JSON (no duplicate object keys at any level; no `NaN`, `Infinity`, or `-Infinity` constants) with a single top-level key `"mapping"`.
- `"mapping"` must be a JSON object with exactly the 8 keys `"video_01.mp4"` through `"video_08.mp4"` (exact filenames).
- Each value must be a string naming a distinct audio file from `{"audio_01.wav", "audio_02.wav", "audio_03.wav", "audio_04.wav", "audio_05.wav", "audio_06.wav", "audio_07.wav", "audio_08.wav"}` (a valid 1-to-1 bijection).
- **Reward = 1** if and only if `/workspace/answer.json` satisfies all schema rules and all **8/8** video-to-audio pairs match ground truth exactly; **0** otherwise (including missing, empty, malformed, or non-bijective submissions).
