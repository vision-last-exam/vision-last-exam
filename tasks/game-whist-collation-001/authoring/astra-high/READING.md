# One cycle of wrong ranks

This local attempt has a valid structure, 245 matching packet assignments, 1,820 matching cross-table card positions, 884 of 910 correct capture codes and 6 of 35 correct balances. All 29 balance errors start at the seventh scored board, which is printed as deal 8. They are downstream effects. The exact score is zero. No change to the submitted data, original task, hidden key or scorer was made.

## Evidence fully available to a solver

Inspect the third 872-pixel tile of C20.png. It covers rows 1744 through 2615 (zero-based). Read the four **hearts** by compass direction. The reference coordinates are approximate centers in the full PNG.

| Seat | Center | Visible left + central + right pips | Value | Blind reading |
| --- | --- | --- | --- | --- |
| North | (352, 1915) | 4 + 2 + 4 | HT | H9 |
| East | (555, 2180) | 3 + 2 + 3 | H8 | HT |
| South | (352, 2445) | 3 + 0 + 3 | H6 | H6 |
| West | (149, 2180) | 4 + 1 + 4 | H9 | H8 |

The previous tile contains the ace of hearts on top. The R07 line makes diamonds trump. With four hearts and no diamond, North wins the ninth trick. Even without the previous trick, all four cards have the same suit here. The model assigned the winning rank to East. This is why a check of just the winning code **HT** on this trick would miss a genuine change of winner. Table 1 has three North–South tricks in the source, compared with two in the submission. Table 2 has two either way. The only two other changes in winning *seat* both stay on the same side of the table.

The three misidentified patterns can be found right at the beginning in the supplied unscored first table. Read k01 tile 4 East as ten, k02 tile 2 South as eight, and k03 tile 3 South as nine. The solver's opener in program/solve.py places them on tricks 6, 8 and 13 as nine, ten and eight. The true eight has three pips per outer column and two more inside. The nine has four per outside column and one inside. The ten has four per outside column and two inside. The instruction explicitly tells the reader to count pips and defines T. A complete deck alone does not test rank names.

The three publicly disclosed printing substitutions occur on other boards, 3 and 23. None concerns hearts of ranks 8, 9 or 10. The two plays of each board, printed card register and recap are different pieces of evidence within the same publication. An arrow, register, or heading may contain an error. The supplied score hinges on the rules in instruction.md and the visible figures.

## Independent checks following submission

1. `python lineage.py TASK_ROOT ORIGINAL_PDF > reproduced.json` with the PDF linked in NOTICE, Pillow, NumPy and pdftoppm 26.02.0. Compare against ink.json. The checker matches pixel content from the 144 pages directly to the 323 anonymized images using the published crop coordinates. It checks all main and cross-arm regions and blank corners. It uses no permutation key. Lineage verifies source association. The original authoring code separately confirms full decks and paired holdings on the public input.
2. `python rank_evidence.py TASK_ROOT` reproduces physical.json. The C20 tile itself has 10, 8, 6 and 9 enclosed heart centers, stable at three intensity thresholds. Of six possible names for the disputed three patterns, exactly one agrees with these counts. This is a local visual proof. As a post hoc diagnostic, a simple component check also found the expected count in 208 of the 210 affected appearances across 70 scored hands. A separate fixed-crop image comparison with the C20 patterns agreed for 209. The exceptions do not overlap. Check H24 tile 2 North (broken lower pip on a ten), C26 tile 4 North (a blurred eight) and C01 tile 3 North (a displaced ten). All three still show the outer and central marks. The unscored k01 example also has a gap in one printed outline. A raw count of enclosed holes misses one, but the entire heart symbol remains visible.
3. `python reconcile.py TASK_ROOT` reproduces causes.json. It checks replay ledger.tsv, packet evidence, and both printed streams after the public errata, with an independently written sequential implementation. The 3,640 local figures reduce to 49 correct identities and a consistent three-cycle, each identity occurring 70 times. It verifies the full submission. Relabeling only H9 to HT, HT to H8 and H8 to H9 in that ledger, simultaneously, exactly recovers the full answer. This last operation is a diagnostic counterfactual, not another attempt. Changes occur in three winning seats and 26 capture codes. The scores differ only for board 7, Table 1. See the lists of actual differences. The match ends at +3 in the trial and +4 in the corrected calculation. The corrected table totals agree with all 70 published N–S counts in the end recap. The independent register check agrees on 1,819 of 1,820 held-card entries.
4. In the original American Whist League volume, PDF page 321 (recap-321.png) has **3 and 2** in the N–S columns on line 8 and net gain **4** at the bottom. Page 168 (recap-168.png) lists the three rounds as 62 vs 56, 83 vs 85, and 83 vs 83. With the opening deal included the totals are 228 and 224. The only scoring-side error is directly contradicted by the publisher. These two additional scans are for authors only. They are not part of the solver inputs.

The authoring README records all known disagreements in this edition. Personal inspection is still required. A single agent's consistent misreading of three templates is evidence about this submission. It does not establish a stable model failure rate.
