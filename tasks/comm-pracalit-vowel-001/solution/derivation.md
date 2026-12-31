## Decisive readings

Inspect the two pairs with `python authoring/show.py environment/assets inspection`. The images show complete rows with the text surrounding each variant. Count rows between the horizontal rules, starting at one. The two enclosing stops are not part of the text being compared.

| Pair | Locus | A | B |
|---|---|---|---|
| A5, B7 | A5 row 10 and B7 rows 4–5, base 15 of 21 | pariśuddhātrimaṇḍalāḥ | pariśuddhatrimaṇḍalāḥ |
| A6, B5 | A6 rows 2–3 and B5 row 2, base 18 of 18 | samāhitaḥ | samāhitāḥ |

In the first passage, beginning *niḥkleśā vimalātmānaḥ*, compare the end of the cluster before *tri*. A5 carries an additional long ā after dha (U+11422). On B7 continue to the following row to see the last mark of the passage. In the second passage, beginning *krameṇa bodhisaṃbhāraṃ*, compare the final ta (U+1141F) immediately before visarga. Both preserve the visarga. Only B5 has the extra ā there. The answer records spelling, without deciding how an editor should normalize the text.

### Completeness and close alternatives

The deposited portions of the two works have 102 and 97 PAGE files. Streaming the body text yields 3,221 and 1,857 nonempty terminated spans. Exactly eight base-letter strings occur across both works, once in each. We include the 16 source pages on which they start, with all body rows and adjacent context. There are 413 candidate occurrences beginning in the main rows. Additional rows cover even the long nonmatching passage continuing below B5. All image selection was based on shared letter sequences, before model evaluation.

Any qualifying pair must first have identical base letters. All eight such pairs are accounted for below. Numbering inside a passage includes the individual consonants of conjuncts, in reading order.

| A | B | Differences in dependent marks |
|---|---|---|
| 1 | 4 | Base 13 changes from u and anusvara to o and visarga |
| 2 | 2 | Base 8 changes from e to anusvara and base 21 changes from i to ī |
| 3 | 6 | Identical |
| 4 | 8 | Base 19 loses visarga |
| 5 | 7 | Base 15 loses ā |
| 6 | 5 | Base 18 gains ā |
| 7 | 3 | Identical |
| 8 | 1 | Identical |

The two required locations are unique. There are 3,136 directed answers with distinct A and B addresses. Even with a perfect list of the eight base-letter parallels, a random choice of two ordered links has probability 1/56. Neither a plate match alone nor a frequency count resolves the two directions. Six global assignment controls in `authoring/evidence.txt` recover at most two of the eight parallels and at most one of the targets even with directions ignored.

### Source and reproduction

The editorial readings are from Alexander O’Neill's deposited ground truth, assisted by prior transcriptions, see [O’Neill (2022)](https://doi.org/10.5334/johd.90). This is one expert edition. The independent checks below are checks of extraction and interpretation, not new independent expert readings. No OCR or language-model output is a label.

The generator indexes base spans and compares the marks attached to each base. The second pass parses complete PAGE streams using Unicode names and instead deletes one literal sign at a time from each longer passage. Finally the worked reference solver compares **all** cross-work pairs of written readings on the plates by direct deletion without first recovering the eight-link index. `solution/readings.json` holds the row spans and the full normalized editorial readings of those 413 passages. It is a solution aid, not an automatic handwriting recognizer, and is excluded from the agent environment.

    python authoring/build.py SOURCE rebuilt
    python authoring/confirm.py SOURCE
    python authoring/audit.py environment/assets
    python solution/infer.py environment/assets

SOURCE is the folder containing the ZIP in NOTICE. To regenerate the private reading layer after rebuilding, run

    PYTHONPATH=authoring python -c 'from confirm import *; extract(Path("SOURCE"),json.loads(Path("rebuilt/lookup.json").read_text())["pages"],Path("rebuilt/readings.json"))'
