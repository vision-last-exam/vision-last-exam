## Task

Determine the exact 1-to-1 bijection mapping each silent video (`video_01`..`video_05`) to its true native audio track (`audio_A`..`audio_E`).

## Inputs

You are given **5 silent 8.0-second real-camera videos** (`/workspace/video_01.mp4` through `/workspace/video_05.mp4`, each standardized to `960×540`, `25 fps`) and **5 shuffled native microphone recordings** (`/workspace/audio_A.wav` through `/workspace/audio_E.wav`, each standardized to exact `8.0 s`, `44.1 kHz` mono PCM WAV).

## Requirements

All 5 recordings depict live tap-dance performances (solo and ensemble). Because all 5 share the exact same percussive tap-shoe sound class, you must align exact visual heel/toe strike rhythms, pauses, step-density accelerations, and ensemble cadence in each video to its native acoustic track.

- `mapping` must be a valid bijection between all 5 videos and 5 audio tracks.

## Output Format

Write `/workspace/answer.json` with the exact schema (illustrative placeholder example only):

```json
{
  "mapping": {
    "video_01": "audio_A",
    "video_02": "audio_B",
    "video_03": "audio_C",
    "video_04": "audio_D",
    "video_05": "audio_E"
  }
}
```

## Scoring

- **Reward = 1** if all **5/5** pairs match ground truth; **0** otherwise.
