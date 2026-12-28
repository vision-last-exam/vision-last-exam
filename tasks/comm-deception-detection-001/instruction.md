Watch and listen to the eight rounds in `/workspace/input.mp4` (1280×720, 60 fps, 45.95 s, 48 kHz audio). Each round begins with a one-second silent title card, followed by a different speaker telling a first-person story.

For each round, predict how the original game classified the main story. Use `truth` for a story revealed as genuine and `lie` for one revealed as invented. The label applies to the story as a whole, even if some details have a different status. The reveals are omitted.

Use only the supplied video and audio. Work offline. Do not identify the speakers or look up the source material.

The times below cover the speaking clips, excluding the title cards. Start times are inclusive and end times are exclusive.

| Title card | JSON key | Start (s) | End (s) |
| --- | --- | ---: | ---: |
| Play 1 | `play_1` | 1.00 | 4.85 |
| Play 2 | `play_2` | 5.85 | 10.60 |
| Play 3 | `play_3` | 11.60 | 15.10 |
| Play 4 | `play_4` | 16.10 | 21.70 |
| Play 5 | `play_5` | 22.70 | 31.00 |
| Play 6 | `play_6` | 32.00 | 35.85 |
| Play 7 | `play_7` | 36.85 | 40.80 |
| Play 8 | `play_8` | 41.80 | 45.95 |

- Input video with audio — `/workspace/input.mp4`
- Output file — `/workspace/answer.json`

Write one UTF-8 JSON object to `/workspace/answer.json` as a regular file without a byte order mark or Markdown fences. Replace each placeholder with exactly `truth` or `lie`. Include each key once, in any order, with no extra fields.

```json
{
  "play_1": "<label>",
  "play_2": "<label>",
  "play_3": "<label>",
  "play_4": "<label>",
  "play_5": "<label>",
  "play_6": "<label>",
  "play_7": "<label>",
  "play_8": "<label>"
}
```

The score is 1 only if all eight labels are correct. Everything else scores 0, including a missing file, a symbolic link, invalid JSON, missing or duplicate keys, extra fields, and changes to spelling, case or whitespace inside keys or labels.
