# Recover individual trees in a floodplain forest

A drone surveyed a multilayer deciduous forest with a laser scanner. A field inventory needs the complete 3D extent of each of **115 individual trees**. Assign every occupied cell to one tree. Keep the stem, limbs and canopy of the same tree together, including portions under or over neighboring crowns. The survey has already been filtered to returns from the inventory trees. There is no background class to predict.

## Reading the survey

The 381 grayscale PNGs `/workspace/layer000.png` through `/workspace/layer380.png` are horizontal sections of one volume. Each cell measures 10 cm on every axis. The file number is the upward coordinate z. Within a section, x increases to the right and y increases down the page. Each file is 800 pixels wide and 1,024 pixels high. For zero-based column x and row y with 0 ≤ y < 512, read the two values from the same column.

* Row y gives reflected laser intensity, averaged over returns in that cell, divided by 13 and rounded down to an unsigned byte. Empty cells have value zero.
* Row y + 512 gives the actual number of laser returns in the cell. Any positive value marks an occupied cell.

There are 2,247,071 occupied cells containing 4,522,964 returns. A tree can lean or fork, the scanner can miss parts of a branch, and small trees can lie almost entirely under larger ones. Trace the three-dimensional structure through neighboring sections. Crown outlines can overlap in a top view.

## Submission

Write a regular UTF-8 JSON file `/workspace/answer.json` no larger than 8,388,608 bytes. Give it exactly one key, `"labels"`, with a single string value.

1. Visit files in ascending z order. Within each file visit rows y from 0 through 511 and columns x from 0 through 799 within each row. Skip empty cells.
2. Give each occupied cell a tree label from 1 to 115 inclusive. Use all 115 labels. Their numbering is arbitrary.
3. Encode each label as **two hexadecimal digits** (01 through 73 in hexadecimal). Concatenate the pairs in visit order with no separators. Both letter cases are accepted. The resulting string must have exactly 4,494,142 characters.

For example, given a one-dimensional array of integer labels in this order, `np.asarray(labels, dtype=np.uint8).tobytes().hex()` produces the string. Extra or duplicate keys and nonfinite values are invalid.

## Scoring

Each original laser return inherits the predicted label of its cell. The reference assigns each return to an individual tree. For a predicted tree and a reference tree, divide the number of returns they share by the number of returns belonging to either or both. A pair qualifies if this intersection over union is **at least 0.50**. The scorer finds the largest possible set of qualifying pairs in which each tree on either side occurs at most once.

Reward is 1 if at least **110 of 115** trees match and 0 otherwise. Invalid submissions receive 0.
