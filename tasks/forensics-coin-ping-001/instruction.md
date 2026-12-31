## Task

For each of the **8 coin tests** below, classify the tested coin as either `"authentic"` (genuine silver coin) or `"counterfeit"` (base-metal fake).

## Inputs

You are given a forensic physical-authentication video with synchronized 48 kHz RMS-normalized audio (`/workspace/input.mp4`, `854 × 480`, 30 fps) containing **8 shuffled coin ping tests** (`Coin 1` through `Coin 8`) performed on visually similar round silver-colored bullion/dollar coins balanced on a fingertip and struck on the rim.

Count decoded frames from zero at the start of the file, including title cards in the count. The table lists only the footage between cards. Frame ranges include both endpoints. Video times are truncated to milliseconds and exclude the end time. Use the original stream timestamps for audio and video alignment.

| Coin | Video frames | Video interval (s) |
| --- | ---: | --- |
| 1 | 26–73 | `[0.866, 2.466)` |
| 2 | 99–146 | `[3.300, 4.900)` |
| 3 | 172–219 | `[5.733, 7.333)` |
| 4 | 245–292 | `[8.166, 9.766)` |
| 5 | 318–365 | `[10.600, 12.200)` |
| 6 | 391–438 | `[13.033, 14.633)` |
| 7 | 464–511 | `[15.466, 17.066)` |
| 8 | 537–584 | `[17.900, 19.500)` |

## Requirements

Visually, modern counterfeit base-metal/clad bullion replicas closely mimic authentic 90% and 99.9% silver coins, and raw peak frequency varies widely across authentic alloys and counterfeit compositions alike. Distinguishing authentic silver from counterfeit alloy requires inspecting both the fingertip balance/strike release in video (ensuring free-boundary resonance without finger damping) and the physical acoustic modal Q-factor / sustained pure harmonic ring-down signature after impact.

## Output Format

Write your final answer to `/workspace/answer.json` using the exact JSON schema below:

```json
{
  "coins": [
    {"coin_id": 1, "verdict": "<authentic|counterfeit>"},
    {"coin_id": 2, "verdict": "<authentic|counterfeit>"}
  ]
}
```

Provide all 8 entries (`coin_id` 1 through 8), each with `"verdict"` equal to `"authentic"` or `"counterfeit"`.

## Scoring

- Exact match across all **8 / 8** coins is required for `reward = 1.0`; any error yields `reward = 0.0`.
