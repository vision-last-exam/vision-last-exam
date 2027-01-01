## What the two sides record

The pairing is digital 202r and 202v of Bayerisches Hauptstaatsarchiv, Auswärtige Staaten, Literalien, Österreich 463. The written foliation differs. This is a **formulary**. A gap in this audit need not indicate an error in a lost original account or an actual historical payment.

Use the [BBAW diplomatic records](https://doi.org/10.5281/zenodo.21438740) to check the literal entries. The supplied panels show the full recto and verso. References below use the project's text-line ordering, starting at 1. Each of the 18 monetary groups has a location and literal reading in `authoring/source_rows.json`. None contains an illegibility marker. The two digital panels were also compared with the full archive images. Positions and numeral groups determine the inputs. The residuals are computed here, not annotations supplied by the archive.

| Posting | Ordinary money (pounds / shillings / pennies) | Hungarian gold | Rhenish gold | Line references |
| --- | --- | ---: | ---: | --- |
| First detailed receipt | 5,312 / 3 / 8 | 1,045 | not listed | r27–28 |
| Second detailed receipt | 148,633 / 5 / 28 | 39,825 | 4 | r34–37 |
| Written joint income | 311,504 / 5 / 18 | 19,782 | 164 | r39–41, v1 |
| Consolidated outlay | 278,227 / 0 / 72 | 143,874 | 250 | v17–18, v23, v28 |
| Interim balances | 33,277 / 0 / 0 | 73,092 | 86 | v21, v26, v30 |
| Posted rate | — | 6 shillings 25 pennies | 5 shillings | v26, v31 |
| Converted joint counterclaim | 45,402 / 5 / 28 | — | — | v33–34 |
| Closing payment | 12,125 / 0 / 82 | — | — | v38 |

### Reading checks

* The first gold amount begins with an isolated thousands marker followed by 45. Across r36–37 the thousands group is xxxviiii and the next group viii hundreds. The second statement also includes four Rhenish coins. The joint amount at r41 has **xviiii** thousands and vii hundreds. Keep those entries distinct despite the implausible total. The Rhenish amount continues in the faint first line of the verso, confirmed independently by 250 less 86.
* The ordinary receipts span iii hundreds of thousands and xi thousands, then v hundreds and four. The outlay has ii hundreds of thousands, lxxviii thousands and another 227. Keep the 72 pennies after it. The next balance is stated in whole pounds. The suppressed minor denominations can be recovered from the closing figure, but are not part of the written interim line.
* The gold outlay at v23 starts with a hundred thousand followed by 43 thousand. In the balance at v26 only the first group has the thousands marker. The following two and ninety are separate addends. The rate next to that entry is 205 pfennigs. The other rate is five shillings in penny money, or 150 pfennigs under the specified convention.

### Cross-casting

1. Ordinary receipts are 74,761,128 pfennigs against 1,274,978 plus 35,672,098, a gap of **37,814,052**. The gold gaps are 19,782 − 1,045 − 39,825 = **−21,088** and 164 − 4 = **160**.
2. Ordinary income less expenditure is 74,761,128 − 66,774,552 = 7,986,576. The interim line gives only 7,986,480, a **−96** difference. In gold, 73,092 − (143,874 − 19,782) = **−51,000** and 86 − (250 − 164) = **0**.
3. The posted rates value the stated debts at 73,092 × 205 + 86 × 150 = 14,996,760 pfennigs. The recorded joint figure is 10,896,658. The discrepancy is **−4,100,102**.
4. The final line gives 2,910,082, whereas 10,896,658 − 7,986,480 = 2,910,178. This yields **−96**. Subtracting the unabridged 7,986,576 would close exactly. The repeated residual links the two comparisons and helps verify the penny signs.

### Reproduce

Place the two original ZIPs in SOURCE. The first script reads the PAGE XML. The second checks the same transcription in geometric order, compares both rasters and recalculates in fractions of pounds. These are independent computations on the same archival witness. The solution records explicit visual readings. It can export enlarged viewing strips without reading the transcription. The audit illustrates the effect of substituting plausible alternatives.

    python authoring/build.py SOURCE fresh
    python authoring/confirm.py SOURCE
    python solution/infer.py environment/assets --show
    python authoring/audit.py environment/assets
