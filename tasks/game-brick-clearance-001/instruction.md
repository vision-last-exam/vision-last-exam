# Which other bricks have to come off?

Three directors take turns describing three sides of one build. To lift out every brick that disagrees with their opening colour calls, which **other** bricks must you remove?

Watch `/workspace/build.mp4` with the synchronized English sound in `/workspace/table.wav`. Use the first run of three colours from each director on their own turn, even if later corrected. Ignore the builder's repetitions. The first call describes the bottom row of the first wall. For each later call, check the upright corner shared by that new wall and the previous one, bottom to top. The builder says “your turn” before the last director starts.

Use the finished structure in the final frame. Mark a whole brick if even one call for one of its cells disagrees with its colour. Each brick is one layer high and covers one or two adjacent square cells of two studs by two studs each. Remove one whole brick at a time straight up. Every cell above its footprint must already be clear. Ignore friction, interlocks and balance. No sliding, turning or lifting groups.

Write `/workspace/answer.json` with exactly one key `extra`. Give an array of the distinct cells occupied by the unavoidable **extra** bricks, including the entire footprint of each. Use integer triples `[x,y,z]` in the build's 3 × 3 × 3 grid, all numbered 1 through 3. In the final view x runs left to right, y from the near wall to the far wall and z from the base up. Order of triples does not matter. Only the exact set earns 1. Invalid JSON, duplicate keys, repeated cells or other answers earn 0.
