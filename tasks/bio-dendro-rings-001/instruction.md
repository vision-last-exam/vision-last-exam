# Transverse Wood Cross-Section Annual Growth-Ring Counting

You are given **12 high-resolution transverse cross-section photographs** of **12 distinct *Pinus taeda* (loblolly pine) trees**:

- `/workspace/discs/D01.png` through `/workspace/discs/D12.png` (`896x896` RGB PNGs, uniformly scaled onto a white background with arbitrary quarter-turn orientations).

## Botanical & Imaging Context

- Each cross-section contains concentric annual growth rings radiating outward from an off-center pith to the outer cambium / bark edge, totaling **226 annual rings** across the 12 discs (15 to 23 rings per disc).
- Each annual ring consists of a lighter earlywood band followed by a darker latewood band terminating at a sharp latewood-to-earlywood boundary.
- Real biological artifacts are present across the discs, including branch knots, radial drying cracks/checks, heartwood discoloration, fungal blue-stain streaks, and compressed narrow outer rings near the bark.
- All 12 discs have unanimous multi-expert dendrochronologist ground truth (2 to 5 independent experts agreed on the exact annual ring count for every disc).

## Task

For each disc (`"D01"` through `"D12"`), count the total number of **annual growth rings** from pith to bark (an integer).

## Output Format

Write a single JSON object to `/workspace/answer.json` mapping every disc ID `"D01"`..`"D12"` to its integer ring count.

Example format (synthetic placeholder values only):

```json
{
  "D01": 19,
  "D02": 14,
  "D03": 18,
  "D04": 23,
  "D05": 15,
  "D06": 21,
  "D07": 13,
  "D08": 19,
  "D09": 20,
  "D10": 16,
  "D11": 24,
  "D12": 14
}
```

## Grading Rule

Strict binary grading (`reward = 1` or `0`):
- `/workspace/answer.json` must be valid strict JSON (no duplicate keys, no `NaN`/`Infinity`, no extra or missing keys).
- The object must contain all 12 keys `"D01"`..`"D12"`, and every value must be a JSON integer (booleans and floats are rejected).
- `reward = 1` if and only if for **every** disc `D01`..`D12`, `abs(predicted - ground_truth) <= 1` (inclusive); otherwise `reward = 0`.
