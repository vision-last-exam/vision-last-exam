### From the manuscript to the index

Look at the right margin of each main text column, not the visual edge of the page. In A, the short interlinear correction above the red L belongs above the first verse. Counting it as another line shifts every pair below it. All six columns have 20 couplets. The long vertical strokes and the loops on adjacent minims make repeated endings look different in the damaged lines. Compare uncertain endings against clearer occurrences in the other column.

Group the *unordered* word sets first, then inspect the order within every recurring family. The third occurrence matters because it corroborates reuse independently of the reversal itself.

| Endings | In this order | Opposite |
| --- | --- | --- |
| sien / plien | AR02, BR02 | AR20 |
| spise / wise | BL06, BR13 | BR04 |
| ay / es | BL14, CR01, CR08 | none |

In A, compare the second pair of the right column to its last. Recheck the second pair on B against both. In B there is a second formula in the left column whose inversion comes early on the right, then the original order recurs lower on the right. The last family has no reversal. There are therefore four links. By contrast, CL01 and CR11 show goet and broet in opposite orders but have no third witness, and the same holds for mede / sede at CL02 and CL11. The three pages have to be collated together even where the answer contains no address from one of them.

### Textual checks

This is the complete KBR IV 398 / 5 group in [TranscriboQuest 2024 Medieval Literary](https://doi.org/10.5281/zenodo.13757440). The release describes machine-assisted initial transcription and editorial correction. The targets are derived from those ALTO readings. They are neither modern Dutch spellings nor endings inferred from a rhyme dictionary.

The builder walks the main text blocks. An independent XML parser takes SegmOnto-tagged blocks, separates the columns geometrically and sorts lines by vertical midpoints. It recovers the same 120 pairs of readings from 240 lines. Two terminal gaps are marked by the editors, before any model evaluation. They cannot conceal an additional reversal with a fully legible pair. No other eligible pair starts with nature or ends in augustiin. To match each other the surviving word fragment beginning sing and ending enture would itself have to read augustiin. There is no such ambiguity.

The released reading of BL01's second ending is `ruel`. Compare the initial strokes with `wel` at CR04, CR16 and CR20. [The parallel passage in the printed text](https://www.dbnl.org/tekst/maer002ever01_01/maer002ever01_01_0005.php) also has `wel`. A printed edition is not a second transcription of this particular witness. An exploratory index of isolated reversals depended on this reading. The present question asks about recurrent formulas throughout. Both readings now give identical results without changing the source transcription. The only near reversal that shares one terminal word with an otherwise one-directional repeated formula is CR10. The second word there has a long initial cluster and reads `gheuest`, not `best`. The user can compare AR06 and BR10.

The 118 complete couplets have 6,903 unordered comparisons. There are 12 same-order links. Four of the six reversals in the supplied readings belong to recurrent families. Even given the correct line boxes and answer length, 48 image controls recover at most one of the four in their top four. They vary the width of each line tail, the intensity or edge encoding and how the two matches are combined. This tests visual copying. It gives no upper bound on handwriting recognition.

### Reproduce

Place the downloaded ZIP in SOURCE. Use Python, Pillow, NumPy and OpenCV for the author checks. The worked solution uses the normalized editorial word readings, supplied privately in `solution/readings.json` as the reading step. It is not an automated handwriting recognizer. Page references and both line boxes per couplet are in `authoring/units.json`.

    python authoring/build.py SOURCE rebuilt
    python authoring/confirm.py SOURCE
    python authoring/audit.py environment/assets
    python solution/infer.py environment/assets
