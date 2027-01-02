Transcribe the silent drum kit performance in `/workspace/input.mp4` (`1920x768`, `60 fps`, `21.22 s`) into exact bar-by-bar 16th-note drum tablature in compound `12/8` meter.

The video presents three synchronized views of the drummer's four limbs and drum kit:
- **Left panel (overhead view):** full kit layout showing crash cymbal 1 (top-left black cymbal), hi-hat (bottom-left black cymbal), snare drum (center-left large white pad), high rack tom (top-left white pad), mid rack tom (top-right white pad), floor tom (bottom-right white pad), and crash/ride cymbal 2 (right black cymbal).
- **Top-right panel (angled overview):** three-quarter view showing stick elevation, pad/cymbal contacts, and hi-hat motion.
- **Bottom-right panel (foot cam):** close-up showing the left foot on the hi-hat pedal (pressed down for closed hi-hat, lifted/relaxed for open hi-hat) and the right foot on the bass drum pedal striking the kick tower.

The excerpt is performed in **`12/8` compound meter** (`4` dotted-quarter beats per bar, `12` eighth-note pulses per bar, `~3.00 s` per bar). Represent each `12/8` bar on a **24-character 16th-note grid** (0-indexed slots `0..23`, where the 12 eighth-note pulses fall on even indices `0, 2, 4, ..., 22` and the intermediate 16th-note subdivisions fall on odd indices `1, 3, 5, ..., 23`). The clip starts immediately before Beat 1 of `bar` 1 and spans **7 complete `12/8` bars (`bar` 1 through `bar` 7) plus the closing downbeat on Beat 1 of `bar` 8** (`bar` 8 contains strikes only on slot `0` and `"-"` on slots `1..23`).

Each bar object must contain the integer `"bar"` (`1`..`8`) and exact 24-character strings for these seven kit voices:
- `"C"` (either crash cymbal — top-left or right large black cymbal): `"X"` when struck with a stick, `"-"` otherwise.
- `"HH"` (hi-hat, bottom-left black cymbal): `"x"` when struck with a stick while closed (left foot pressing pedal down), `"o"` when struck with a stick while open (left foot lifted/relaxed and hi-hat visibly open/oscillating), `"-"` otherwise. Do not mark a bare left-foot pedal closure without a stick strike.
- `"T1"` (high rack tom, top-left white pad): `"o"` when struck, `"-"` otherwise.
- `"T2"` (mid rack tom, top-right white pad): `"o"` when struck, `"-"` otherwise.
- `"S"` (snare drum, center-left large white pad): `"o"` when struck (record two-stick snare flams as a single `"o"` on their primary slot), `"-"` otherwise.
- `"FT"` (floor tom, bottom-right white pad): `"o"` when struck, `"-"` otherwise.
- `"BD"` (bass drum, right foot kick pedal): `"o"` when struck, `"-"` otherwise.

Write UTF-8 JSON to `/workspace/answer.json` with a single top-level key `"bars"` holding an ordered array of 8 bar objects (`bar` 1 through `bar` 8). Placeholder example (1 bar shown):

```json
{
  "bars": [
    {
      "bar": 1,
      "C":  "<24 chars of - or X>",
      "HH": "<24 chars of -, x, or o>",
      "T1": "<24 chars of - or o>",
      "T2": "<24 chars of - or o>",
      "S":  "<24 chars of - or o>",
      "FT": "<24 chars of - or o>",
      "BD": "<24 chars of - or o>"
    }
  ]
}
```

Requirements:
- Standard JSON only: no extra top-level or per-bar keys, no duplicate keys, no leading/trailing whitespace keys, and no `NaN`/`Infinity`.
- Exact match across all 8 bars, all 7 voices, and all 24 slots per bar is required.
