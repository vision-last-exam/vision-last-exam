## Task

Two stationary cameras recorded ten fish from above and through the front of the tank. Their recordings were synchronized, then cut into excerpts and shuffled independently. Recover the pairing and timing from the movement of the fish.

## Inputs

The silent file `/workspace/input.mp4` contains eight overhead clips T1 through T8 (13 frames each), followed by eight front clips F1 through F8 (25 frames each). The strip below each view shows only the clip ID and its **one-based local frame number**.

Each overhead clip corresponds to 13 consecutive sampled frames inside one front clip. Both views have the same sampling interval. All clips run forward. No frames are missing inside an excerpt. Every front clip is used once.

## Requirements

For each overhead clip, give the matching front clip ID (`front`) and the local frame number in that front clip simultaneous with overhead frame 1 (`start`, an integer from 1 to 13). For example, a start of 4 would mean overhead frames 1–13 line up with front frames 4–16.

## Output Format

Write `/workspace/answer.json` as one JSON object with the single key `matches`. Its value must have exactly eight keys, `T1` through `T8`. Each value must have exactly the two fields shown here, with your predictions in place of the illustrative values.

```json
{"matches":{"T1":{"front":"F1","start":4}, ..., "T8":{"front":"F8","start":3}}}
```

## Scoring

All eight clip IDs and all eight start frames must be exactly correct to pass.
