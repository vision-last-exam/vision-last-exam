You are given a silent high-speed laboratory shadowgraph video at `/workspace/input.mp4` (`640×480`, `30 fps`, `39.6 s`, `0` audio streams).

All 6 shuffled clips (`Clip 1` through `Clip 6`, each `6.0 s` preceded by a `0.6 s` title card) come from the same backlit high-speed recording of saturated deionized water boiling on a flat copper surface at nominal atmospheric pressure. The benchmark uses approximately `152.68` source frames per second of thermal data, played back at `30 fps`.

The clips span different stages of transient pool boiling, with estimated heater wall temperatures from just above `100 °C` to above `170 °C`. For each clip, $T_w$ denotes the mean surface temperature estimated by extrapolating a linear fit to four thermocouple readings from inside the copper block over the corresponding active window. Each thermocouple's own mean readings give the same strict ordering across the six clips.

Rank all 6 clips (`Clip 1` through `Clip 6`) in **strictly ascending order of heater wall temperature $T_w$** — from the **lowest wall temperature (coolest)** to the **highest wall temperature (hottest)**.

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

Requirements:

- Binary pass/fail (`1` or `0`): reward is `1` if and only if all 6 clips match the exact ascending order of the six estimated mean wall temperatures (`6/6` exact match).
- Continuous diagnostics (`exact_positions`, `kendall_tau`, `spearman_rho`) are recorded in `/logs/verifier/report.json`.
