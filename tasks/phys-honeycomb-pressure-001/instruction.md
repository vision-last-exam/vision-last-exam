## Task

A silicone honeycomb has 19 cavities connected to two pneumatic circuits in alternating rows. Reducing the internal pressure can cause the walls to buckle. Different patterns can persist at similar pressures. Each photograph shows part of the honeycomb under a transparent cover, as seen from above.

Recover which pair of gauge readings was recorded at the same experimental step as each query image. Gauge P1 and gauge P2 keep the same identities throughout. The readings are pressures in kPa, not pressure drops. Lower readings mean stronger suction.

## Inputs

All files are under `/workspace/`.

- `reference/` contains 82 photographs from five runs. In `reference.csv`, the image column gives each filename without the extension, followed by P1 and P2 in kPa.
- `query/` contains 23 photographs, `Q01.png` through `Q23.png`, from two other runs with the same circuit arrangement. No query run occurs in the reference set.
- `readings.csv` contains the 23 measured pairs for the query images in shuffled order. Each row has an integer ID, P1 and P2. Preserve the channel order. Use each row exactly once.

## Requirements

The photographs are individual exposure records. Their numbers encode neither run identity nor time order. The fixed crop may cut off the outside of the sample.

## Output Format

Write `/workspace/answer.json` as a single JSON object with the key `readings`. Its value must be a list of 23 integer row IDs in order from Q01 through Q23. For example, a list beginning with `[5, 2, ...]` assigns Q01 to the pair with ID 5 and Q02 to the pair with ID 2.

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "readings": [<int>, <int>, "... (23 integers)"]
}
```

## Scoring

All 23 associations must be correct to pass.
