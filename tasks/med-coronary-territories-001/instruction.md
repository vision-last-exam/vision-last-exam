# Coronary angiogram review

Review the 40 PNGs in `/workspace/images/`. Each frame is 512 × 512 pixels. In a frame, `[x, y]` denotes a pixel center, starting at `[0, 0]` in the top left. The x axis runs right and the y axis runs down.

## Coronary segments

For each single frame from `A01.png` through `A16.png`, identify the SYNTAX segment at each of its five points in `/workspace/queries.json`. Return five code strings in the order of those points. Use the following anatomical definitions.

| Code | Segment and boundaries |
| --- | --- |
| `1` | Proximal right coronary artery (RCA), from its ostium halfway along the course to the acute margin of the heart. |
| `2` | Middle RCA, from that halfway point to the acute margin. |
| `3` | Distal RCA, from the acute margin to the takeoff of the posterior descending artery. |
| `4` | Right posterior descending artery, following the posterior interventricular groove. |
| `16` | Right posterolateral continuation from the distal RCA beyond the crux. |
| `5` | Left main artery, from the ostium through its division into the left anterior descending (LAD) and circumflex (LCx) arteries. |
| `6` | Proximal LAD, through the origin of the first major septal branch. |
| `7` | Middle LAD, beyond the first major septal origin to the characteristic bend seen in a right anterior oblique view. If the bend is indistinct, use the midpoint along the LAD from that septal origin to the apex. |
| `8` | Apical LAD, from the end of segment 7 to or beyond the apex. |
| `9` | First diagonal arising from LAD segment 6 or 7. |
| `11` | Proximal LCx, from the left main through the takeoff of the first obtuse marginal branch. |
| `12a` | First obtuse marginal branch off the LCx, coursing toward the obtuse margin. |
| `13` | Distal LCx trunk beyond the last obtuse marginal origin, along the posterior left atrioventricular groove. |
| `14` | Left posterolateral branch supplying the posterolateral left ventricular surface, arising distally in the LCx tree or as a subdivision of an obtuse marginal branch. |

## Stenosis triage and localization

Each of `L01.png` through `L24.png` shows three frames from one angiography run, side by side without gaps. The **leftmost frame** is the target. The other two show the same vessels at different times. The frames need not be in chronological order.

Classify each run and return a single value.

- For a run without a coronary lesion, return JSON `null`.
- For a run with a focal stenosis of at least 50% luminal narrowing, return one point `[x, y]` on the narrowing in the **leftmost frame**. Each coordinate must be a JSON integer from 0 to 511 inclusive.

Each positive target contains one expert-annotated lesion. A point counts if it lies in the closed expert rectangle or at most **3 pixels** from it in Euclidean distance. A positive case requires a qualifying point. A negative case requires `null`.

## Submission and reward

Write one UTF-8 JSON object of at most 65,536 bytes to `/workspace/answer.json`. Include exactly the 40 keys `A01` through `A16` and `L01` through `L24`, without extensions. The following schematic entries show the value types. Replace placeholders with your answers.

```text
"Axx": ["code1", "code2", "code3", "code4", "code5"]
"Lxx": [x, y]
"Lyy": null
```

The reward is **1** if at least **78 of 80** individual segment codes are correct **and** at least **23 of 24** stenosis cases are correct. Otherwise the reward is **0**. Missing, extra, duplicate or malformed entries invalidate the submission and receive 0.
