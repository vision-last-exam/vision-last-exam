## Cross-checks

Run `python tib_verify.py XML_DIRECTORY TRANSCRIPTION_DIRECTORY` on the 22 files from W2KG229028-v1/page/ in the Unicode archive and the OCR Dataset/transcriptions directory. These are two export paths from the same annotation project. PAGE fragments 3 and 4 (zero-based) of I2KG2290310007 concatenate to exactly OCR line 3. After this join all 197 texts agree. No labels are inferred or deleted. The integer likelihood ratio in build.py and a separate sum of natural logarithms give the same winner.

| Last line before split | Improvement in log likelihood over pooling (natural logs) |
| --- | --- |
| 85 | 20.15988033 |
| 84 | 19.67596142 |
| 86 | 19.30090444 |
| 82 | 18.62718936 |

At cut 85 the left counts are (390,113), the right counts (479,309). In panel 10, lines 83–89 correspond to rows 3–9, with successive pairs (7,2), (2,0), (2,0), (1,2), (2,3), (3,3), (2,4). Compare the repeated base stacks in the fifth and sixth strips. The fifth has two ordinary forms. The next has a reversed sign in both འྀ and ཉྀད. The log statistic is an exact archival calculation. It does not date the manuscript or establish the number of hands.

Removing any one sign leaves the result unchanged. Of 1,291 single orientation reversals, only reclassifying either sign on line 85 moves the optimum to 84. This is a label sensitivity check, not a correction. The paired Unicode references agree on those signs.

Run `python tib_null.py TASK_ROOT` for four single-feature breaks and 27 connected-component slope estimates. The width, height, total-ink and ink-density splits occur after 8, 26, 8 and 48. The slope settings miss the reference, with no change across the three thresholds on the high-contrast source scans. This does not rule out a script-specific OCR model.
