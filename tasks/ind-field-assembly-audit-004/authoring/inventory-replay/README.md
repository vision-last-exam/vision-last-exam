# Separating part recognition from error propagation

Run `python3 -B authoring/inventory-replay/replay.py` from the task directory. Only the Python standard library is needed. The script regenerates all 62 reference rows from the recorded inventories, checks them against [the key](../../tests/gt.json), then compares the replay with [expected.json](expected.json). Any disagreement stops the check. It reads the existing trial without modifying it.

**Replay of the archived trial.** Starting with the recorded step 00, applying only the [submitted removals and fits](../astra-xhigh/answer.txt) reconstructs 58 of 60 post-job inventories exactly. I then started from the [recorded inventories](../events.json) and changed just one inventory at a time. All other states stayed fixed.

| Single change to a recorded inventory | Rows with a removal or fit error | Additional rows affected only by the open-violation ledger |
|---|---|---|
| X12, replace H with J | X12, X13 | X14 |
| Y25, replace J with K | Y25, Y26 | Y27, Y28 |

Applying both changes and the original rules reproduces all 62 lines of the submitted answer, including the two correct summaries. Dropping both violation columns still leaves four incorrect transitions. The seven row mismatches thus trace to two inventory differences. The replay establishes consistency with the answer and cannot identify the solver’s internal reasoning.

**Why history matters, and how much the rule adds.** X2 and X27 both show BDEFGHL installed, but their open records are HK and BHJ. A current snapshot cannot recover that history. Clearing a record immediately on removal would change the ledger in 51/60 states. In 33 of 49 newly recorded violations, the prerequisite was removed in that same job. The task observes only the end state of each job, so the order of actions within a job is unknown.

**Relation to practice.** [Assembly101 (CVPR 2022, §4.4)](https://arxiv.org/pdf/2203.14712#page=5) documents installation mistakes requiring removal and correction. [IndustReal (WACV 2024, §3)](https://arxiv.org/pdf/2310.17323#page=5) records people assembling and repairing a physical teaching model, with errors that can persist across steps. [Gandhi, May & Psarommatis (2026)](https://doi.org/10.3390/app16104841) report a production line combining camera-based part checks with RFID station histories. That line blocks downstream work after failure. [ECSS-Q-ST-10-09C Rev.1, §5.4.2](https://ecss.nl/wp-content/uploads/2018/03/ECSS-Q-ST-10-09C-Rev.1%281March2018%29.pdf#page=20) illustrates why closing a nonconformance requires verification.

These sources support checking both the visible configuration and its history. The [training fixture](../provenance.md) allows work to continue with open records. Its nine prerequisites and legal-refit rule are hypothetical. They do not represent a manufacturer procedure or a requirement of the cited standard. The trial measures model performance only.

## How to check the attribution

For each job, take the set differences from the previous inventory to get removals and fits. Check only newly fitted units against the nine prerequisites at job end. To update the open set, discard records for all newly fitted units, then add the illegal fits. Independently derive both summary rows from the first violation and subsequent legal fits.

The archived answer matches 55 of 62 rows. The replay infers the two differing inventories directly from removals and fits. It substitutes each into the original sequence separately, with every other inventory fixed, then recomputes every field. A row counts as ledger-only when the removal, fit and new-violation fields all agree and only the open set differs. The summary rows agree in both experiments.

A separate sensitivity check clears records for absent units after each job. The 51 affected snapshots contain 87 absent-unit records in total, counting a record again at each step where it remains open. This shows the size of the effect of the persistence rule. The original scoring still requires all 62 rows. Neither this replay nor the cited applications provide a measured human success rate on these clips.
