## Task

Each silent video corresponds 1-to-1 to exactly one audio recording (a strict bijection). Determine the exact pairing by aligning visual hoof-strike cadence, stride pauses, surface type (asphalt vs. grass/arena), and gait rhythm with the acoustic hoofbeat transients.

## Inputs

You are given **5 silent 8.0-second real-camera outdoor videos of horses walking, trotting, or cantering** (`/workspace/video_01.mp4` through `/workspace/video_05.mp4`, each standardized to `960×540`, `25 fps`, audio removed) and **5 shuffled 8.0-second native 44.1 kHz audio recordings** (`/workspace/audio_A.wav` through `/workspace/audio_E.wav`) extracted from those exact 5 recordings.

## Requirements

Pair each video with a different audio recording.

## Output Format

Write your answer to `/workspace/answer.json` using the exact JSON schema below:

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

The reward is `1` if every requested entry is correct and `0` otherwise.
