# Where did the cups in the long stack come from?

Watch the worker pack cups in `/workspace/packing.mp4`. If you unpacked the finished long stack **from its open end to its closed bottom**, in what order would you take out the original little stacks?

Treat each little stack as one unit. The worker keeps the cups within each unit together. Use only units that go into the long stack the worker lays on its side. Skip any that stay on the belt.

`/workspace/rims.json` names the 24 little stacks in the near batch. Each letter points to the approximate center of its top opening in **frame 25** (first frame is 0, 30 frames per second). Each pair is [x, y] in pixels from the top left, increasing right and down.

Write `/workspace/answer.json` as a JSON object with exactly one key, `order`. Its value must be one string of the unit letters in order, with no separators. ASCII letter case and surrounding whitespace in the string are ignored. The exact sequence earns 1. Missing, repeated or extra letters, duplicate or extra keys and invalid answers earn 0.
