## Source and order

Run `python greekverify.py SOURCE_DIR TASK_ROOT` with leaves 10–13 and their XML files. The four grayscale planes match. The 264 boxes are unique in the source coordinates. The normalized spelling for every box occurs on the parent line. Both annotation levels come from EPARCHOS. The script uses the task boxes directly, without reproducing the random shuffle. It performs stable alphabet-bin passes with a separate place for a missing character. The 219 distinct normalized forms reproduce the full reference order, including all ID ties.

## What went wrong

The trial submitted a valid permutation with 96 entries in the correct positions. Rank displacements are coupled. The submitted sequence has three adjacent descents under the archival key. In order, these are 58 before 162, 105 before 176, and 257 before 92. The longest subsequence already in reference order has length 261. For example, removing and reinserting IDs 58, 176 and 257 suffices. This describes permutation errors and does not establish what the model read. The last two of the three adjacent comparisons can be inspected on pages 10 to 13. The last letter of 58 matters particularly because it changes its primary filing group.

| Slip | Reference | Reference rank | Trial rank |
| --- | --- | --- | --- |
| 58 | στρογγυλασ | 172 | 8 |
| 162 | πραγμα | 8 | 9 |
| 105 | οικιων | 142 | 142 |
| 176 | στοιχειων | 141 | 143 |
| 257 | χρωασ | 177 | 174 |
| 92 | ακρασ | 174 | 175 |

Call `greekdist.diffs(submitted_order, reference_order)` to measure the minimum moves, inversion count and adjacent descents. The verifier has one exact-order decision. Merging per-position diagnostics preserves its binary result because all 264 equalities were required. We checked the reference, the original response, three length errors and every adjacent swap against both versions.
