There are 8 independent high-resolution images (`ropes/rope_1.png` through `ropes/rope_8.png`), each showing a single closed 3D braided charcoal nylon rope loop resting on a wooden workbench with 10 to 13 self-crossings. For EACH rope '1'..'8', determine whether the closed 3D loop is topologically a trivial 'unknot' (can be continuously deformed in 3D without cutting into a simple uncrossed circle) OR a true non-trivial 'knotted' loop (cannot be untangled without cutting). Return a dict mapping '1'..'8' to 'unknot' or 'knotted' (split is NOT guaranteed to be 4/4).

The image paths are relative to `/workspace/`. During a deformation, the rope may move freely in space but cannot pass through itself.

Write a single UTF-8 JSON object to `/workspace/answer.json`. Use exactly the eight string keys `"1"` through `"8"`, with one string value per key. Each value must equal `unknot` or `knotted` after lowercasing. Do not add spaces inside the strings. You may also wrap the entire mapping in an object whose only key is `rope_knot_01`.

All eight labels must be correct to score 1. Every other submission scores 0, including a missing file, invalid JSON, wrong types, missing keys, duplicate keys or extra keys at any level.
