A fifteenth-century Austrian formulary preserves a settlement between an official and a lordship. Audit the arithmetic on this damaged leaf (`recto.jpg` followed by `verso.jpg`). There are three accounts: ordinary money, Hungarian gold and Rhenish gold. Read every entry **as it stands**. The copy need not balance. The resulting discrepancies describe the document, not the conduct of the historical parties.

Return the audit trail in `/workspace/answer.json`. Use exactly the four keys below. The two triples are lists of signed integers in the order **ordinary, Hungarian, Rhenish**. Express ordinary money in whole pfennigs and gold in the respective numbers of coins. Use the written postings for each comparison independently. Do not carry a correction into the next comparison.

* `income`: consolidated income for the whole period minus the sum of the two earlier income statements shown on this leaf, separately for each account. Count only the displayed components.
* `debt`: recorded outstanding balance minus the balance computed from that account's consolidated income and outlay. For ordinary money compute income less outlay, the official's liability. For each gold account compute outlay less income, the lordship's liability.
* `conversion`: one integer. The joint counterclaim in ordinary money as entered, minus the value of the two outstanding gold amounts as entered at their respective written rates.
* `closing`: one integer. The last amount owed to the official as written, minus the result of subtracting the written ordinary balance from the written joint counterclaim.

Reading conventions:

* A pound is 8 shillings or 240 pfennigs. Read a barred t-like sign for pounds, ß for shillings and a crossed d for pfennigs. At a rate, a shilling count followed directly by a penny sign without its own numeral means that many shillings in pfennig money. An omitted denomination or unlisted component contributes zero. In particular do not silently supply small change suppressed in an interim balance. Where gold is unqualified in the outlay and settlement section it belongs to the Hungarian account. The Rhenish account is identified separately.
* Read the Roman groups additively or subtractively as appropriate. A long terminal i can look like j. C and M, often with a small raised circle, multiply the preceding group by 100 and 1,000, with an implied one at the start. A sequence C M can denote a hundred thousand. Add the separate groups of a single amount, even if a pound sign repeats, a conjunction intervenes or the amount runs across a line or page break.

All eight signed discrepancies must be exact.
