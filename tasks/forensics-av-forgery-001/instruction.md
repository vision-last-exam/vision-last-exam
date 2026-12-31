## Task

Because voice identity, studio acoustics, transcript neutrality, and visual quality are identical across authentic and forged clips, classify every clip as either `"authentic"` or `"forged"` by inspecting fine-grained **phoneme-to-viseme lip articulation synchronization** (bilabial closures `/p,b,m/`, labiodental contacts `/f,v/`, vowel rounding, and jaw cadence relative to the speech track).

## Inputs

The video `/workspace/input.mp4` (`640×540`, `30 fps`, about 22.4 s, with `48 kHz` loudness-normalized broadcast speech audio) consists of **8 consecutive studio portrait clips** (`Clip 1` through `Clip 8`) from public broadcasts and interviews of 4 public figures (2 clips per speaker).

Count decoded frames from zero at the start of the file, including title cards in the count. The table lists only the footage between cards. Frame ranges include both endpoints. Video times are truncated to milliseconds and exclude the end time. Use the original stream timestamps for audio and video alignment.

| Clip | Video frames | Video interval (s) |
| --- | ---: | --- |
| `clip_1` | 19–84 | `[0.633, 2.833)` |
| `clip_2` | 103–168 | `[3.433, 5.633)` |
| `clip_3` | 187–252 | `[6.233, 8.433)` |
| `clip_4` | 271–336 | `[9.033, 11.233)` |
| `clip_5` | 355–420 | `[11.833, 14.033)` |
| `clip_6` | 439–504 | `[14.633, 16.833)` |
| `clip_7` | 523–588 | `[17.433, 19.633)` |
| `clip_8` | 607–672 | `[20.233, 22.433)` |

- Input video (with audio): `/workspace/input.mp4`

## Requirements

- Some clips are **authentic** (`authentic`): genuine synchronous studio video and audio.
- The remaining clips are **forged** (`forged`): the audio has been replaced with a different continuous speech segment spoken by the **exact same person** in the **exact same studio recording** (matching voice identity, room acoustics, loudness, and continuous speaking activity, with no repeated sentences across clips).

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "clips": {
    "clip_1": "<authentic|forged>",
    "clip_2": "<authentic|forged>",
    "clip_3": "<authentic|forged>",
    "clip_4": "<authentic|forged>",
    "clip_5": "<authentic|forged>",
    "clip_6": "<authentic|forged>",
    "clip_7": "<authentic|forged>",
    "clip_8": "<authentic|forged>"
  }
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
