# Four-gauge exhibit · circular recorders

A museum exhibit lights up when four tide records meet a joint condition for long enough. Reconstruct its qualifying windows from T1.png through T4.png, then repeat with a stricter setting. Treat sheets independently.

Each sheet shows four simulated circular recorders plotting actual observations. Read each dial separately.

- The centre sight marks the origin. Distance from the centre is linear in centimetres relative to that gauge's own local mean sea level. Read the labelled arcs in the open sector. The two dark boundary arcs carry the innermost and outermost labelled values. On some dials, values **decrease** outwards.
- Each coloured dot on the trace is one observation. Read dot centres and ignore the connecting lines. The outer index labels run from the solid badge **0** to the outlined badge **71** along the recorded arc. There are 72 equally spaced sample spokes per dial, one every 30 minutes. Read in order of increasing index, which may be clockwise or counterclockwise. Positions and angular steps differ between dials.
- Equal indices across the four dials are simultaneous. Do not align by angle.

1. Read the four thresholds at the top of the sheet. At each index, test **A** (dial A at or above its threshold), **B** (dial B at or below its threshold) and **G** (the signed difference C minus D at or above the BASE threshold). Use the plotted values directly, without re-centring. A sample passes only if all three tests pass.
2. Bridge every isolated failure flanked immediately by two passing samples. Apply this once to the original joint pass/fail sequence. For example, pass–fail–pass–pass becomes four passes. Two consecutive failures remain two failures.
3. Report every maximal run of at least four consecutive passes after bridging. Endpoints are inclusive. Count bridged samples toward the four.
4. For each run, identify the test that failed at the index immediately before its start and the test that failed immediately after its end, using the original measurements. For these sheets, both neighbours exist and each fails exactly one test. The codes are "A", "B" and "G".
5. Repeat from the original measurements with TIGHT replacing BASE for test G. No other rule changes.

Write one UTF-8 JSON object of at most 65,536 bytes to the regular file `/workspace/answer.json`. Its only keys must be "T1", "T2", "T3", "T4". Each maps to an object with exactly the keys "base" and "tight". Each setting maps to a list of runs sorted by start index, or an empty list if there are none. Each run must be an array of four entries in this order: integer start, integer end, preceding failure code, following failure code. For example, a hypothetical run could be `[3, 9, "A", "G"]`. Use integers for indices, never booleans, floats or strings. No duplicate keys at any level. All runs, endpoints and codes must match exactly to pass.
