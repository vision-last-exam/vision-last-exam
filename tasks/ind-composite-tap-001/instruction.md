You are given a non-destructive testing (NDT) coin-tap inspection video with synchronized 48 kHz audio (`/workspace/input.mp4`, resolution `520 × 720`, 30 fps) recorded over the smooth white painted skin of an aircraft composite wing. Visually, the outer glossy paint shows no crack or delamination; subsurface structural differences (solid bonded spar/foam vs hollow/delaminated skin) can only be determined by aligning the 2D contact location of the tapping coin with the resulting acoustic impulse resonance.

The video contains **4 sequential inspection sweeps** separated by title slates (`Sweep 1` through `Sweep 4`). Within each sweep, we query **2 spatial coordinates `(x, y)`** (in pixels, origin at top-left of the `520 × 720` frame) on the wing surface — **8 spatial query points total** — **without providing their timestamps**.

For each spatial query point `(x, y)` below, track when the coin taps at or immediately over that coordinate during the specified sweep and classify the subsurface acoustic state at that location as either:
- `"solid_bonded"`: sharp, crisp, higher-frequency metallic ring (solid underlying spar or intact skin-to-foam bond), or
- `"hollow_delaminated"`: dull, deadened, low-frequency thud (unbonded/delaminated skin or hollow unsupported cavity).

| Point ID | Sweep & Time Range | Pixel Coordinate `(x, y)` |
|---|---|---|
| `C1-P1` | Sweep 1 (`1.2–7.5 s`) | `(271, 303)` |
| `C1-P2` | Sweep 1 (`1.2–7.5 s`) | `(219, 308)` |
| `C2-P1` | Sweep 2 (`8.7–12.4 s`) | `(349, 295)` |
| `C2-P2` | Sweep 2 (`8.7–12.4 s`) | `(282, 295)` |
| `C3-P1` | Sweep 3 (`13.6–18.7 s`) | `(334, 267)` |
| `C3-P2` | Sweep 3 (`13.6–18.7 s`) | `(294, 265)` |
| `C4-P1` | Sweep 4 (`19.9–21.4 s`) | `(290, 330)` |
| `C4-P2` | Sweep 4 (`19.9–21.4 s`) | `(227, 327)` |

Write your final answer to `/workspace/answer.json` using the exact JSON schema below:

```json
{
  "points": [
    {"point_id": "C1-P1", "state": "<solid_bonded|hollow_delaminated>"},
    {"point_id": "C1-P2", "state": "<solid_bonded|hollow_delaminated>"}
  ]
}
```

Provide all 8 entries (`C1-P1` through `C4-P2`), each with `"state"` equal to `"solid_bonded"` or `"hollow_delaminated"`.

Requirements:
- Exact match across all **8 / 8** spatial query points is required for `reward = 1.0`; any error yields `reward = 0.0`.
