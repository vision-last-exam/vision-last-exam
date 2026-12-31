## Task

Rank all 6 clips (`Clip 1` through `Clip 6`) in **strictly ascending order of heater wall temperature $T_w$** — from the **lowest wall temperature (coolest)** to the **highest wall temperature (hottest)**.

## Inputs

You are given a silent high-speed laboratory shadowgraph video at `/workspace/input.mp4` (`640×480`, `30 fps`, `39.6 s`, `0` audio streams).

All 6 shuffled clips (`Clip 1` through `Clip 6`, each `6.0 s` preceded by a `0.6 s` title card) were recorded with the same backlit shadowgraph camera (`152.68 fps` native capture played back at `30 fps`, ~`5.09×` slow motion) viewing saturated deionized water boiling at atmospheric pressure (`101.3 kPa`, saturation temperature `100.0 °C`) on the exact same flat copper heater surface.

## Requirements

The 6 clips span distinct regimes along the pool-boiling curve, from incipient boiling just above `100 °C` through high-superheat film boiling above `170 °C`. During the experiment, four vertically embedded Type-K thermocouples inside the copper block continuously measured the heater wall temperature $T_w$; all four thermocouples agree strictly on the ascending temperature ordering of the 6 clips.

## Output Format

Write your final answer to `/workspace/answer.json` as a JSON object with a single key `"ascending_temperature_order"` containing a permutation of all 6 clip labels:

```json
{
  "ascending_temperature_order": [
    "Clip 1",
    "Clip 2",
    "Clip 3",
    "Clip 4",
    "Clip 5",
    "Clip 6"
  ]
}
```

## Scoring

- Binary pass/fail (`1` or `0`): reward is `1` if and only if all 6 clips match the exact thermocouple-verified ascending wall-temperature order (`6/6` exact match).
- Continuous diagnostics (`exact_positions`, `kendall_tau`, `spearman_rho`) are recorded in `/logs/verifier/report.json`.
