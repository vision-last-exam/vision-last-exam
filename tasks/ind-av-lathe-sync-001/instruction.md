## Task

Determine the exact 1-to-1 bijection mapping each silent video (`video_01`..`video_06`) to its true native audio track (`audio_A`..`audio_F`).

## Inputs

You are given **6 silent 8.0-second real workshop machining videos** (`/workspace/video_01.mp4` through `/workspace/video_06.mp4`, each standardized to `960×540`, `25 fps`) and **6 shuffled native workshop microphone recordings** (`/workspace/audio_A.wav` through `/workspace/audio_F.wav`, each standardized to exact `8.0 s`, `44.1 kHz` mono PCM WAV).

## Requirements

All 6 recordings come from the **same fine-grained industrial category** (lathe / metal & wood machining spindles), so coarse semantic labeling cannot separate them. Instead, you must perform fine-grained cross-modal audio-visual reasoning: matching spindle acceleration/deceleration RPM curves, tool-workpiece cutting engagement/disengagement timestamps, wood vs. steel cutting harmonics, and motor pitch transitions visible in each video to its exact native audio track.

- `mapping` must be a valid bijection between `video_01..video_06` and `audio_A..audio_F`.

## Output Format

Write `/workspace/answer.json` with the exact schema (illustrative placeholder example only):

```json
{
  "mapping": {
    "video_01": "audio_A",
    "video_02": "audio_B",
    "video_03": "audio_C",
    "video_04": "audio_D",
    "video_05": "audio_E",
    "video_06": "audio_F"
  }
}
```

## Scoring

- **Reward = 1** if all **6/6** pairs match ground truth; **0** otherwise.
