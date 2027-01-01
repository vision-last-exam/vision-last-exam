You are given **10 synchronized 2.00-second arcade Taiko no Tatsujin handcam clips** (`/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`, each exact `504x424`, `30 fps`, `60` frames, `48 kHz` mono AAC audio).

All 10 excerpts come from the same single-player Oni-difficulty full-combo performance on the same arcade cabinet. The **arcade screen has been completely cropped out** — only the physical drum, the player's hands/wooden *bachi* sticks, and the live microphone audio (BGM + drum strikes) remain.

In Taiko no Tatsujin arcade hardware timing:
- **`all_good`**: every note struck inside the `2.00 s` window received **`良` (Good)** — tight on-beat accuracy within **`±25 ms`**.
- **`has_ok`**: at least one note struck inside the `2.00 s` window received **`可` (OK)** — off-beat timing in **`±25..75 ms`** (audible/visible micro-timing drift against the BGM pulse).

Determine the true hardware judgment class (`"all_good"` or `"has_ok"`) for every clip (`clip_01`..`clip_10`). The 10 clips are balanced (`5` `"all_good"`, `5` `"has_ok"`).

Write `/workspace/answer.json` with the exact JSON schema below (illustrative placeholder example only; not ground truth):

```json
{
  "judgments": {
    "clip_01": "<all_good|has_ok>",
    "clip_02": "<all_good|has_ok>",
    "clip_03": "<all_good|has_ok>",
    "clip_04": "<all_good|has_ok>",
    "clip_05": "<all_good|has_ok>",
    "clip_06": "<all_good|has_ok>",
    "clip_07": "<all_good|has_ok>",
    "clip_08": "<all_good|has_ok>",
    "clip_09": "<all_good|has_ok>",
    "clip_10": "<all_good|has_ok>"
  }
}
```

Requirements:

- Output must be valid strict UTF-8 JSON with a single top-level key `"judgments"` containing a JSON object (no extra top-level keys, no duplicate keys, no `NaN`/`Infinity` constants, no whitespace-stripped key collisions, and no unpaired surrogates).
- `"judgments"` must contain exactly the 10 keys `"clip_01"` through `"clip_10"` (no missing or extra keys).
- Every value must be exactly `"all_good"` or `"has_ok"` (case-sensitive string).
- **Reward = 1** if all **10/10** clips match the arcade hardware ground truth; **0** otherwise. Uniform random-guess chance is `1 / 2^10 = 0.098%` (or `1 / C(10,5) = 0.397%` knowing the 5/5 balance).
