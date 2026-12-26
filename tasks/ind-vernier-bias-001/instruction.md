# Recover corrected jaw openings from skewed vernier scales

In /workspace/assets/jawG_J.png, G runs from 0 to 3 and J from 0 to 5. Each group is a separate simulated caliper. Frame 0 of each group shows that instrument with its jaws closed. Frames 1 through 5 each show a different opening. The zero error is fixed within a group. Magnification and horizontal shear vary between frames.

The upper metal scale is fixed. Each interval represents 1 mm, increasing to the right. The lower brass scale travels with the jaw. Its 20 intervals span 19 mm. Read the position of its zero on the upper scale to the nearest 0.05 mm. The engraved lines are parallel within each view. Extend them to the same height across the narrow gap when comparing alignment. Labels identify ticks and are not alignment markers. A closed reading may be negative.

Return four arrays in group order, each with five corrected openings in frame order 1 through 5. Report each as an integer count of 0.05 mm steps after subtracting that instrument's signed closed reading. Every simulated reading is a whole number of steps.


Write a UTF-8 JSON array to /workspace/answer.json, at most 65536 bytes. Use integer literals only, without decimal points or exponents. All entries must match exactly in the specified order. Missing or extra entries, malformed output and wrong types fail. The binary reward is 1 for a complete correct answer and 0 otherwise.
