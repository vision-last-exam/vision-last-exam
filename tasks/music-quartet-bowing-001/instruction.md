# String Quartet Silent Video to Mono Audio Injection

In `/workspace/`, you are given:

- **8 silent video clips:** `video_01.mp4` through `video_08.mp4`
  - Identical `1280x576`, `30 fps` container (`90` frames, exact `3.00 s` duration; ~25 fps native source cadence with baked-in duplicate frames, `77–78` unique frames per clip), zero audio streams, exact `1,300,000`-byte CBR-encoded MP4 files (zero-padded trailing `free` box, stripped metadata).
  - All 8 clips come from the same locked wide-stage camera framing of a single live string quartet movement (Violin 1, Violin 2, Viola, Cello from left to right).
- **24 candidate mono audio excerpts:** `audio_A.wav` through `audio_X.wav`
  - Identical `44,100 Hz`, 16-bit signed PCM mono (`1` channel), loudness-normalized to `-16 LUFS`, exact `3.00 s` (`132,300` samples, exact `264,644`-byte WAV files) stripped of metadata.
  - Exactly 8 of the 24 audio files are the true synchronized soundtracks corresponding 1-to-1 to `video_01.mp4`..`video_08.mp4`; the remaining 16 are interleaved hard decoy excerpts drawn from the same movement, ensemble, acoustic room, and camera framing.

Both the video list (`video_01.mp4`..`video_08.mp4`) and the audio candidate pool (`audio_A.wav`..`audio_X.wav`) have been independently shuffled with no chronological or alphabetical alignment.

## Goal

Determine the exact injective (1-to-1, no reused audio filenames) mapping from all 8 silent video clips to their true synchronized mono audio excerpts, using cross-modal visual-acoustic cues across all four musicians (bow direction and velocity, bow changes, string crossings, legato vs. detached/tremolo articulation, left-hand position shifts, vibrato, and resting vs. active voices).

## Output Format

Write `/workspace/answer.json` as strict UTF-8 JSON with a single top-level key `"matches"` mapping every video filename (`video_01.mp4`..`video_08.mp4`) to a distinct candidate audio filename from `audio_A.wav`..`audio_X.wav`. Do not use duplicate keys, extra keys, missing keys, leading/trailing whitespace in keys or values, or non-standard JSON constants (`NaN`, `Infinity`, `-Infinity`).

Example schema (placeholders only):

```json
{
  "matches": {
    "video_01.mp4": "<audio_filename>",
    "video_02.mp4": "<audio_filename>",
    "video_03.mp4": "<audio_filename>",
    "video_04.mp4": "<audio_filename>",
    "video_05.mp4": "<audio_filename>",
    "video_06.mp4": "<audio_filename>",
    "video_07.mp4": "<audio_filename>",
    "video_08.mp4": "<audio_filename>"
  }
}
```

## Scoring Rule

Strict binary `{0, 1}` exact-all grading:

- `reward = 1` if and only if `/workspace/answer.json` is valid strict JSON matching the schema above, assigns 8 distinct filenames from `audio_A.wav`..`audio_X.wav` to all 8 keys `video_01.mp4`..`video_08.mp4`, and **all 8 matches** equal the ground-truth audio clips.
- `reward = 0` for any missing/malformed file, schema violation, duplicate audio assignment, or any incorrect match (even 7/8 correct).
