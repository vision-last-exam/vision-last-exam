# Frontier self-evaluation

| Model | Time | Valid JSON | Rows | Columns | Traces in place | Reward |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| GPT-6.1 Sol high | 117 min 00 s | Yes | 2/8 | 3/7 | 6/56 | 0 |
| GPT-6.3 Astra high | 9 min 24 s | Yes | 8/8 | 7/7 | 56/56 | 1 |

## Protocol

Both models used fresh Codex contexts with connected inference. A local bridge to Harbor 0.31.0 provided code execution and image inspection in separate airgapped workspaces. Each had four CPUs, 3 GiB, 7,200 seconds, no default route or host mounts and `web_search = 0`. Each received the identical instruction and just `race.mp4`, `sheet.csv` and `course.json`. No solution or feedback passed between trials. We independently regraded both artifacts.

For each environment the oracle scored 1, nop scored 0 and all nine verifier probes passed. An earlier implementation exceeded the robustness script's additional 600-second limit. Before blind testing, we reduced redundant map refinements and used native-resolution features for the 20 Hz map. The inputs, scoring and time limits stayed fixed.

## Sol

The contestant estimated local camera poses, filtered the angular motion and searched the two permutations jointly. It recovered laps 3 and 8 and gates 1, 3 and 5. Its submission matched the leading candidate printed by its last search. Intermediate NumPy serialization errors and a reported nonblocking read timeout did not prevent submission.

The contestant used fallback times for 22/56 crossings. Against motion capture, the median absolute timing residual after subtracting each gate's median error was 2.91 frames, versus 0.15 for the reference reconstruction. A post-trial control substituted Sol's crossing estimates into the reference matcher while holding angular rates fixed. It recovered 6/8 rows and 5/7 columns. Correcting each gate's median offset against the reference restored both orders by just 0.0086 score units. Timing accounts for some of the difference. The algorithms also estimated motion differently.

## Astra

The contestant inspected repeated views and tracked features over seven frames around each estimated passage. It used temporal differences to suppress smooth motion, fitted rotations using the fisheye calibration and compensated for the frequency response of the differences. This recovered the signal without a full 3D map.

At timing scales of one and two frames its first joint search exchanged gates 4 and 7. At four frames the correct answer led. Subsequent searches agreed in all 15 checks masking one lap or one gate. These checks reused the visual estimates. A separate local calculation using Astra's initial frame grid still solved the task at four frames after removing all 17 outlier corrections and omitting later gate-specific shifts.
